from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]

DB_FILE = ROOT / "outputs" / "finopsflow.duckdb"
OUTPUT_DIR = ROOT / "outputs"

REPORTS = {
    "overall_cost": """
        SELECT
            ROUND(SUM(TRY_CAST(BilledCost AS DOUBLE)), 3) AS TotalCloudCost,
            COUNT(*) AS TotalRecords
        FROM focus_billing_day5
    """,

    "provider_comparison": """
        SELECT
            ProviderName,
            ROUND(SUM(TRY_CAST(BilledCost AS DOUBLE)), 3) AS TotalCost,
            COUNT(*) AS TotalRecords
        FROM focus_billing_day5
        GROUP BY ProviderName
        ORDER BY TotalCost DESC
    """,

    "service_analysis": """
        SELECT
            ProviderName,
            ServiceName,
            ROUND(SUM(TRY_CAST(BilledCost AS DOUBLE)), 3) AS TotalCost,
            COUNT(*) AS TotalRecords
        FROM focus_billing_day5
        GROUP BY ProviderName, ServiceName
        ORDER BY TotalCost DESC
    """,

    "daily_cost_trend": """
        SELECT
            CAST(ChargePeriodStart AS DATE) AS UsageDate,
            ProviderName,
            ROUND(SUM(TRY_CAST(BilledCost AS DOUBLE)), 3) AS DailyCost
        FROM focus_billing_day5
        GROUP BY UsageDate, ProviderName
        ORDER BY UsageDate, ProviderName
    """,

    "top5_services": """
        SELECT
            ServiceName,
            ROUND(SUM(TRY_CAST(BilledCost AS DOUBLE)), 3) AS TotalCost
        FROM focus_billing_day5
        GROUP BY ServiceName
        ORDER BY TotalCost DESC
        LIMIT 5
    """
}


def run_day6():
    if not DB_FILE.exists():
        raise FileNotFoundError(f"Database not found: {DB_FILE}")

    OUTPUT_DIR.mkdir(exist_ok=True)

    con = duckdb.connect(str(DB_FILE), read_only=True)

    try:
        tables = [
            row[0] for row in con.execute("SHOW TABLES").fetchall()
        ]

        if "focus_billing_day5" not in tables:
            raise ValueError("Day 5 table focus_billing_day5 not found.")

        for name, query in REPORTS.items():
            df = con.execute(query).df()
            output = OUTPUT_DIR / f"day6_{name}.csv"
            df.to_csv(output, index=False)

            print(f"\n{name}:")
            print(df.to_string(index=False))
            print(f"Saved: {output.name}")

        print("\nDAY 6 COMPLETED SUCCESSFULLY!")

    finally:
        con.close()


if __name__ == "__main__":
    run_day6()