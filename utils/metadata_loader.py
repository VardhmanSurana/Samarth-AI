"""
Metadata Loader
Loads API metadata from both JSON files and parquet fallback.
"""
import json
import pandas as pd
from pathlib import Path
from typing import Dict, Optional


class MetadataLoader:
    """Load and cache API metadata from multiple sources."""
    
    def __init__(
        self,
        metadata_dir: str = "data/metadata",
        parquet_path: str = "filtered_metadata.parquet"
    ):
        self.metadata_dir = Path(metadata_dir)
        self.parquet_path = Path(parquet_path)
        self._cache = {}
        self._parquet_df = None
    
    def _load_parquet(self) -> pd.DataFrame:
        """Load parquet file once and cache it."""
        if self._parquet_df is None:
            if self.parquet_path.exists():
                self._parquet_df = pd.read_parquet(self.parquet_path)
            else:
                self._parquet_df = pd.DataFrame()
        return self._parquet_df
    
    def get_metadata(self, resource_id: str) -> Optional[Dict]:
        """
        Get metadata for a resource ID.
        First tries JSON file, then falls back to parquet.
        
        Args:
            resource_id: API resource ID
            
        Returns:
            Metadata dict or None if not found
        """
        # Check cache
        if resource_id in self._cache:
            return self._cache[resource_id]
        
        # Try JSON file first
        json_path = self.metadata_dir / f"{resource_id}.json"
        if json_path.exists():
            with open(json_path, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
                self._cache[resource_id] = metadata
                return metadata
        
        # Fallback to parquet
        df = self._load_parquet()
        if not df.empty:
            row = df[df['resource_id'] == resource_id]
            if not row.empty:
                metadata = self._parquet_to_metadata(row.iloc[0])
                self._cache[resource_id] = metadata
                return metadata
        
        return None
    
    def _parquet_to_metadata(self, row: pd.Series) -> Dict:
        """
        Convert parquet row to metadata dict.
        Extracts field names from the 'fields' column.
        """
        # Get fields (api_filters)
        fields = row.get('fields', [])
        if isinstance(fields, str):
            fields = eval(fields)  # Convert string representation to list
        elif hasattr(fields, 'tolist'):
            fields = fields.tolist()
        else:
            fields = list(fields) if fields is not None else []
        
        # Create basic metadata
        metadata = {
            "resource_id": row.get('resource_id', ''),
            "title": str(row.get('title', '')),
            "description": str(row.get('description', '')),
            "api_filters": fields,
            "filter_mapping": {},
            "filters": {},
            "learned_mappings": {},
            "rag_metadata": {
                "keywords": [],
                "has_state_filter": False,
                "has_district_filter": False,
                "has_crop_filter": False,
                "has_temporal_filter": False,
                "has_price_filter": False
            }
        }
        
        # Auto-generate filter_mapping from fields
        metadata["filter_mapping"] = self._generate_filter_mapping(fields)
        
        # Update rag_metadata flags
        filter_mapping = metadata["filter_mapping"]
        metadata["rag_metadata"]["has_state_filter"] = "state" in filter_mapping
        metadata["rag_metadata"]["has_district_filter"] = "district" in filter_mapping
        metadata["rag_metadata"]["has_crop_filter"] = "crop" in filter_mapping
        metadata["rag_metadata"]["has_temporal_filter"] = "date" in filter_mapping or "year" in filter_mapping
        metadata["rag_metadata"]["has_price_filter"] = "price" in filter_mapping
        
        return metadata
    
    def _generate_filter_mapping(self, fields: list) -> Dict[str, str]:
        """
        Generate filter_mapping from field names.
        Maps user concepts to actual API field names.
        """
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
        
        mapping = {}
        fields_lower = {f.lower(): f for f in fields}
        
        for concept, possible_names in USER_CONCEPTS.items():
            for name in possible_names:
                if name.lower() in fields_lower:
                    mapping[concept] = fields_lower[name.lower()]
                    break
        
        return mapping
    
    def get_api_filters(self, resource_id: str) -> list:
        """Get list of available filters for an API."""
        metadata = self.get_metadata(resource_id)
        if metadata:
            return metadata.get("api_filters", [])
        return []
    
    def get_filter_mapping(self, resource_id: str) -> Dict[str, str]:
        """Get filter mapping for an API."""
        metadata = self.get_metadata(resource_id)
        if metadata:
            return metadata.get("filter_mapping", {})
        return {}


# Global instance
_loader = None

def get_metadata_loader() -> MetadataLoader:
    """Get or create global metadata loader instance."""
    global _loader
    if _loader is None:
        _loader = MetadataLoader()
    return _loader


# ------------------------------------------------------------------
# Test
# ------------------------------------------------------------------
if __name__ == "__main__":
    loader = MetadataLoader()
    
    # Test with a known resource ID
    resource_id = "9ef84268-d588-465a-a308-a864a43d0070"
    
    print(f"Testing metadata loader for: {resource_id}\n")
    
    metadata = loader.get_metadata(resource_id)
    
    if metadata:
        print(f"✓ Metadata found")
        print(f"  Title: {metadata['title'][:60]}...")
        print(f"  API Filters: {metadata['api_filters'][:5]}")
        print(f"  Filter Mapping: {metadata['filter_mapping']}")
        print(f"  RAG Metadata: {metadata['rag_metadata']}")
    else:
        print("✗ Metadata not found")
    
    # Test filter mapping
    print(f"\nFilter Mapping:")
    filter_mapping = loader.get_filter_mapping(resource_id)
    for concept, field in filter_mapping.items():
        print(f"  {concept} → {field}")
