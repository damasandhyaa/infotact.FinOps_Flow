"""FinOpsFlow pipeline: load -> clean/validate -> analyze -> export CSV/JSON -> build dashboard.html"""
import os, json, numpy as np, pandas as pd
os.chdir(os.path.dirname(os.path.abspath(__file__)))
os.makedirs("outputs", exist_ok=True)
log = []
def note(msg): print(msg); log.append(msg)

# ---------- 1. LOAD ----------
raw = pd.read_csv("data/raw_cloud_billing.csv")
biz = pd.read_csv("data/business_metrics.csv", parse_dates=["date"])
note(f"Loaded {len(raw):,} billing rows, {len(biz):,} business rows")

# ---------- 2. CLEAN & VALIDATE ----------
df = raw.copy()
n = len(df); df = df.drop_duplicates(); note(f"Removed {n-len(df)} exact duplicate rows")
d1 = pd.to_datetime(df.usage_date, format="%Y-%m-%d", errors="coerce")
d2 = pd.to_datetime(df.usage_date, format="%d/%m/%Y", errors="coerce")
df["usage_date"] = d1.fillna(d2)
note(f"Standardised mixed date formats; unparseable dates dropped: {df.usage_date.isna().sum()}")
df = df.dropna(subset=["usage_date"])
for c in ["service","team","environment","region","category"]:
    df[c] = df[c].astype("string").str.strip()
svc_map = {s.lower(): s for s in raw.service.dropna().unique() if s != s.lower()}
df["service"] = df.service.str.lower().map(svc_map)
df["environment"] = df.environment.str.lower()
cat_map = df.dropna(subset=["service"]).drop_duplicates("service").set_index("service").category
df["category"] = df.service.map(cat_map)
note(f"Normalised text casing/whitespace (service, environment)")
neg = (df.cost_usd < 0).sum(); df.loc[df.cost_usd < 0, "cost_usd"] = df.cost_usd.abs()
note(f"Fixed {neg} negative cost values (sign errors) using absolute value")
miss = df.cost_usd.isna().sum()
df["cost_usd"] = df.groupby(["service","environment"])["cost_usd"].transform(lambda s: s.fillna(s.median()))
note(f"Imputed {miss} missing costs with service+environment median")
untag = df.team.isna().sum(); df["team"] = df.team.fillna("Untagged")
note(f"Flagged {untag} rows ({untag/len(df):.1%}) with missing team tag as 'Untagged'")
df.to_csv("outputs/clean_cloud_billing.csv", index=False)
note(f"Clean dataset: {len(df):,} rows, total spend ${df.cost_usd.sum():,.0f}")

# ---------- 3. ANALYSIS ----------
daily = df.groupby("usage_date").cost_usd.sum().rename("cost").reset_index()
daily = daily.merge(biz.rename(columns={"date":"usage_date"}), on="usage_date")
daily["cost_per_1k_txn"] = daily.cost / daily.transactions * 1000
daily["cost_per_user"]   = daily.cost / daily.active_users
daily["cost_pct_revenue"]= daily.cost / daily.revenue_usd * 100
daily["month"] = daily.usage_date.dt.to_period("M").astype(str)
monthly = daily.groupby("month").agg(cost=("cost","sum"), revenue=("revenue_usd","sum"),
          transactions=("transactions","sum"), users=("active_users","mean")).reset_index()
monthly["cost_per_1k_txn"] = monthly.cost/monthly.transactions*1000
monthly["cost_pct_revenue"] = monthly.cost/monthly.revenue*100
monthly["mom_growth_pct"] = monthly.cost.pct_change()*100
monthly.to_csv("outputs/monthly_unit_economics.csv", index=False)
by_service = df.groupby("service").cost_usd.sum().sort_values(ascending=False)
by_team = df.groupby("team").cost_usd.sum().sort_values(ascending=False)
by_env = df.groupby("environment").cost_usd.sum()
by_region = df.groupby("region").cost_usd.sum().sort_values(ascending=False)

# Anomaly detection: robust z-score (median/MAD) per service on a 28-day rolling window
sd = df.groupby(["usage_date","service"]).cost_usd.sum().unstack().sort_index()
roll_med = sd.rolling(28, min_periods=14).median().shift(1)
roll_mad = (sd - roll_med).abs().rolling(28, min_periods=14).median().shift(1)
z = 0.6745*(sd - roll_med)/roll_mad.replace(0, np.nan)
an = z.stack().rename("z").reset_index().merge(sd.stack().rename("cost").reset_index())
an = an.merge(roll_med.stack().rename("expected").reset_index())
an = an[an.z > 6].copy(); an["excess_usd"] = an.cost - an.expected
an = an.sort_values("excess_usd", ascending=False)
an.to_csv("outputs/anomalies.csv", index=False)
note(f"Detected {len(an)} cost anomalies (robust z>6); top excess ${an.excess_usd.max():,.0f}" if len(an) else "No anomalies")
clean_daily = daily.set_index("usage_date").cost.copy()
for _, r in an.iterrows(): clean_daily[r.usage_date] -= r.excess_usd

# Forecast: log-linear trend + day-of-week seasonality on anomaly-adjusted costs (next 30 days)
y = np.log(clean_daily.values); t = np.arange(len(y))
b, a = np.polyfit(t, y, 1)
dow = pd.Series(y - (a + b*t), index=clean_daily.index).groupby(clean_daily.index.dayofweek).mean()
fut_idx = pd.date_range(clean_daily.index[-1] + pd.Timedelta(days=1), periods=30)
fc = np.exp(a + b*(len(y)+np.arange(30)) + dow.reindex(fut_idx.dayofweek).values)
resid = y - (a + b*t) - dow.reindex(clean_daily.index.dayofweek).values
sig = resid.std()
fcdf = pd.DataFrame({"date": fut_idx, "forecast": fc, "lo": fc*np.exp(-1.64*sig), "hi": fc*np.exp(1.64*sig)})
fcdf.to_csv("outputs/forecast_30d.csv", index=False)
note(f"30-day forecast: ${fc.sum():,.0f} (90% band ${fcdf.lo.sum():,.0f}-${fcdf.hi.sum():,.0f})")

# Savings opportunities
recs = []
nonprod_we = df[(df.environment != "prod") & (df.usage_date.dt.dayofweek >= 5)]
recs.append(("Schedule dev/staging shutdown on weekends", nonprod_we.cost_usd.sum()*0.9,
             "Non-prod environments cost nearly the same on weekends as weekdays; auto-stop saves ~90%."))
nonprod_nights = df[df.environment != "prod"].cost_usd.sum()*0.30*(1/3)
recs.append(("Auto-stop non-prod outside working hours", nonprod_nights,
             "Estimated 10% of non-prod spend (nights) via instance schedulers."))
recs.append(("Enforce team tagging policy", 0.0,
             f"${df[df.team=='Untagged'].cost_usd.sum():,.0f} of spend cannot be charged back to a team."))
ec2 = df[(df.service=="EC2") & (df.environment=="prod")].cost_usd.sum()
recs.append(("Savings Plans / Reserved Instances for steady EC2 prod", ec2*0.25,
             "Steady-state compute typically gets 20-30% discount with 1-yr commitment (25% assumed)."))
s3 = df[df.service=="S3"].cost_usd.sum()
recs.append(("S3 lifecycle rules (Intelligent-Tiering / Glacier)", s3*0.20,
             "Move cold objects to cheaper tiers (20% assumed)."))
recs.append(("Review anomaly root causes", an.excess_usd.sum(), "One-off spikes that should be prevented with budget alerts."))
rec = pd.DataFrame(recs, columns=["action","est_savings_usd","rationale"]).sort_values("est_savings_usd", ascending=False)
rec.to_csv("outputs/savings_recommendations.csv", index=False)
note(f"Identified ${rec.est_savings_usd.sum():,.0f} potential savings ({rec.est_savings_usd.sum()/df.cost_usd.sum():.1%} of spend)")

# ---------- 4. EXPORT DASHBOARD ----------
last = monthly.iloc[-1]; prev = monthly.iloc[-2]
payload = dict(
  kpi=dict(total=df.cost_usd.sum(), last_month=last.cost, mom=last.mom_growth_pct,
           cost_1k=last.cost_per_1k_txn, pct_rev=last.cost_pct_revenue,
           untagged=df[df.team=="Untagged"].cost_usd.sum(), savings=rec.est_savings_usd.sum(),
           forecast30=fc.sum(), anomalies=len(an)),
  daily=dict(date=daily.usage_date.dt.strftime("%Y-%m-%d").tolist(), cost=daily.cost.round(2).tolist(),
             c1k=daily.cost_per_1k_txn.round(3).tolist()),
  forecast=dict(date=fcdf.date.dt.strftime("%Y-%m-%d").tolist(), v=fcdf.forecast.round(2).tolist()),
  anomalies=[dict(date=r.usage_date.strftime("%Y-%m-%d"), service=r.service, cost=round(r.cost,2),
             expected=round(r.expected,2), excess=round(r.excess_usd,2)) for _,r in an.iterrows()],
  service=[[k,round(v,2)] for k,v in by_service.items()], team=[[k,round(v,2)] for k,v in by_team.items()],
  env=[[k,round(v,2)] for k,v in by_env.items()], region=[[k,round(v,2)] for k,v in by_region.items()],
  monthly=monthly.round(2).fillna(0).to_dict("list"),
  recs=rec.round(0).to_dict("records"))
html = open("dashboard_template.html", encoding="utf-8").read().replace("__DATA__", json.dumps(payload))
open("FinOpsFlow_Dashboard.html", "w", encoding="utf-8").write(html)
open("outputs/cleaning_log.txt", "w").write("\n".join(log))
json.dump(payload["kpi"], open("outputs/kpi_summary.json","w"), indent=1, default=float)
note("Done -> open FinOpsFlow_Dashboard.html")
