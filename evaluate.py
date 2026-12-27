"""Model evaluation for FinOpsFlow: (1) forecast backtest, (2) anomaly-detection precision/recall.
Run after pipeline.py. Writes outputs/model_evaluation.csv and prints a summary."""
import os, numpy as np, pandas as pd
os.chdir(os.path.dirname(os.path.abspath(__file__)))
df = pd.read_csv("outputs/clean_cloud_billing.csv", parse_dates=["usage_date"])

# ---------- 1. FORECAST BACKTEST (rolling origin, 30-day horizon) ----------
daily = df.groupby("usage_date").cost_usd.sum()
an = pd.read_csv("outputs/anomalies.csv", parse_dates=["usage_date"])
adj = daily.copy()
for _, r in an.iterrows(): adj[r.usage_date] -= r.excess_usd      # remove detected spikes before fitting

def fit_forecast(train, horizon=30):
    y = np.log(train.values); t = np.arange(len(y)); b, a = np.polyfit(t, y, 1)
    dow = pd.Series(y-(a+b*t), index=train.index).groupby(train.index.dayofweek).mean()
    idx = pd.date_range(train.index[-1]+pd.Timedelta(days=1), periods=horizon)
    return pd.Series(np.exp(a+b*(len(y)+np.arange(horizon))+dow.reindex(idx.dayofweek).values), index=idx)

def naive(train, horizon=30):       # baseline: same weekday last week
    idx = pd.date_range(train.index[-1]+pd.Timedelta(days=1), periods=horizon)
    last = train.iloc[-7:].values
    return pd.Series([last[i % 7] for i in range(horizon)], index=idx)

rows = []
for k, cut in enumerate(pd.to_datetime(["2026-05-31","2026-06-30","2026-07-31","2026-08-31","2026-09-30"]), 1):
    tr = adj[:cut]; actual = daily[cut+pd.Timedelta(days=1): cut+pd.Timedelta(days=30)]
    actual_adj = adj[actual.index]               # compare to anomaly-adjusted actuals (spikes are unforecastable)
    for name, fn in [("FinOpsFlow trend+seasonal", fit_forecast), ("Naive (last week repeat)", naive)]:
        p = fn(tr, len(actual)); p.index = actual.index
        rows.append(dict(fold=k, train_end=cut.date(), model=name, MAE=(actual_adj-p).abs().mean(),
                         MAPE_pct=((actual_adj-p).abs()/actual_adj).mean()*100,
                         total_error_pct=(p.sum()-actual_adj.sum())/actual_adj.sum()*100))
bt = pd.DataFrame(rows)
summ = bt.groupby("model")[["MAE","MAPE_pct","total_error_pct"]].agg(lambda s: s.abs().mean() if s.name=="total_error_pct" else s.mean()).round(2)
print("=== Forecast backtest (5 folds x 30 days) ===\n", summ)

# ---------- 2. ANOMALY DETECTION EVALUATION ----------
truth = {("2026-02-14","DataTransfer"),("2026-05-03","EC2"),("2026-08-19","S3"),("2026-09-27","Redshift")}  # planted by generate_data.py
sd = df.groupby(["usage_date","service"]).cost_usd.sum().unstack().sort_index()
med = sd.rolling(28, min_periods=14).median().shift(1)
mad = (sd-med).abs().rolling(28, min_periods=14).median().shift(1)
z = (0.6745*(sd-med)/mad.replace(0, np.nan)).stack()
n_obs = z.notna().sum(); ev = []
for th in [3,4,6,8,12]:
    flag = {(d.strftime("%Y-%m-%d"), s) for (d, s), v in z.items() if v > th}
    tp = len(flag & truth); fp = len(flag-truth); fn = len(truth-flag)
    ev.append(dict(z_threshold=th, flagged=len(flag), true_pos=tp, false_pos=fp, missed=fn,
                   precision=round(tp/len(flag),2) if flag else 0, recall=round(tp/len(truth),2),
                   false_alarms_per_1000_service_days=round(fp/n_obs*1000,1)))
ev = pd.DataFrame(ev); print("\n=== Anomaly detection (4 planted spikes, %d service-days) ===\n"%n_obs, ev.to_string(index=False))
bt.round(3).to_csv("outputs/forecast_backtest.csv", index=False); ev.to_csv("outputs/anomaly_evaluation.csv", index=False)
summ.to_csv("outputs/model_evaluation.csv")
