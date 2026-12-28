import pandas as pd
from pathlib import Path

aws_file = Path("data/ingested/aws_billing_raw.csv")
azure_file = Path("data/ingested/azure_billing_raw.csv")

# Check files exist
assert aws_file.exists(), "AWS output missing"
assert azure_file.exists(), "Azure output missing"

# Read files
aws = pd.read_csv(aws_file)
azure = pd.read_csv(azure_file)

# Test record counts
assert len(aws) == 12, "AWS record count incorrect"
assert len(azure) == 12, "Azure record count incorrect"

# Test provider names
assert (aws["source_provider"] == "AWS").all()
assert (azure["source_provider"] == "Azure").all()

# Test cost values
assert pd.to_numeric(
    aws["lineItem/UnblendedCost"],
    errors="coerce"
).notna().all()

assert pd.to_numeric(
    azure["CostInBillingCurrency"],
    errors="coerce"
).notna().all()

print("\nALL DAY 1 TESTS PASSED!")
print("AWS records:", len(aws))
print("Azure records:", len(azure))
print("AWS cost:", aws["lineItem/UnblendedCost"].sum())
print("Azure cost:", azure["CostInBillingCurrency"].sum())