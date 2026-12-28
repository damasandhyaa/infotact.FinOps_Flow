from pathlib import Path
import pandas as pd

# Project folder
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Input and output paths
INPUT_FILE = PROJECT_ROOT / "data" / "mock" / "aws_cur_mock.csv"
OUTPUT_FILE = PROJECT_ROOT / "data" / "ingested" / "aws_billing_raw.csv"

# Required AWS CUR columns
REQUIRED_COLUMNS = [
    "lineItem/UsageStartDate",
    "lineItem/UsageEndDate",
    "lineItem/UsageAccountId",
    "lineItem/ProductCode",
    "lineItem/UnblendedCost",
    "lineItem/CurrencyCode"
]


def ingest_aws():

    print("\nStarting AWS billing ingestion...")

    # Check input file
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"AWS input file not found: {INPUT_FILE}"
        )

    # Read CSV
    df = pd.read_csv(INPUT_FILE)

    # Validate required columns
    missing = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing AWS columns: {missing}"
        )

    # Convert dates
    df["lineItem/UsageStartDate"] = pd.to_datetime(
        df["lineItem/UsageStartDate"],
        errors="coerce",
        utc=True
    )

    df["lineItem/UsageEndDate"] = pd.to_datetime(
        df["lineItem/UsageEndDate"],
        errors="coerce",
        utc=True
    )

    # Convert cost to numeric
    df["lineItem/UnblendedCost"] = pd.to_numeric(
        df["lineItem/UnblendedCost"],
        errors="coerce"
    )

    # Remove invalid records
    df = df.dropna(
        subset=[
            "lineItem/UsageStartDate",
            "lineItem/UsageEndDate",
            "lineItem/UnblendedCost"
        ]
    ).copy()

    # Add provider information
    df["source_provider"] = "AWS"

    # Create output folder
    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # Save processed raw billing data
    df.to_csv(OUTPUT_FILE, index=False)

    print("\nAWS INGESTION SUCCESSFUL")
    print("------------------------")
    print("Rows loaded:", len(df))
    print(
        "Total AWS Cost:",
        round(df["lineItem/UnblendedCost"].sum(), 4)
    )
    print("Output:", OUTPUT_FILE)

    return df


if __name__ == "__main__":
    ingest_aws()