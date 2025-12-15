"""
Agent 2: Data Retrieval
Executes API calls with variations and learns successful mappings.
"""
from typing import Dict, List
from utils.api_client import DataGovAPIClient
from utils.logger import get_logger


class DataRetrievalAgent:
    """Agent 2: Executes API calls with variations and learns mappings."""
    
    def __init__(self):
        self.logger = get_logger()
        self.api_client = DataGovAPIClient()
        self.logger.info("DataRetrievalAgent initialized")
    
    def try_variations(
        self,
        resource_id: str,
        filter_name: str,
        variations: List[str],
        other_filters: Dict
    ) -> tuple[bool, List[Dict], str]:
        """Try variations sequentially until success."""
        for variation in variations:
            filters = {**other_filters, filter_name: variation}
            
            self.logger.info(f"Trying: {resource_id} with {filter_name}={variation}")
            result = self.api_client.fetch(resource_id, filters=filters, limit=1000)
            
            if result["success"] and len(result["records"]) > 0:
                self.logger.info(f"Success with {filter_name}={variation} ({len(result['records'])} records)")
                return True, result["records"], variation
        
        return False, [], ""
    
    def _filter_by_year_range(self, records: List[Dict], start_year: int = None, end_year: int = None) -> List[Dict]:
        """Filter records by year range if specified."""
        if not start_year and not end_year:
            return records
        
        filtered = []
        for record in records:
            # Look for year field
            year_value = None
            for key in record.keys():
                if 'year' in key.lower():
                    try:
                        year_value = int(str(record[key]))
                        break
                    except (ValueError, TypeError):
                        continue
            
            if year_value:
                if start_year and year_value < start_year:
                    continue
                if end_year and year_value > end_year:
                    continue
            
            filtered.append(record)
        
        return filtered
    
    def _aggregate_crop_data(self, records: List[Dict], year_range: tuple = None) -> Dict:
        """Aggregate crop production data by state and crop."""
        from collections import defaultdict
        
        # Filter by year if specified
        if year_range:
            start_year, end_year = year_range
            records = self._filter_by_year_range(records, start_year, end_year)
            self.logger.info(f"Filtered to {len(records)} records for years {start_year}-{end_year}")
        
        # Group by state and crop
        state_crop_production = defaultdict(lambda: defaultdict(float))
        state_crop_area = defaultdict(lambda: defaultdict(float))
        state_crop_count = defaultdict(lambda: defaultdict(int))
        
        for record in records:
            state = record.get('state_name', record.get('state', record.get('state_ut', '')))
            crop = record.get('crop', '')
            production = record.get('production_', record.get('production', 0))
            area = record.get('area_', record.get('area', 0))
            
            if state and crop:
                try:
                    prod_val = float(production) if production else 0
                    area_val = float(area) if area else 0
                    
                    state_crop_production[state][crop] += prod_val
                    state_crop_area[state][crop] += area_val
                    state_crop_count[state][crop] += 1
                except (ValueError, TypeError):
                    continue
        
        # Calculate totals and rankings
        aggregated = {}
        for state in state_crop_production:
            crops = []
            for crop, total_prod in state_crop_production[state].items():
                crops.append({
                    'crop': crop,
                    'total_production': total_prod,
                    'total_area': state_crop_area[state][crop],
                    'record_count': state_crop_count[state][crop]
                })
            
            # Sort by production
            crops.sort(key=lambda x: x['total_production'], reverse=True)
            aggregated[state] = crops
        
        return aggregated
    
    def _aggregate_rainfall_data(self, records: List[Dict]) -> Dict:
        """Aggregate rainfall data by state."""
        from collections import defaultdict
        
        state_rainfall = defaultdict(lambda: {'districts': [], 'total': 0, 'count': 0})
        
        for record in records:
            state = record.get('state_ut', record.get('state', record.get('state_name', '')))
            district = record.get('district', record.get('district_name', ''))
            annual = record.get('annual', record.get('rainfall', 0))
            
            if state and annual:
                try:
                    annual_val = float(annual)
                    state_rainfall[state]['districts'].append({
                        'district': district,
                        'annual_rainfall': annual_val
                    })
                    state_rainfall[state]['total'] += annual_val
                    state_rainfall[state]['count'] += 1
                except (ValueError, TypeError):
                    continue
        
        # Calculate averages
        aggregated = {}
        for state, data in state_rainfall.items():
            if data['count'] > 0:
                aggregated[state] = {
                    'average_rainfall': data['total'] / data['count'],
                    'total_rainfall': data['total'],
                    'district_count': data['count'],
                    'districts': data['districts']
                }
        
        return aggregated
    
    def _extract_year_range_from_state(self, state: Dict) -> tuple:
        """Extract year range from query decomposition."""
        decomposed = state.get('decomposed', {})
        entities = decomposed.get('entities', {})
        years = entities.get('years', [])
        
        if not years:
            return None
        
        # Convert to integers
        year_ints = []
        for year in years:
            try:
                year_ints.append(int(year))
            except (ValueError, TypeError):
                continue
        
        if len(year_ints) >= 2:
            return (min(year_ints), max(year_ints))
        elif len(year_ints) == 1:
            return (year_ints[0], year_ints[0])
        
        return None
    
    def _aggregate_data(self, retrieved_data: List[Dict], state: Dict = None) -> Dict:
        """Aggregate all retrieved data for easier analysis."""
        aggregated = {
            'crop_production': {},
            'rainfall': {},
            'by_state': {},
            'by_year': {},
            'metadata': {}
        }
        
        # Extract year range if available
        year_range = None
        if state:
            year_range = self._extract_year_range_from_state(state)
            if year_range:
                aggregated['metadata']['year_range'] = year_range
                self.logger.info(f"Filtering data for year range: {year_range}")
        
        for data in retrieved_data:
            records = data.get('records', [])
            if not records:
                continue
            
            # Detect data type from fields
            first_record = records[0]
            fields = set(first_record.keys())
            
            # Check if it's crop production data
            if any(f in fields for f in ['crop', 'production_', 'production']):
                crop_agg = self._aggregate_crop_data(records, year_range)
                aggregated['crop_production'].update(crop_agg)
            
            # Check if it's rainfall data
            if any(f in fields for f in ['annual', 'rainfall', 'precipitation']) and \
               any(f in fields for f in ['district', 'state_ut', 'state']):
                rainfall_agg = self._aggregate_rainfall_data(records)
                aggregated['rainfall'].update(rainfall_agg)
        
        return aggregated
    
    def __call__(self, state: Dict) -> Dict:
        """Execute Data Retrieval agent."""
        self.logger.info("Agent 2: Retrieving data")
        
        retrieved_data = []
        successful_apis = []
        learned_mappings = []
        
        # Check if execution plan exists
        if not state.get("execution_plan") or not state["execution_plan"].get("apis"):
            self.logger.error("No execution plan or APIs found")
            state["retrieved_data"] = []
            state["successful_apis"] = []
            state["learned_mappings"] = []
            state["step"] = "retrieval_failed"
            return state
        
        for api_plan in state["execution_plan"]["apis"]:
            resource_id = api_plan["resource_id"]
            filter_variations = api_plan["filter_variations"]
            
            if not filter_variations:
                # No filters, fetch directly
                result = self.api_client.fetch(resource_id, limit=100)
                if result["success"] and len(result["records"]) > 0:
                    retrieved_data.append({
                        "resource_id": resource_id,
                        "title": api_plan["title"],
                        "records": result["records"],
                        "filters_used": {}
                    })
                    successful_apis.append(resource_id)
                continue
            
            # Build filters by trying variations
            all_filters = {}
            
            for filter_name, variations in filter_variations.items():
                # Try each variation
                for variation in variations:
                    test_filters = {**all_filters, filter_name: variation}
                    result = self.api_client.fetch(resource_id, filters=test_filters, limit=10)
                    
                    if result["success"] and len(result["records"]) > 0:
                        all_filters[filter_name] = variation
                        
                        # Learn mapping if different from original
                        original_value = variations[0]
                        if variation != original_value:
                            state["session_memory"].add_mapping(
                                resource_id, filter_name, original_value, variation
                            )
                            learned_mappings.append({
                                "resource_id": resource_id,
                                "filter_name": filter_name,
                                "user_input": original_value,
                                "working_value": variation
                            })
                            self.logger.info(f"Learned: {filter_name}: '{original_value}' -> '{variation}'")
                        break
            
            # Fetch full data with resolved filters
            if all_filters:
                result = self.api_client.fetch(resource_id, filters=all_filters, limit=100)
                if result["success"] and len(result["records"]) > 0:
                    retrieved_data.append({
                        "resource_id": resource_id,
                        "title": api_plan["title"],
                        "records": result["records"],
                        "filters_used": all_filters
                    })
                    successful_apis.append(resource_id)
        
        state["retrieved_data"] = retrieved_data
        state["successful_apis"] = successful_apis
        state["learned_mappings"] = learned_mappings
        
        # Aggregate data for easier analysis by Agent 3
        if retrieved_data:
            self.logger.info(f"Agent 2: Starting aggregation for {len(retrieved_data)} datasets")
            aggregated_data = self._aggregate_data(retrieved_data, state)
            state["aggregated_data"] = aggregated_data
            self.logger.info(f"Agent 2: Aggregated data - {len(aggregated_data.get('crop_production', {}))} states with crop data, {len(aggregated_data.get('rainfall', {}))} states with rainfall data")
            
            # Log year range if applied
            if aggregated_data.get('metadata', {}).get('year_range'):
                year_range = aggregated_data['metadata']['year_range']
                self.logger.info(f"  Data filtered for years: {year_range[0]}-{year_range[1]}")
            
            # Debug: print sample of aggregated data
            if aggregated_data.get('crop_production'):
                for state_name, crops in list(aggregated_data['crop_production'].items())[:2]:
                    self.logger.info(f"  {state_name}: {len(crops)} crops aggregated")
            if aggregated_data.get('rainfall'):
                for state_name in list(aggregated_data['rainfall'].keys())[:2]:
                    self.logger.info(f"  {state_name}: rainfall data aggregated")
        
        state["step"] = "retrieval_complete"
        
        self.logger.info(f"Agent 2: Retrieved data from {len(successful_apis)} APIs")
        return state
