from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq


# Project directory
ROOT = Path(__file__).resolve().parents[1]

# Input and output files
INPUT_FILE = ROOT / "outputs" / "focus_normalized_billing.csv"
OUTPUT_FILE = ROOT / "outputs" / "focus_normalized_billing.parquet"


def convert_to_parquet():
    print("Starting CSV to Parquet conversion...")

    # Check input file
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}\n"
            "Run focus_normalizer.py first."
        )

    # Read normalized billing data
    df = pd.read_csv(INPUT_FILE)

    if df.empty:
        raise ValueError("The normalized billing file is empty.")

    # Check important columns
    required_columns = [
        "ProviderName",
        "BilledCost",
        "BillingCurrency",
        "ServiceName",
    ]

    missing = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    # Convert cost columns to numeric values
    for column in ["BilledCost", "EffectiveCost"]:
        if column in df.columns:
            df[column] = pd.to_numeric(
                df[column], errors="coerce"
            )

    # Convert Pandas DataFrame to Apache Arrow Table
    arrow_table = pa.Table.from_pandas(
        df,
        preserve_index=False
    )

    # Save as Parquet
    pq.write_table(
        arrow_table,
        OUTPUT_FILE,
        compression="snappy"
    )

    print("\nParquet file created successfully!")
    print("Output:", OUTPUT_FILE)

    # Read the Parquet file back
    parquet_table = pq.read_table(OUTPUT_FILE)
    verified_df = parquet_table.to_pandas()

    # Verify records and columns
    print("\nVerification Results")
    print("--------------------")
    print("Original CSV rows:", len(df))
    print("Parquet rows:", len(verified_df))
    print("Original columns:", len(df.columns))
    print("Parquet columns:", len(verified_df.columns))

    if len(df) != len(verified_df):
        raise ValueError("Row count verification failed.")

    if list(df.columns) != list(verified_df.columns):
        raise ValueError("Column verification failed.")

    print("\nProvider record counts:")
    print(verified_df["ProviderName"].value_counts())

    print("\nDAY 4 CONVERSION COMPLETED SUCCESSFULLY!")


if __name__ == "__main__":
    convert_to_parquet()