from pathlib import Path
import duckdb
import pandas as pd

# Project folders
ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = ROOT / "outputs" / "focus_normalized_billing.csv"
OUTPUT_DIR = ROOT / "outputs"

DB_FILE = OUTPUT_DIR / "finopsflow.duckdb"


def setup_database():

    print("Starting FinOpsFlow DuckDB analytics...")

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Normalized billing file not found: {INPUT_FILE}. "
            "Complete Day 2 normalization first."
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Connect to DuckDB
    con = duckdb.connect(str(DB_FILE))

    try:
        # Load normalized billing data
        con.execute(
            """
            CREATE OR REPLACE TABLE focus_billing AS
            SELECT *
            FROM read_csv_auto(?)
            """,
            [str(INPUT_FILE)]
        )

        print("Billing data loaded successfully.")

        # Provider-wise cost report
        provider_report = con.execute(
            """
            SELECT
                ProviderName,
                ROUND(SUM(BilledCost), 4) AS TotalCost,
                COUNT(*) AS TotalRecords
            FROM focus_billing
            GROUP BY ProviderName
            ORDER BY TotalCost DESC
            """
        ).df()

        provider_report.to_csv(
            OUTPUT_DIR / "provider_cost_report.csv",
            index=False
        )

        # Service-wise cost report
        service_report = con.execute(
            """
            SELECT
                ProviderName,
                ServiceName,
                ROUND(SUM(BilledCost), 4) AS TotalCost,
                COUNT(*) AS TotalRecords
            FROM focus_billing
            GROUP BY ProviderName, ServiceName
            ORDER BY TotalCost DESC
            """
        ).df()

        service_report.to_csv(
            OUTPUT_DIR / "service_cost_report.csv",
            index=False
        )

        # Total cloud spending
        total_cost = con.execute(
            """
            SELECT ROUND(SUM(BilledCost), 4)
            FROM focus_billing
            """
        ).fetchone()[0]

        print("\nDAY 3 ANALYTICS SUCCESSFUL")
        print("--------------------------")
        print("Total cloud cost:", total_cost)
        print("\nProvider-wise report:")
        print(provider_report)

        print("\nDatabase:", DB_FILE)
        print("Provider report: provider_cost_report.csv")
        print("Service report: service_cost_report.csv")

    finally:
        con.close()


if __name__ == "__main__":
    setup_database()