from pathlib import Path
import json
import pandas as pd

from focus_schema import FOCUS_COLUMNS

# Find the main project directory
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Input files from Day 1
AWS_FILE = PROJECT_ROOT / "data" / "ingested" / "aws_billing_raw.csv"
AZURE_FILE = PROJECT_ROOT / "data" / "ingested" / "azure_billing_raw.csv"

# Output file
OUTPUT_FILE = PROJECT_ROOT / "outputs" / "focus_normalized_billing.csv"


def get_billing_period(date_series):
    dates = pd.to_datetime(date_series, errors="coerce", utc=True)

    start = (
        dates.dt.to_period("M")
        .dt.to_timestamp()
        .dt.tz_localize("UTC")
    )

    end = start + pd.offsets.MonthBegin(1)

    return start, end


def normalize_aws():
    print("Reading AWS billing data...")

    if not AWS_FILE.exists():
        raise FileNotFoundError(f"AWS file missing: {AWS_FILE}")

    df = pd.read_csv(AWS_FILE)

    start = pd.to_datetime(
        df["lineItem/UsageStartDate"], utc=True
    )
    end = pd.to_datetime(
        df["lineItem/UsageEndDate"], utc=True
    )

    cost = pd.to_numeric(
        df["lineItem/UnblendedCost"], errors="coerce"
    )

    billing_start, billing_end = get_billing_period(start)

    result = pd.DataFrame(index=df.index)

    result["AvailabilityZone"] = None
    result["BilledCost"] = cost
    result["BillingAccountId"] = "AWS-MOCK-BILLING-ACCOUNT"
    result["BillingAccountName"] = "AWS Mock Billing Account"
    result["BillingCurrency"] = df["lineItem/CurrencyCode"]

    result["BillingPeriodStart"] = billing_start
    result["BillingPeriodEnd"] = billing_end

    result["ChargeCategory"] = "Usage"
    result["ChargeDescription"] = df["lineItem/UsageType"]

    result["ChargePeriodStart"] = start
    result["ChargePeriodEnd"] = end

    # Mock assumption: usage-only rows have no
    # commitment purchases or separate amortization.
    result["EffectiveCost"] = cost

    result["InvoiceIssuerName"] = "AWS"
    result["ProviderName"] = "AWS"
    result["PublisherName"] = "Amazon Web Services"

    result["RegionId"] = df["product/region"]
    result["RegionName"] = df["product/region"]

    result["ResourceId"] = df["lineItem/ResourceId"]
    result["ResourceName"] = df["lineItem/ResourceId"]

    result["ServiceCategory"] = df["product/servicecode"]
    result["ServiceName"] = df["lineItem/ProductCode"]

    result["SubAccountId"] = df["lineItem/UsageAccountId"]
    result["SubAccountName"] = df["lineItem/UsageAccountId"]

    result["Tags"] = df.apply(
        lambda row: json.dumps({
            "environment": row.get(
                "resourceTags/user:environment"
            ),
            "team": row.get("resourceTags/user:team")
        }),
        axis=1
    )

    return result




# NEW FUNCTION - PASTE HERE
def get_azure_category(service):

    service = str(service).lower()

    if "compute" in service:
        return "Compute"

    elif "storage" in service:
        return "Storage"

    elif "sql" in service:
        return "Databases"

    elif "network" in service:
        return "Networking"

    elif "containerservice" in service:
        return "Containers"

    elif "synapse" in service:
        return "Analytics"

    else:
        return "Other"
    

    




def normalize_azure():
    print("Reading Azure billing data...")

    if not AZURE_FILE.exists():
        raise FileNotFoundError(f"Azure file missing: {AZURE_FILE}")

    df = pd.read_csv(AZURE_FILE)

    date = pd.to_datetime(
    df["Date"],
    errors="coerce",
    utc=True
)

    cost = pd.to_numeric(
        df["CostInBillingCurrency"], errors="coerce"
    )

    billing_start, billing_end = get_billing_period(date)

    result = pd.DataFrame(index=df.index)

    result["AvailabilityZone"] = None
    result["BilledCost"] = cost

    # Synthetic billing account for our mock dataset.
    result["BillingAccountId"] = "AZURE-MOCK-BILLING-ACCOUNT"
    result["BillingAccountName"] = df["BillingAccountName"]
    result["BillingCurrency"] = df["BillingCurrency"]

    result["BillingPeriodStart"] = billing_start
    result["BillingPeriodEnd"] = billing_end

    result["ChargeCategory"] = "Usage"
    result["ChargeDescription"] = df["MeterName"]

    result["ChargePeriodStart"] = date
    result["ChargePeriodEnd"] = date + pd.Timedelta(days=1)

    # Mock assumption: no separate commitment amortization.
    result["EffectiveCost"] = cost

    result["InvoiceIssuerName"] = "Microsoft"
    result["ProviderName"] = "Azure"
    result["PublisherName"] = df["PublisherName"]

    result["RegionId"] = df["ResourceLocation"]
    result["RegionName"] = df["ResourceLocation"]

    result["ResourceId"] = df["ResourceId"]
    result["ResourceName"] = df["ResourceId"]

    result["ServiceCategory"] = df["ConsumedService"].apply(
    get_azure_category
)
    result["ServiceName"] = df["ConsumedService"]

    result["SubAccountId"] = df["SubscriptionId"]
    result["SubAccountName"] = df["SubscriptionId"]

    result["Tags"] = df.apply(
        lambda row: json.dumps({
            "environment": row.get("Tag_environment"),
            "team": row.get("Tag_team")
        }),
        axis=1
    )

    return result


def run_normalization():

    print("\nFINOPSFLOW FOCUS NORMALIZATION")
    print("--------------------------------")

    aws = normalize_aws()
    azure = normalize_azure()

    # Combine AWS and Azure
    combined = pd.concat(
        [aws, azure],
        ignore_index=True
    )

    # Arrange columns consistently
    combined = combined[FOCUS_COLUMNS]

    # Validate basic numeric fields
    combined["BilledCost"] = pd.to_numeric(
        combined["BilledCost"], errors="coerce"
    )

    combined["EffectiveCost"] = pd.to_numeric(
        combined["EffectiveCost"], errors="coerce"
    )

    # Save unified output
    OUTPUT_FILE.parent.mkdir(
        parents=True, exist_ok=True
    )

    combined.to_csv(OUTPUT_FILE, index=False)

    print("\nNORMALIZATION SUCCESSFUL")
    print("------------------------")
    print("AWS records:", len(aws))
    print("Azure records:", len(azure))
    print("Total records:", len(combined))
    print("AWS cost:", round(aws["BilledCost"].sum(), 4))
    print("Azure cost:", round(azure["BilledCost"].sum(), 4))
    print(
        "Combined cost:",
        round(combined["BilledCost"].sum(), 4)
    )
    print("Output:", OUTPUT_FILE)


if __name__ == "__main__":
    run_normalization()