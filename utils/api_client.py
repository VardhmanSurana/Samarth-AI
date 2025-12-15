"""
API Client for data.gov.in
Handles rate limiting, pagination, and response validation.
"""
import os
import time
import requests
from typing import Dict, List, Optional
from dotenv import load_dotenv

load_dotenv()

class DataGovAPIClient:
    """Client for data.gov.in API with rate limiting and error handling."""
    
    BASE_URL = "https://api.data.gov.in/resource"
    
    def __init__(self, api_key: Optional[str] = None, rate_limit_delay: float = 0.5):
        self.api_key = api_key or os.getenv("DATAGOVINDIA_API_KEY")
        if not self.api_key:
            raise ValueError("DATAGOVINDIA_API_KEY not found in environment")
        
        self.rate_limit_delay = rate_limit_delay
        self.last_request_time = 0
    
    def _rate_limit(self):
        """Enforce rate limiting between requests."""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.rate_limit_delay:
            time.sleep(self.rate_limit_delay - elapsed)
        self.last_request_time = time.time()
    
    def fetch(
        self,
        resource_id: str,
        filters: Optional[Dict[str, str]] = None,
        limit: int = 100,
        offset: int = 0,
        timeout: int = 30
    ) -> Dict:
        """
        Fetch data from a resource.
        
        Args:
            resource_id: API resource ID
            filters: Dict of filter_name: value pairs
            limit: Max records to fetch
            offset: Pagination offset
            timeout: Request timeout in seconds
            
        Returns:
            Dict with 'records', 'total', 'success' keys
        """
        self._rate_limit()
        
        # Build params
        params = {
            "api-key": self.api_key,
            "format": "json",
            "limit": limit,
            "offset": offset
        }
        
        # Add filters as individual query parameters
        if filters:
            for filter_name, filter_value in filters.items():
                params[f"filters[{filter_name}]"] = filter_value
        
        try:
            response = requests.get(
                f"{self.BASE_URL}/{resource_id}",
                params=params,
                timeout=timeout
            )
            response.raise_for_status()
            data = response.json()
            
            records = data.get("records", [])
            
            return {
                "success": len(records) > 0,
                "records": records,
                "total": data.get("total", len(records)),
                "resource_id": resource_id,
                "filters_used": filters or {}
            }
            
        except requests.exceptions.Timeout:
            return {
                "success": False,
                "error": "Request timeout",
                "records": [],
                "total": 0
            }
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "error": str(e),
                "records": [],
                "total": 0
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Unexpected error: {str(e)}",
                "records": [],
                "total": 0
            }
    
    def fetch_all(
        self,
        resource_id: str,
        filters: Optional[Dict[str, str]] = None,
        max_records: int = 1000,
        batch_size: int = 100
    ) -> List[Dict]:
        """
        Fetch all records with pagination.
        
        Args:
            resource_id: API resource ID
            filters: Dict of filter_name: value pairs
            max_records: Maximum total records to fetch
            batch_size: Records per request
            
        Returns:
            List of all records
        """
        all_records = []
        offset = 0
        
        while len(all_records) < max_records:
            result = self.fetch(
                resource_id=resource_id,
                filters=filters,
                limit=batch_size,
                offset=offset
            )
            
            if not result["success"] or not result["records"]:
                break
            
            all_records.extend(result["records"])
            
            # Check if we got all records
            if len(result["records"]) < batch_size:
                break
            
            offset += batch_size
        
        return all_records[:max_records]
    
    def test_connection(self) -> bool:
        """Test if API key is valid."""
        try:
            # Use a known resource ID for testing
            result = self.fetch(
                resource_id="9ef84268-d588-465a-a308-a864a43d0070",
                limit=1
            )
            return result["success"]
        except Exception:
            return False


# ------------------------------------------------------------------
# Test
# ------------------------------------------------------------------
if __name__ == "__main__":
    client = DataGovAPIClient()
    
    print("Testing API connection...")
    if client.test_connection():
        print("✓ API connection successful")
    else:
        print("✗ API connection failed")
    
    print("\nFetching sample data...")
    result = client.fetch(
        resource_id="9ef84268-d588-465a-a308-a864a43d0070",
        filters={"state": "Maharashtra"},
        limit=5
    )
    
    print(f"Success: {result['success']}")
    print(f"Records: {len(result['records'])}")
    if result['records']:
        print(f"Sample: {result['records'][0]}")
