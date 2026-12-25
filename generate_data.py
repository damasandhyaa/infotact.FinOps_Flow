"""Generates a realistic, intentionally messy cloud-billing dataset + business metrics.
Replace data/raw_cloud_billing.csv with a real AWS CUR / Azure / GCP export if you have one
(keep the same column names or edit COLUMN_MAP in pipeline.py)."""
import os, numpy as np, pandas as pd
os.chdir(os.path.dirname(os.path.abspath(__file__)))
os.makedirs("data",exist_ok=True)
rng = np.random.default_rng(42)
days = pd.date_range("2025-11-01", "2026-10-31")
services = {"EC2":(520,"compute"),"RDS":(260,"database"),"S3":(140,"storage"),"Lambda":(70,"compute"),
            "EKS":(210,"compute"),"CloudFront":(60,"network"),"DataTransfer":(90,"network"),"Redshift":(180,"analytics")}
teams = ["Platform","Payments","Search","Data-Science","Mobile","Growth"]
regions = ["us-east-1","us-west-2","eu-west-1","ap-south-1"]
envs = ["prod","prod","prod","staging","dev"]
rows = []
growth = np.linspace(1,1.55,len(days))
for i,d in enumerate(days):
    wk = 0.82 if d.weekday()>=5 else 1.0
    for svc,(base,cat) in services.items():
        for t in rng.choice(teams, size=3, replace=False):
            env = rng.choice(envs); r = rng.choice(regions)
            c = base/3*growth[i]*wk*rng.normal(1,0.07)
            if env=="dev": c*=0.5
            # dev/staging should be idle on weekends but isn't -> waste signal
            if env!="prod" and d.weekday()>=5: c = base/3*growth[i]*0.5*rng.normal(1,0.05)
            rows.append([d,svc,cat,t,env,r,f"{svc.lower()}-{rng.integers(1,40):03d}",max(c,0.5)])
df = pd.DataFrame(rows,columns=["usage_date","service","category","team","environment","region","resource_id","cost_usd"])
# injected anomalies (spikes)
for dt,svc,mult in [("2026-02-14","DataTransfer",9),("2026-05-03","EC2",3.2),("2026-08-19","S3",6),("2026-09-27","Redshift",4.5)]:
    m=(df.usage_date==dt)&(df.service==svc); df.loc[m,"cost_usd"]*=mult
df["usage_qty"]=(df.cost_usd/rng.uniform(0.02,0.4,len(df))).round(2)
df["cost_usd"]=df.cost_usd.round(4)
# --- make it dirty ---
df["usage_date"]=df.usage_date.dt.strftime("%Y-%m-%d")
idx=rng.choice(len(df),400,replace=False); df.loc[idx,"usage_date"]=pd.to_datetime(df.loc[idx,"usage_date"]).dt.strftime("%d/%m/%Y")
df.loc[rng.choice(len(df),1500,replace=False),"team"]=np.nan          # untagged
i2=rng.choice(len(df),300,replace=False); df.loc[i2,"service"]=df.loc[i2,"service"].str.lower()  # bad casing
df.loc[rng.choice(len(df),200,replace=False),"environment"]="PROD "
df.loc[rng.choice(len(df),60,replace=False),"cost_usd"]*=-1            # refunds / bad sign
df.loc[rng.choice(len(df),50,replace=False),"cost_usd"]=np.nan
df=pd.concat([df,df.sample(250,random_state=1)],ignore_index=True)    # duplicates
df=df.sample(frac=1,random_state=3).reset_index(drop=True)
df.to_csv("data/raw_cloud_billing.csv",index=False)
# business metrics
bd=pd.DataFrame({"date":days})
w=np.where(days.weekday>=5,0.85,1.0)
bd["active_users"]=(40000*growth**1.1*w*rng.normal(1,0.04,len(days))).astype(int)
bd["transactions"]=(bd.active_users*rng.uniform(2.1,2.6,len(days))).astype(int)
bd["revenue_usd"]=(bd.transactions*rng.normal(0.42,0.02,len(days))).round(2)
bd.to_csv("data/business_metrics.csv",index=False)
print("Generated", len(df), "billing rows and", len(bd), "business-metric rows")
