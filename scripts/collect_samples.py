# collect_samples.py
import os
import json
import sqlite3
import requests
import pandas as pd
from tqdm import tqdm
from pathlib import Path
from dotenv import load_dotenv
from collections import Counter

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
SAMPLES_DIR = Path("dataset_samples")
SAMPLES_DIR.mkdir(exist_ok=True)
METADATA_PATH = "filtered_metadata.parquet"
DB_PATH = "datasets.db"

# ------------------------------------------------------------------
# Load metadata
# ------------------------------------------------------------------
if not Path(METADATA_PATH).exists():
    raise FileNotFoundError("Run collect_metadata.py first")
meta_df = pd.read_parquet(METADATA_PATH)
print(f"Sampling {len(meta_df)} datasets...")

# ------------------------------------------------------------------
# SQLite
# ------------------------------------------------------------------
conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()
cur.execute("""
CREATE TABLE IF NOT EXISTS samples (
    resource_id TEXT PRIMARY KEY,
    sample_json TEXT,
    api_filters TEXT,
    updated_at TEXT
)
""")

# ------------------------------------------------------------------
# API URL – only resource (data) endpoint
# ------------------------------------------------------------------
RESOURCE_URL = "https://api.data.gov.in/resource"

# ------------------------------------------------------------------
# Helper: Extract filters from sample records
# ------------------------------------------------------------------
def extract_filters_from_sample(records):
    """
    Return list of field names that appear in **every** record.
    Example:
        records → [{"state": "...", "district": "..."}, ...]
        → ["state", "district"]
    """
    if not records:
        return []
    
    # Count how many rows have each field
    field_counts = Counter()
    for rec in records:
        field_counts.update(rec.keys())
    
    total_rows = len(records)
    # Keep only fields present in ALL rows
    consistent_fields = [
        field for field, count in field_counts.items()
        if count == total_rows
    ]
    return sorted(consistent_fields)  # alphabetical for consistency

# ------------------------------------------------------------------
# Main loop
# ------------------------------------------------------------------
stats = {"total": 0, "has_filters": 0, "empty": 0}

for _, row in tqdm(meta_df.iterrows(), total=len(meta_df), desc="Sampling"):
    stats["total"] += 1
    resource_id = row["resource_id"]
    json_path = SAMPLES_DIR / f"{resource_id}.json"

    if json_path.exists():
        continue

    try:
        # -------------------------------
        # 1. Get RECORDS
        # -------------------------------
        resp = requests.get(
            f"{RESOURCE_URL}/{resource_id}",
            params={"api-key": API_KEY, "format": "json", "limit": 5},
            timeout=30
        )
        resp.raise_for_status()
        data = resp.json()
        records = data.get("records", [])

        if not records:
            stats["empty"] += 1
            continue

        # -------------------------------
        # 2. Extract FILTERS from sample
        # -------------------------------
        api_filters = extract_filters_from_sample(records)
        if api_filters:
            stats["has_filters"] += 1

        # -------------------------------
        # 3. Clean sample (remove date_created/updated)
        # -------------------------------
        sample_clean = [
            {k: v for k, v in rec.items() if k not in ("date_created", "date_updated")}
            for rec in records
        ]

        # -------------------------------
        # 4. Save
        # -------------------------------
        payload = {
            "sample": sample_clean,
            "api_filters": api_filters
        }
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)

        cur.execute(
            "INSERT OR REPLACE INTO samples VALUES (?,?,?,datetime('now'))",
            (resource_id, json.dumps(sample_clean), json.dumps(api_filters))
        )

    except Exception as e:
        print(f"ERROR {resource_id}: {e}")
        continue

# ------------------------------------------------------------------
# Final Report
# ------------------------------------------------------------------
conn.commit()
conn.close()

print(f"\nSampling complete!")
print(f"  Total datasets: {stats['total']}")
print(f"  With filters:   {stats['has_filters']}")
print(f"  Empty records:  {stats['empty']}")
print(f"  Samples saved:  {len(list(SAMPLES_DIR.glob('*.json')))}")