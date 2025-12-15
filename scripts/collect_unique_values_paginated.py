# collect_unique_values_paginated.py
import os
import json
import time
import requests
import pandas as pd
from tqdm import tqdm
from pathlib import Path
from dotenv import load_dotenv
from collections import defaultdict

# ------------------------------------------------------------------
# Load API key
# ------------------------------------------------------------------
load_dotenv()
API_KEY = os.getenv("DATAGOVINDIA_API_KEY")
if not API_KEY:
    raise RuntimeError("Set DATAGOVINDIA_API_KEY in .env")

# ------------------------------------------------------------------
# Paths
# ------------------------------------------------------------------
METADATA_PATH = "filtered_metadata.parquet"
SAMPLES_DIR = Path("dataset_samples")
OUTPUT_PATH = "entity_values_paginated.json"

# ------------------------------------------------------------------
# Load metadata
# ------------------------------------------------------------------
if not Path(METADATA_PATH).exists():
    raise FileNotFoundError("Run collect_metadata.py first")
meta_df = pd.read_parquet(METADATA_PATH)
print(f"Collecting unique values (paginated) from {len(meta_df)} datasets...")

# ------------------------------------------------------------------
# WHITELIST: Only these field groups are allowed
# ------------------------------------------------------------------
WHITELIST = {
    "state":   ["state", "State", "state_name", "states__ut", "states___uts", "state__ut"],
    "district":["district", "District", "district_name"],
    "crop":    ["crop", "Crop", "name_of_crop", "commodity", "Commodity", "food_commodity"],
    "season":  ["season", "Season"],
    "variety": ["variety", "Variety"],
    "market":  ["market", "Market"]
}

ALLOWED_FIELDS = {field for fields in WHITELIST.values() for field in fields}

# ------------------------------------------------------------------
# Storage: exact_field_name → set of unique values
# ------------------------------------------------------------------
unique_values: dict[str, set[str]] = defaultdict(set)

# ------------------------------------------------------------------
# API URL
# ------------------------------------------------------------------
RESOURCE_URL = "https://api.data.gov.in/resource"

# ------------------------------------------------------------------
# Pagination settings
# ------------------------------------------------------------------
LIMIT = 1000
STAGNANT_THRESHOLD = 3  # Stop if no new values for this many pages
SLEEP_SEC = 0.5  # To avoid rate limits

# ------------------------------------------------------------------
# Main loop
# ------------------------------------------------------------------
stats = {
    "total": 0,
    "fetched": 0,
    "empty": 0,
    "skipped_no_sample": 0,
    "skipped_no_allowed_filters": 0
}

for _, row in tqdm(meta_df.iterrows(), total=len(meta_df), desc="Fetching"):
    stats["total"] += 1
    resource_id = row["resource_id"]

    # Load saved sample (contains api_filters)
    json_path = SAMPLES_DIR / f"{resource_id}.json"
    if not json_path.exists():
        stats["skipped_no_sample"] += 1
        continue

    with open(json_path, "r", encoding="utf-8") as f:
        payload = json.load(f)

    api_filters = payload.get("api_filters", [])
    if not api_filters:
        stats["skipped_no_allowed_filters"] += 1
        continue

    # Relevant whitelisted fields for this dataset
    relevant_filters = [f for f in api_filters if f in ALLOWED_FIELDS]
    if not relevant_filters:
        stats["skipped_no_allowed_filters"] += 1
        continue

    # For each relevant field, paginate and collect uniques until stagnant
    pages_fetched = 0
    for field in relevant_filters:
        field_set = unique_values[field]
        old_size = len(field_set)
        offset = 0
        stagnant_pages = 0

        while True:
            try:
                resp = requests.get(
                    f"{RESOURCE_URL}/{resource_id}",
                    params={
                        "api-key": API_KEY,
                        "format": "json",
                        "limit": LIMIT,
                        "offset": offset
                    },
                    timeout=30
                )
                resp.raise_for_status()
                data = resp.json()
                records = data.get("records", [])
            except Exception as e:
                print(f"ERROR fetching {resource_id} offset {offset}: {e}")
                break

            if not records:
                break

            # Collect values
            added = False
            for rec in records:
                value = rec.get(field)
                if value is not None:
                    val_str = str(value).strip()
                    if val_str and val_str.upper() != "NA":
                        if val_str not in field_set:
                            field_set.add(val_str)
                            added = True

            pages_fetched += 1
            new_size = len(field_set)

            if not added:
                stagnant_pages += 1
                if stagnant_pages >= STAGNANT_THRESHOLD:
                    print(f"Stopped for {resource_id} field '{field}' at offset {offset}: no new values")
                    break
            else:
                stagnant_pages = 0

            offset += LIMIT
            time.sleep(SLEEP_SEC)  # Rate limit safety

    if pages_fetched > 0:
        stats["fetched"] += 1

# ------------------------------------------------------------------
# Save: convert sets → sorted lists
# ------------------------------------------------------------------
unique_values_json = {field: sorted(list(values)) for field, values in unique_values.items()}

with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
    json.dump(unique_values_json, f, indent=2, ensure_ascii=False)

# ------------------------------------------------------------------
# Final Report
# ------------------------------------------------------------------
print("\n=== Collection complete ===")
print(f"  Total datasets processed            : {stats['total']}")
print(f"  Fetched records (≥1 page)           : {stats['fetched']}")
print(f"  Empty responses                     : {stats['empty']}")
print(f"  Skipped (no sample file)            : {stats['skipped_no_sample']}")
print(f"  Skipped (no whitelisted filters)    : {stats['skipped_no_allowed_filters']}")
print(f"  Output file                         : {OUTPUT_PATH}")
print(f"  Distinct fields collected           : {len(unique_values_json)}")
print(f"  Example fields                      : {list(unique_values_json.keys())[:10]}")