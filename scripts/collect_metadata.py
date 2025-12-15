# collect_metadata.py
import os
import pandas as pd
from datagovindia import DataGovIndia
from dotenv import load_dotenv

# ------------------------------------------------------------------
# Load API key
# ------------------------------------------------------------------
load_dotenv()
API_KEY = os.getenv("DATAGOVINDIA_API_KEY")
if not API_KEY:
    raise RuntimeError("Set DATAGOVINDIA_API_KEY in .env")

# ------------------------------------------------------------------
# Initialize (uses cached metadata – no sync)
# ------------------------------------------------------------------
datagovin = DataGovIndia()

# ------------------------------------------------------------------
# Good KCC – only this one is allowed
# ------------------------------------------------------------------
GOOD_KCC_ID = "cef25fe2-9231-4128-8aec-2c948fedd43f"

# ------------------------------------------------------------------
# Search MAFW + IMD
# ------------------------------------------------------------------
print("Searching MAFW...")
MAFW = datagovin.search(
    'Ministry of Agriculture and Farmers Welfare',
    search_fields=['orgs']
)

print("Searching IMD...")
IMD = datagovin.search(
    'India Meteorological Department (IMD)',
    search_fields=['orgs']
)

# ------------------------------------------------------------------
# Combine
# ------------------------------------------------------------------
combined = pd.concat([MAFW, IMD])

# ------------------------------------------------------------------
# KCC Filtering: Keep only the GOOD KCC
# ------------------------------------------------------------------
print("Filtering KCC datasets...")
kcc_mask = combined['title'].str.contains('Kisan Call Centre|KCC', case=False, na=False)
kcc_datasets = combined[kcc_mask]

print(f"Found {len(kcc_datasets)} KCC datasets → keeping only GOOD_KCC_ID")

# Keep only the good KCC
good_kcc = kcc_datasets[kcc_datasets['resource_id'] == GOOD_KCC_ID]

# Remove all KCCs, then add back only the good one
filtered = combined[~kcc_mask].copy()
if not good_kcc.empty:
    filtered = pd.concat([filtered, good_kcc])

# ------------------------------------------------------------------
# Deduplicate by resource_id
# ------------------------------------------------------------------
filtered = filtered.drop_duplicates(subset='resource_id').reset_index(drop=True)

# ------------------------------------------------------------------
# Save
# ------------------------------------------------------------------
filtered.to_parquet("filtered_metadata.parquet", index=False)
print(f"\nFiltered to {len(filtered)} datasets")
print(f"  MAFW: {len(MAFW)}")
print(f"  IMD:  {len(IMD)}")
print(f"  KCC kept: {1 if not good_kcc.empty else 0}")
print("Saved → filtered_metadata.parquet")