"""
Analysis Tools for Agent 3
Provides functions for data aggregation, ranking, comparison, and statistical analysis.
"""
import pandas as pd
from typing import List, Dict, Any, Optional, Tuple
from collections import defaultdict


class DataAnalyzer:
    """Tools for analyzing agricultural and climate data."""
    
    def __init__(self):
        self.results_cache = {}
    
    def to_dataframe(self, records: List[Dict]) -> pd.DataFrame:
        """Convert records to pandas DataFrame."""
        if not records:
            return pd.DataFrame()
        return pd.DataFrame(records)
    
    def find_max(
        self,
        records: List[Dict],
        value_field: str,
        group_by: Optional[str] = None,
        filter_field: Optional[str] = None,
        filter_value: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Find maximum value in dataset.
        
        Args:
            records: List of data records
            value_field: Field to find max of (e.g., "production", "price")
            group_by: Optional field to group by (e.g., "district", "state")
            filter_field: Optional field to filter on
            filter_value: Value to filter by
            
        Returns:
            Dict with max value and associated record
        """
        if not records:
            return {"error": "No records provided"}
        
        df = self.to_dataframe(records)
        
        # Apply filter if specified
        if filter_field and filter_value:
            df = df[df[filter_field].astype(str).str.lower() == str(filter_value).lower()]
        
        if df.empty:
            return {"error": "No records match filter criteria"}
        
        # Convert value field to numeric
        try:
            df[value_field] = pd.to_numeric(df[value_field], errors='coerce')
        except Exception as e:
            return {"error": f"Cannot convert {value_field} to numeric: {e}"}
        
        # Remove NaN values
        df = df.dropna(subset=[value_field])
        
        if df.empty:
            return {"error": f"No valid numeric values in {value_field}"}
        
        if group_by:
            # Check if group_by field exists in dataframe
            if group_by not in df.columns:
                # Fall back to overall max if group_by field doesn't exist
                max_idx = df[value_field].idxmax()
                max_record = df.loc[max_idx].to_dict()
                return {
                    "operation": "max",
                    "value_field": value_field,
                    "max_value": float(max_record[value_field]),
                    "record": max_record,
                    "note": f"Group field '{group_by}' not found, returning overall max"
                }
            
            # Find max for each group
            max_by_group = df.loc[df.groupby(group_by)[value_field].idxmax()]
            return {
                "operation": "max",
                "value_field": value_field,
                "group_by": group_by,
                "results": max_by_group.to_dict('records')
            }
        else:
            # Find overall max
            max_idx = df[value_field].idxmax()
            max_record = df.loc[max_idx].to_dict()
            return {
                "operation": "max",
                "value_field": value_field,
                "max_value": float(df[value_field].max()),
                "record": max_record
            }
    
    def find_min(
        self,
        records: List[Dict],
        value_field: str,
        group_by: Optional[str] = None,
        filter_field: Optional[str] = None,
        filter_value: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Find minimum value in dataset.
        
        Args:
            records: List of data records
            value_field: Field to find min of
            group_by: Optional field to group by
            filter_field: Optional field to filter on
            filter_value: Value to filter by
            
        Returns:
            Dict with min value and associated record
        """
        if not records:
            return {"error": "No records provided"}
        
        df = self.to_dataframe(records)
        
        # Apply filter if specified
        if filter_field and filter_value:
            df = df[df[filter_field].astype(str).str.lower() == str(filter_value).lower()]
        
        if df.empty:
            return {"error": "No records match filter criteria"}
        
        # Convert value field to numeric
        try:
            df[value_field] = pd.to_numeric(df[value_field], errors='coerce')
        except Exception as e:
            return {"error": f"Cannot convert {value_field} to numeric: {e}"}
        
        # Remove NaN values
        df = df.dropna(subset=[value_field])
        
        if df.empty:
            return {"error": f"No valid numeric values in {value_field}"}
        
        if group_by:
            # Check if group_by field exists in dataframe
            if group_by not in df.columns:
                # Fall back to overall min if group_by field doesn't exist
                min_idx = df[value_field].idxmin()
                min_record = df.loc[min_idx].to_dict()
                return {
                    "operation": "min",
                    "value_field": value_field,
                    "min_value": float(min_record[value_field]),
                    "record": min_record,
                    "note": f"Group field '{group_by}' not found, returning overall min"
                }
            
            # Find min for each group
            min_by_group = df.loc[df.groupby(group_by)[value_field].idxmin()]
            return {
                "operation": "min",
                "value_field": value_field,
                "group_by": group_by,
                "results": min_by_group.to_dict('records')
            }
        else:
            # Find overall min
            min_idx = df[value_field].idxmin()
            min_record = df.loc[min_idx].to_dict()
            return {
                "operation": "min",
                "value_field": value_field,
                "min_value": float(df[value_field].min()),
                "record": min_record
            }
    
    def calculate_average(
        self,
        records: List[Dict],
        value_field: str,
        group_by: Optional[str] = None,
        filter_field: Optional[str] = None,
        filter_value: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Calculate average (mean) of a field.
        
        Args:
            records: List of data records
            value_field: Field to calculate average of
            group_by: Optional field to group by
            filter_field: Optional field to filter on
            filter_value: Value to filter by
            
        Returns:
            Dict with average value(s)
        """
        if not records:
            return {"error": "No records provided"}
        
        df = self.to_dataframe(records)
        
        # Apply filter if specified
        if filter_field and filter_value:
            df = df[df[filter_field].astype(str).str.lower() == str(filter_value).lower()]
        
        if df.empty:
            return {"error": "No records match filter criteria"}
        
        # Convert value field to numeric
        try:
            df[value_field] = pd.to_numeric(df[value_field], errors='coerce')
        except Exception as e:
            return {"error": f"Cannot convert {value_field} to numeric: {e}"}
        
        # Remove NaN values
        df = df.dropna(subset=[value_field])
        
        if df.empty:
            return {"error": f"No valid numeric values in {value_field}"}
        
        if group_by:
            # Check if group_by field exists
            if group_by not in df.columns:
                avg_value = float(df[value_field].mean())
                return {
                    "operation": "average",
                    "value_field": value_field,
                    "average": avg_value,
                    "count": len(df),
                    "note": f"Group field '{group_by}' not found, returning overall average"
                }
            
            # Calculate average for each group
            avg_by_group = df.groupby(group_by)[value_field].mean().reset_index()
            avg_by_group.columns = [group_by, f"avg_{value_field}"]
            return {
                "operation": "average",
                "value_field": value_field,
                "group_by": group_by,
                "results": avg_by_group.to_dict('records')
            }
        else:
            # Calculate overall average
            avg_value = float(df[value_field].mean())
            return {
                "operation": "average",
                "value_field": value_field,
                "average": avg_value,
                "count": len(df)
            }
    
    def calculate_sum(
        self,
        records: List[Dict],
        value_field: str,
        group_by: Optional[str] = None,
        filter_field: Optional[str] = None,
        filter_value: Optional[str] = None
    ) -> Dict[str, Any]:
        """Calculate sum of a field."""
        if not records:
            return {"error": "No records provided"}
        
        df = self.to_dataframe(records)
        
        # Apply filter
        if filter_field and filter_value:
            df = df[df[filter_field].astype(str).str.lower() == str(filter_value).lower()]
        
        if df.empty:
            return {"error": "No records match filter criteria"}
        
        # Convert to numeric
        try:
            df[value_field] = pd.to_numeric(df[value_field], errors='coerce')
        except Exception as e:
            return {"error": f"Cannot convert {value_field} to numeric: {e}"}
        
        df = df.dropna(subset=[value_field])
        
        if df.empty:
            return {"error": f"No valid numeric values in {value_field}"}
        
        if group_by:
            # Check if group_by field exists
            if group_by not in df.columns:
                sum_value = float(df[value_field].sum())
                return {
                    "operation": "sum",
                    "value_field": value_field,
                    "sum": sum_value,
                    "count": len(df),
                    "note": f"Group field '{group_by}' not found, returning overall sum"
                }
            
            sum_by_group = df.groupby(group_by)[value_field].sum().reset_index()
            sum_by_group.columns = [group_by, f"sum_{value_field}"]
            return {
                "operation": "sum",
                "value_field": value_field,
                "group_by": group_by,
                "results": sum_by_group.to_dict('records')
            }
        else:
            total = float(df[value_field].sum())
            return {
                "operation": "sum",
                "value_field": value_field,
                "total": total,
                "count": len(df)
            }
    
    def rank_top_n(
        self,
        records: List[Dict],
        value_field: str,
        n: int = 10,
        ascending: bool = False,
        group_by: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Rank records by a field and return top N.
        
        Args:
            records: List of data records
            value_field: Field to rank by
            n: Number of top records to return
            ascending: If True, return lowest values (bottom N)
            group_by: Optional field to identify each record
            
        Returns:
            Dict with ranked results
        """
        if not records:
            return {"error": "No records provided"}
        
        df = self.to_dataframe(records)
        
        # Convert to numeric
        try:
            df[value_field] = pd.to_numeric(df[value_field], errors='coerce')
        except Exception as e:
            return {"error": f"Cannot convert {value_field} to numeric: {e}"}
        
        df = df.dropna(subset=[value_field])
        
        if df.empty:
            return {"error": f"No valid numeric values in {value_field}"}
        
        # Sort and get top N
        df_sorted = df.sort_values(value_field, ascending=ascending).head(n)
        
        return {
            "operation": "rank",
            "value_field": value_field,
            "top_n": n,
            "ascending": ascending,
            "results": df_sorted.to_dict('records')
        }
    
    def compare_groups(
        self,
        records: List[Dict],
        value_field: str,
        group_field: str,
        groups: List[str]
    ) -> Dict[str, Any]:
        """
        Compare statistics across different groups.
        
        Args:
            records: List of data records
            value_field: Field to compare
            group_field: Field that defines groups (e.g., "state", "district")
            groups: List of group values to compare
            
        Returns:
            Dict with comparison statistics
        """
        if not records:
            return {"error": "No records provided"}
        
        df = self.to_dataframe(records)
        
        # Convert to numeric
        try:
            df[value_field] = pd.to_numeric(df[value_field], errors='coerce')
        except Exception as e:
            return {"error": f"Cannot convert {value_field} to numeric: {e}"}
        
        df = df.dropna(subset=[value_field])
        
        if df.empty:
            return {"error": f"No valid numeric values in {value_field}"}
        
        # Calculate stats for each group
        comparison = {}
        for group in groups:
            group_df = df[df[group_field].astype(str).str.lower() == str(group).lower()]
            if not group_df.empty:
                comparison[group] = {
                    "count": len(group_df),
                    "mean": float(group_df[value_field].mean()),
                    "min": float(group_df[value_field].min()),
                    "max": float(group_df[value_field].max()),
                    "sum": float(group_df[value_field].sum())
                }
        
        return {
            "operation": "compare",
            "value_field": value_field,
            "group_field": group_field,
            "groups": comparison
        }
    
    def filter_by_year(
        self,
        records: List[Dict],
        year_field: str,
        year: str
    ) -> List[Dict]:
        """Filter records by year."""
        if not records:
            return []
        
        df = self.to_dataframe(records)
        
        # Try to extract year from field
        df[year_field] = df[year_field].astype(str)
        filtered = df[df[year_field].str.contains(str(year), na=False)]
        
        return filtered.to_dict('records')
    
    def get_most_recent_year(
        self,
        records: List[Dict],
        year_field: str
    ) -> Optional[str]:
        """Get the most recent year from records."""
        if not records:
            return None
        
        df = self.to_dataframe(records)
        
        # Extract years
        years = []
        for val in df[year_field].astype(str):
            # Try to extract 4-digit year
            import re
            year_match = re.search(r'\b(19|20)\d{2}\b', val)
            if year_match:
                years.append(int(year_match.group()))
        
        if years:
            return str(max(years))
        return None


# ------------------------------------------------------------------
# Test
# ------------------------------------------------------------------
if __name__ == "__main__":
    analyzer = DataAnalyzer()
    
    # Sample data
    sample_data = [
        {"district": "Pune", "state": "Maharashtra", "crop": "wheat", "production": "1500", "year": "2023"},
        {"district": "Mumbai", "state": "Maharashtra", "crop": "wheat", "production": "1200", "year": "2023"},
        {"district": "Ahmedabad", "state": "Gujarat", "crop": "wheat", "production": "1800", "year": "2023"},
        {"district": "Surat", "state": "Gujarat", "crop": "wheat", "production": "1600", "year": "2023"},
        {"district": "Nashik", "state": "Maharashtra", "crop": "wheat", "production": "900", "year": "2013"},
    ]
    
    print("Test 1: Find Max Production")
    result = analyzer.find_max(sample_data, "production", group_by="state")
    print(result)
    
    print("\nTest 2: Find Min Production in Maharashtra")
    result = analyzer.find_min(sample_data, "production", filter_field="state", filter_value="Maharashtra")
    print(result)
    
    print("\nTest 3: Calculate Average by State")
    result = analyzer.calculate_average(sample_data, "production", group_by="state")
    print(result)
    
    print("\nTest 4: Compare States")
    result = analyzer.compare_groups(sample_data, "production", "state", ["Maharashtra", "Gujarat"])
    print(result)
    
    print("\nTest 5: Rank Top 3")
    result = analyzer.rank_top_n(sample_data, "production", n=3)
    print(result)
