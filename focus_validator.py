from pathlib import Path
import pandas as pd

from focus_schema import (
    FOCUS_COLUMNS,
    REQUIRED_CORE_COLUMNS
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = (
    PROJECT_ROOT
    / "outputs"
    / "focus_normalized_billing.csv"
)


def validate_focus():

    print("\nFOCUS DATA VALIDATION")
    print("---------------------")

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            "Normalized billing file not found. "
            "Run focus_normalizer.py first."
        )

    df = pd.read_csv(INPUT_FILE)

    # Check common schema columns
    missing_columns = [
        col for col in FOCUS_COLUMNS
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing columns: {missing_columns}"
        )

    print("PASS: All core schema columns exist")

    # Check required fields
    for col in REQUIRED_CORE_COLUMNS:

        if df[col].isna().any():
            raise ValueError(
                f"NULL values found in {col}"
            )

    print("PASS: Required fields have no NULL values")

    # Check numeric costs
    for col in ["BilledCost", "EffectiveCost"]:

        df[col] = pd.to_numeric(
            df[col], errors="coerce"
        )

        if df[col].isna().any():
            raise ValueError(
                f"Invalid numeric values in {col}"
            )

    print("PASS: Cost columns are numeric")

    # Check provider names
    providers = set(df["ProviderName"].unique())

    if not providers.issubset({"AWS", "Azure"}):
        raise ValueError(
            f"Unexpected provider values: {providers}"
        )

    if providers != {"AWS", "Azure"}:
        raise ValueError(
            "Both AWS and Azure records must exist"
        )

    print("PASS: AWS and Azure records detected")

    # Check billing periods
    start = pd.to_datetime(
        df["BillingPeriodStart"], utc=True
    )

    end = pd.to_datetime(
        df["BillingPeriodEnd"], utc=True
    )

    if (start >= end).any():
        raise ValueError(
            "Invalid billing period boundaries"
        )

    print("PASS: Billing period boundaries valid")

    # Check charge periods
    charge_start = pd.to_datetime(
        df["ChargePeriodStart"], utc=True
    )

    charge_end = pd.to_datetime(
        df["ChargePeriodEnd"], utc=True
    )

    if (charge_start >= charge_end).any():
        raise ValueError(
            "Invalid charge period boundaries"
        )

    print("PASS: Charge period boundaries valid")

    # Check record count
    if len(df) != 24:
        raise ValueError(
            f"Expected 24 rows, found {len(df)}"
        )

    print("PASS: 24 billing records found")

    print("\nALL DAY 2 CORE VALIDATION TESTS PASSED!")
    print("Total records:", len(df))
    print("Providers:", ", ".join(sorted(providers)))
    print(
        "Total billed cost:",
        round(df["BilledCost"].sum(), 4)
    )


if __name__ == "_main_":
    validate_focus()