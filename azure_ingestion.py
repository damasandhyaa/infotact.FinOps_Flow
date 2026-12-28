from pathlib import Path
import pandas as pd

# Project folder
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Input and output paths
INPUT_FILE = PROJECT_ROOT / "data" / "mock" / "azure_cost_mock.csv"
OUTPUT_FILE = PROJECT_ROOT / "data" / "ingested" / "azure_billing_raw.csv"

# Required Azure columns
REQUIRED_COLUMNS = [
    "Date",
    "SubscriptionId",
    "PublisherName",
    "ConsumedService",
    "ResourceId",
    "CostInBillingCurrency",
    "BillingCurrency"
]


def ingest_azure():

    print("\nStarting Azure billing ingestion...")

    # Check input file
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Azure input file not found: {INPUT_FILE}"
        )

    # Read CSV
    df = pd.read_csv(INPUT_FILE)

    # Validate columns
    missing = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing Azure columns: {missing}"
        )

    # Convert date
    df["Date"] = pd.to_datetime(
        df["Date"],
        errors="coerce"
    )

    # Convert cost
    df["CostInBillingCurrency"] = pd.to_numeric(
        df["CostInBillingCurrency"],
        errors="coerce"
    )

    # Remove invalid records
    df = df.dropna(
        subset=[
            "Date",
            "CostInBillingCurrency"
        ]
    ).copy()

    # Add provider information
    df["source_provider"] = "Azure"

    # Create output folder
    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # Save output
    df.to_csv(OUTPUT_FILE, index=False)

    print("\nAZURE INGESTION SUCCESSFUL")
    print("--------------------------")
    print("Rows loaded:", len(df))
    print(
        "Total Azure Cost:",
        round(df["CostInBillingCurrency"].sum(), 4)
    )
    print("Output:", OUTPUT_FILE)

    return df


if __name__ == "__main__":
    ingest_azure()