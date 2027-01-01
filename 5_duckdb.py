from pathlib import Path
import duckdb


# Find the main project folder
ROOT = Path(__file__).resolve().parents[1]

# File locations
PARQUET_FILE = (
    ROOT / "outputs" / "focus_normalized_billing.parquet"
)

DB_FILE = ROOT / "outputs" / "finopsflow.duckdb"

PROVIDER_REPORT = (
    ROOT / "outputs" / "day5_provider_cost_report.csv"
)

SERVICE_REPORT = (
    ROOT / "outputs" / "day5_service_cost_report.csv"
)


def run_day5():

    print("Starting Day 5: DuckDB Integration")

    # Check whether the Parquet file exists
    if not PARQUET_FILE.exists():
        raise FileNotFoundError(
            f"Parquet file not found: {PARQUET_FILE}\n"
            "Complete Day 4 first."
        )

    # Connect to the existing DuckDB database
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    connection = duckdb.connect(str(DB_FILE))

    try:
        # Load Parquet data into a new DuckDB table
        connection.execute(
            """
            CREATE OR REPLACE TABLE focus_billing_day5 AS
            SELECT *
            FROM read_parquet(?)
            """,
            [str(PARQUET_FILE)]
        )

        print("\nParquet data loaded into DuckDB!")

        # Check the total number of records
        total_rows = connection.execute(
            """
            SELECT COUNT(*)
            FROM focus_billing_day5
            """
        ).fetchone()[0]

        print("Total billing records:", total_rows)

        # Check required columns
        columns = [
            row[0]
            for row in connection.execute(
                "DESCRIBE focus_billing_day5"
            ).fetchall()
        ]

        required = [
            "ProviderName",
            "BilledCost",
            "ServiceName"
        ]

        missing = [
            col for col in required if col not in columns
        ]

        if missing:
            raise ValueError(
                f"Missing required columns: {missing}"
            )

        # Provider-wise cost report
        provider_report = connection.execute(
            """
            SELECT
                ProviderName,
                ROUND(
                    SUM(TRY_CAST(BilledCost AS DOUBLE)),
                    3
                ) AS TotalCost,
                COUNT(*) AS TotalRecords
            FROM focus_billing_day5
            GROUP BY ProviderName
            ORDER BY ProviderName
            """
        ).df()

        provider_report.to_csv(
            PROVIDER_REPORT,
            index=False
        )

        print("\nProvider-wise Cost Report")
        print(provider_report.to_string(index=False))

        # Service-wise cost report
        service_report = connection.execute(
            """
            SELECT
                ProviderName,
                ServiceName,
                ROUND(
                    SUM(TRY_CAST(BilledCost AS DOUBLE)),
                    3
                ) AS TotalCost,
                COUNT(*) AS TotalRecords
            FROM focus_billing_day5
            GROUP BY ProviderName, ServiceName
            ORDER BY ProviderName, TotalCost DESC
            """
        ).df()

        service_report.to_csv(
            SERVICE_REPORT,
            index=False
        )

        print("\nService-wise Cost Report")
        print(service_report.to_string(index=False))

        # Check provider record counts
        print("\nProvider Record Counts")

        counts = connection.execute(
            """
            SELECT
                ProviderName,
                COUNT(*) AS TotalRecords
            FROM focus_billing_day5
            GROUP BY ProviderName
            ORDER BY ProviderName
            """
        ).df()

        print(counts.to_string(index=False))

        print("\nReports saved successfully:")
        print(PROVIDER_REPORT)
        print(SERVICE_REPORT)

        print("\nDAY 5 COMPLETED SUCCESSFULLY!")

    finally:
        connection.close()


if __name__ == "__main__":
    run_day5()