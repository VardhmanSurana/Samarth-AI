"""
Bootstrap script to enhance metadata with filter_mapping, learned_mappings, and rag_metadata.
Converts SQLite DB to JSON files (one per resource_id).
"""
import os
import json
import sqlite3
import pandas as pd
from pathlib import Path
from collections import defaultdict
from tqdm import tqdm

# ------------------------------------------------------------------
# Configuration
# ------------------------------------------------------------------
METADATA_PARQUET = Path("filtered_metadata.parquet")
SAMPLES_DB = Path("datasets.db")
SAMPLES_DIR = Path("dataset_samples")
OUTPUT_DIR = Path("data/metadata")
ENTITY_VALUES = Path("entity_values.json")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ------------------------------------------------------------------
# User Concept Mapping (canonical names)
# These are the concepts users will use in queries
# ------------------------------------------------------------------
USER_CONCEPTS = {
    "state": ["state", "State", "state_name", "statename", "states__ut", "states___uts", "state__ut"],
    "district": ["district", "District", "district_name", "districtname"],
    "crop": ["crop", "Crop", "name_of_crop", "commodity", "Commodity", "food_commodity"],
    "season": ["season", "Season"],
    "variety": ["variety", "Variety"],
    "market": ["market", "Market"],
    "year": ["year", "Year", "crop_year", "season_year"],
    "date": ["date", "Date", "arrival_date", "price_date"],
    "price": ["price", "modal_price", "min_price", "max_price"],
}

# ------------------------------------------------------------------
# Helper: Auto-generate filter_mapping
# ------------------------------------------------------------------
def generate_filter_mapping(api_filters: list) -> dict:
    """
    Map user concepts to actual API filter names.
    Example: {"state": "state", "crop": "commodity", "district": "district"}
    """
    mapping = {}
    api_filters_lower = {f.lower(): f for f in api_filters}  # case-insensitive lookup
    
    for concept, possible_names in USER_CONCEPTS.items():
        for name in possible_names:
            if name.lower() in api_filters_lower:
                # Use the EXACT field name from API
                mapping[concept] = api_filters_lower[name.lower()]
                break
    
    return mapping

# ------------------------------------------------------------------
# Helper: Generate RAG metadata
# ------------------------------------------------------------------
def generate_rag_metadata(api_filters: list, title: str, description: str) -> dict:
    """
    Generate metadata for RAG indexing.
    """
    # Extract keywords from title and description
    text = f"{title} {description}".lower()
    keywords = []
    
    # Domain keywords
    if any(word in text for word in ["price", "market", "mandi", "commodity"]):
        keywords.append("market_price")
    if any(word in text for word in ["production", "yield", "area", "crop"]):
        keywords.append("production")
    if any(word in text for word in ["rainfall", "weather", "climate", "temperature"]):
        keywords.append("climate")
    if any(word in text for word in ["soil", "land", "irrigation"]):
        keywords.append("agriculture_infrastructure")
    
    # Check filter availability
    filter_mapping = generate_filter_mapping(api_filters)
    
    return {
        "keywords": keywords,
        "has_state_filter": "state" in filter_mapping,
        "has_district_filter": "district" in filter_mapping,
        "has_crop_filter": "crop" in filter_mapping,
        "has_temporal_filter": "date" in filter_mapping or "year" in filter_mapping,
        "has_price_filter": "price" in filter_mapping,
    }

# ------------------------------------------------------------------
# Main: Load data and convert
# ------------------------------------------------------------------
print("Loading metadata...")
meta_df = pd.read_parquet(METADATA_PARQUET)

print("Loading samples from SQLite...")
conn = sqlite3.connect(SAMPLES_DB)
samples_df = pd.read_sql_query("SELECT * FROM samples", conn)
conn.close()

print(f"Processing {len(meta_df)} datasets...")

stats = {
    "total": 0,
    "with_filters": 0,
    "without_filters": 0,
}

for _, row in tqdm(meta_df.iterrows(), total=len(meta_df), desc="Converting"):
    stats["total"] += 1
    resource_id = row["resource_id"]
    
    # Get sample data
    sample_row = samples_df[samples_df["resource_id"] == resource_id]
    if sample_row.empty:
        print(f"Warning: No sample for {resource_id}")
        continue
    
    sample_json = json.loads(sample_row.iloc[0]["sample_json"])
    api_filters = json.loads(sample_row.iloc[0]["api_filters"])
    
    # Generate enhanced metadata
    filter_mapping = generate_filter_mapping(api_filters)
    rag_metadata = generate_rag_metadata(
        api_filters,
        row.get("title", ""),
        row.get("description", "")
    )
    
    if filter_mapping:
        stats["with_filters"] += 1
    else:
        stats["without_filters"] += 1
    
    # Create enhanced metadata structure
    enhanced_metadata = {
        "resource_id": resource_id,
        "title": str(row.get("title") or ""),
        "description": str(row.get("description") or ""),
        "domain": "agriculture" if "agriculture" in str(row.get("sectors", "")).lower() else "climate",
        "org": row.get("orgs", [])[0] if isinstance(row.get("orgs"), list) and len(row.get("orgs")) > 0 else "",
        "date_created": str(row.get("date_created") or ""),
        "date_updated": str(row.get("date_updated") or ""),
        
        # New fields
        "filter_mapping": filter_mapping,
        "filters": {f: {} for f in api_filters},  # Will be populated by learned mappings
        "learned_mappings": {},  # Empty initially, populated during runtime
        "rag_metadata": rag_metadata,
        
        # Sample data
        "sample_records": sample_json[:3],  # Keep only 3 samples for reference
        "api_filters": api_filters,
    }
    
    # Save to JSON
    output_path = OUTPUT_DIR / f"{resource_id}.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(enhanced_metadata, f, indent=2, ensure_ascii=False)

# ------------------------------------------------------------------
# Final Report
# ------------------------------------------------------------------
print("\n" + "="*60)
print("Bootstrap Complete!")
print("="*60)
print(f"Total datasets processed: {stats['total']}")
print(f"With filter mappings:     {stats['with_filters']}")
print(f"Without filter mappings:  {stats['without_filters']}")
print(f"Output directory:         {OUTPUT_DIR}")
print(f"Files created:            {len(list(OUTPUT_DIR.glob('*.json')))}")
print("\nSample filter mappings:")
sample_file = list(OUTPUT_DIR.glob("*.json"))[0]
with open(sample_file, "r") as f:
    sample = json.load(f)
print(f"  Resource: {sample['resource_id']}")
print(f"  Mapping:  {sample['filter_mapping']}")
print(f"  RAG Meta: {sample['rag_metadata']}")
