# FinOpsFlow – Cloud Cost Intelligence & Unit Economics Engine

## How to run (Windows)
1. Install Python 3.9+ from python.org (tick "Add Python to PATH").
2. Unzip this folder, double-click **run.bat**. The dashboard (`FinOpsFlow_Dashboard.html`) opens in your browser.
   Mac/Linux: `bash run.sh`.  Manual: `pip install -r requirements.txt`, `python generate_data.py`, `python pipeline.py`, `python evaluate.py`.

## Project structure
| File | Purpose |
|---|---|
| generate_data.py | Creates a realistic, deliberately dirty billing dataset (12 months) + business metrics |
| evaluate.py | Model evaluation: forecast backtest vs naive baseline; anomaly precision/recall |
| pipeline.py | Cleaning/validation -> analysis -> anomaly detection -> forecast -> savings -> dashboard |
| dashboard_template.html | Offline interactive dashboard (no internet or libraries needed) |
| data/ | raw_cloud_billing.csv, business_metrics.csv |
| outputs/ | clean data, monthly unit economics, anomalies, forecast, savings, cleaning log, KPI JSON |

## Methodology
1. **Collect** – billing rows (date, service, team, environment, region, cost) + daily users/transactions/revenue.
2. **Clean** – drop duplicates; unify two date formats; fix casing/whitespace; correct negative costs; impute missing
   costs with service+env median; label missing team tags "Untagged". Every step is logged in `outputs/cleaning_log.txt`.
3. **Unit economics** – cost per 1k transactions, cost per active user, cloud cost as % of revenue (daily + monthly).
4. **Anomaly detection** – robust z-score (median/MAD, 28-day rolling window) per service; flags z > 6.
5. **Forecast** – log-linear trend + day-of-week seasonality on anomaly-adjusted cost, 30 days, 90% band.
6. **Optimization** – weekend non-prod waste, off-hours scheduling, tagging gaps, Savings Plans, S3 lifecycle, anomaly prevention.
   Percentages for commitment/tiering savings are stated assumptions.

## Using real data
Replace `data/raw_cloud_billing.csv` (AWS Cost Explorer / CUR export, or Azure/GCP) with the same column names
(`usage_date, service, category, team, environment, region, resource_id, cost_usd, usage_qty`) and re-run `pipeline.py`.

## Headline results (sample data)
- 12-month spend $605K; monthly cost grew ~52% (Nov $39.6K to Oct $60.4K); cloud cost is a steady ~3.3% of revenue.
- 4 spend spikes detected (DataTransfer, EC2, S3, Redshift); all 4 injected anomalies recovered.
- 17% of spend is untagged; ~$105K (17%) of savings identified.
- Next 30 days forecast ≈ $62K.

## Model evaluation (sample data)
- Forecast backtest (5 x 30 days): MAPE 5.1% vs 6.7% for naive baseline; 30-day total error ~1.2%.
- Anomaly detection: precision 100%, recall 100% on 4 planted spikes (z>6); recall drops to 50% at z>12.
- Caveat: synthetic data, so real-world scores will be lower.
