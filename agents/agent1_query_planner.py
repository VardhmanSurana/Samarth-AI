"""
Agent 1: Query Planner
Decomposes queries and creates execution plans using Hybrid RAG.
"""
import json
from typing import Dict, List
from groq import Groq
import os
from dotenv import load_dotenv

from utils.rag_tool import HybridRAG
from utils.session_memory import SessionMemory
from utils.logger import get_logger
from utils.metadata_loader import get_metadata_loader

load_dotenv()


class QueryPlannerAgent:
    """Agent 1: Decomposes query and creates execution plan."""
    
    def __init__(self, model: str = "llama-3.3-70b-versatile"):
        self.logger = get_logger()
        self.model = model
        self.client = Groq(
            api_key=os.getenv("GROQ_API_KEY")
        )
        self.rag = HybridRAG()
        self.metadata_loader = get_metadata_loader()
        self.logger.info("QueryPlannerAgent initialized")
    
    def decompose_query(self, query: str) -> Dict:
        """Use LLM to extract entities and operations."""
        prompt = f"""You are a query analyzer for agricultural and climate data.

Extract information from the query and respond in JSON format:

{{
  "entities": {{
    "states": ["state1", "state2"],
    "districts": [],
    "crops": ["crop1"],
    "years": ["2023"]
  }},
  "operations": ["compare", "rank", "trend", "correlate", "aggregate"],
  "metrics": ["production", "price", "rainfall"],
  "required_filters": ["state"],
  "intent": "Brief description"
}}


User Query: "{query}"

Respond ONLY with valid JSON, no markdown."""

        try:
            messages = [
                {"role": "user", "content": "You are a precise query analyzer. Always respond with valid JSON.\n\n" + prompt}
            ]
            response = self.client.chat.completions.create(model=self.model, messages=messages)
            content = response.choices[0].message.content.strip()
            
            # Clean JSON
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            
            return json.loads(content)
        except Exception as e:
            self.logger.error(f"Query decomposition failed: {e}")
            return {
                "entities": {},
                "operations": [],
                "metrics": [],
                "required_filters": [],
                "intent": query
            }
    
    def _is_multi_domain_query(self, metrics: List[str], query: str) -> bool:
        """Check if query requires data from multiple domains."""
        query_lower = query.lower()
        domains_found = []
        
        # Climate domain
        if any(kw in metrics for kw in ['rainfall', 'temperature', 'climate']) or \
           any(kw in query_lower for kw in ['rainfall', 'rain', 'temperature', 'climate']):
            domains_found.append('climate')
        
        # Agriculture domain
        if any(kw in metrics for kw in ['production', 'yield', 'crop', 'area']) or \
           any(kw in query_lower for kw in ['production', 'produce', 'yield', 'crop']):
            domains_found.append('agriculture')
        
        # Price domain
        if any(kw in metrics for kw in ['price', 'cost', 'market']) or \
           any(kw in query_lower for kw in ['price', 'cost', 'market', 'mandi']):
            domains_found.append('price')
        
        return len(domains_found) > 1
    
    def select_apis(self, query: str, decomposed: Dict, top_k: int = 5) -> List[Dict]:
        """Use Hybrid RAG to select relevant APIs."""
        metrics = decomposed.get("metrics", [])
        
        # Check if this is a multi-domain query
        if self._is_multi_domain_query(metrics, query):
            self.logger.info("Multi-domain query detected, using domain-specific search")
            return self._select_apis_multi_domain(query, decomposed, top_k)
        
        # Single-domain query - use existing logic
        enhanced_parts = [query]
        
        # Check if query is about production (even if not explicitly in metrics)
        query_lower = query.lower()
        is_production_query = any(word in query_lower for word in ['produced', 'production', 'produce', 'yield'])
        
        # Add metrics to enhance search
        if decomposed.get("metrics"):
            metrics = decomposed['metrics']
            enhanced_parts.append(f"Metrics: {' '.join(metrics)}")
            
            # Add keyword expansions for better matching
            for metric in metrics:
                if metric.lower() == 'production':
                    enhanced_parts.append("crop production statistics district-wise season-wise")
                elif metric.lower() == 'price':
                    enhanced_parts.append("market price commodity mandi")
                elif metric.lower() == 'rainfall':
                    enhanced_parts.append("rainfall precipitation district normal")
        
        # Add operation-based keywords
        operations = decomposed.get('operations', [])
        if 'rank' in operations or 'compare' in operations:
            if is_production_query:
                enhanced_parts.append("district-wise season-wise crop production statistics")
        
        # If query mentions "produced" but production not in metrics, add it anyway
        if is_production_query and 'production' not in str(decomposed.get('metrics', [])).lower():
            enhanced_parts.append("crop production statistics district-wise")
            self.logger.info("Added production keywords based on query terms")
        
        enhanced_query = " | ".join(enhanced_parts)
        required_filters = decomposed.get("required_filters", [])
        
        # Filter out metrics from required_filters (only keep actual filter names)
        valid_filter_names = ["state", "district", "crop", "season", "variety", "market", "year", "date"]
        required_filters = [f for f in required_filters if f in valid_filter_names]
        
        # For complex queries with multiple requirements, try different strategies
        results = []
        
        if required_filters and len(required_filters) > 1:
            # Try with all filters first
            results = self.rag.search_with_filters(
                query=enhanced_query,
                required_filters=required_filters,
                top_k=top_k
            )
            
            # If no results, try with individual filters
            if not results:
                self.logger.warning(f"No results with all filters {required_filters}, trying individual filters")
                for filter_name in required_filters:
                    partial_results = self.rag.search_with_filters(
                        query=enhanced_query,
                        required_filters=[filter_name],
                        top_k=top_k
                    )
                    if partial_results:
                        results.extend(partial_results)
                        if len(results) >= top_k:
                            results = results[:top_k]
                            break
        elif required_filters:
            # Single filter
            results = self.rag.search_with_filters(
                query=enhanced_query,
                required_filters=required_filters,
                top_k=top_k
            )
        
        # Final fallback: search without filters
        if not results:
            self.logger.warning(f"No results with filters, trying semantic search only")
            results = self.rag.search(enhanced_query, top_k=top_k, include_metadata=True)
        
        return results
    
    def _select_apis_multi_domain(self, query: str, decomposed: Dict, top_k: int = 5) -> List[Dict]:
        """Select APIs from multiple domains separately and combine results."""
        metrics = decomposed.get("metrics", [])
        query_lower = query.lower()
        all_results = []
        
        # Define domain-specific search queries
        domain_searches = []
        
        # Climate domain (rainfall, temperature)
        if any(kw in metrics for kw in ['rainfall', 'temperature', 'climate']) or \
           any(kw in query_lower for kw in ['rainfall', 'rain', 'temperature']):
            states = decomposed.get('entities', {}).get('states', [])
            climate_query = f"rainfall precipitation district {' '.join(states)}"
            domain_searches.append(('climate', climate_query))
        
        # Agriculture domain (production, yield, crops)
        if any(kw in metrics for kw in ['production', 'yield', 'crop', 'area']) or \
           any(kw in query_lower for kw in ['production', 'produce', 'yield', 'crop']):
            states = decomposed.get('entities', {}).get('states', [])
            agri_query = f"crop production district-wise season-wise {' '.join(states)}"
            domain_searches.append(('agriculture', agri_query))
        
        # Price domain
        if any(kw in metrics for kw in ['price', 'cost', 'market']) or \
           any(kw in query_lower for kw in ['price', 'cost', 'market']):
            states = decomposed.get('entities', {}).get('states', [])
            price_query = f"price market commodity {' '.join(states)}"
            domain_searches.append(('price', price_query))
        
        # Search each domain
        apis_per_domain = max(2, top_k // len(domain_searches)) if domain_searches else top_k
        
        for domain, domain_query in domain_searches:
            self.logger.info(f"Searching {domain} domain with query: {domain_query[:50]}...")
            
            # Try with state filter first
            results = self.rag.search_with_filters(
                query=domain_query,
                required_filters=['state'],
                top_k=apis_per_domain
            )
            
            # If no results, try without filters
            if not results:
                results = self.rag.search(domain_query, top_k=apis_per_domain, include_metadata=True)
            
            self.logger.info(f"Found {len(results)} APIs for {domain} domain")
            all_results.extend(results)
        
        # Remove duplicates by resource_id
        seen_ids = set()
        unique_results = []
        for result in all_results:
            if result['resource_id'] not in seen_ids:
                seen_ids.add(result['resource_id'])
                unique_results.append(result)
        
        # Sort by score
        unique_results.sort(key=lambda x: x['score'], reverse=True)
        
        # Return more APIs for multi-domain queries
        return unique_results[:top_k * 2]
    
    def map_filters(self, decomposed: Dict, api_metadata: Dict, session_memory: SessionMemory, value_index: int = 0) -> Dict:
        """
        Map user entities to API filter names.
        
        Args:
            decomposed: Decomposed query with entities
            api_metadata: API metadata with filter_mapping
            session_memory: Session memory for learned mappings
            value_index: Index of value to use when multiple values exist (for multi-value support)
        
        Returns:
           any(kw in query_lower for kw in ['rainfall', 'rain', 'temperature']):
            states = decomposed.get('entities', {}).get('states', [])
            climate_query = f"rainfall precipitation district {' '.join(states)}"
            domain_searches.append(('climate', climate_query))
        
        # Agriculture domain (production, yield, crops)
        if any(kw in metrics for kw in ['production', 'yield', 'crop', 'area']) or \
           any(kw in query_lower for kw in ['production', 'produce', 'yield', 'crop']):
            states = decomposed.get('entities', {}).get('states', [])
            agri_query = f"crop production district-wise season-wise {' '.join(states)}"
            domain_searches.append(('agriculture', agri_query))
        
        # Price domain
        if any(kw in metrics for kw in ['price', 'cost', 'market']) or \
           any(kw in query_lower for kw in ['price', 'cost', 'market']):
            states = decomposed.get('entities', {}).get('states', [])
            price_query = f"price market commodity {' '.join(states)}"
            domain_searches.append(('price', price_query))
        
        # Search each domain
        apis_per_domain = max(2, top_k // len(domain_searches)) if domain_searches else top_k
        
        for domain, domain_query in domain_searches:
            self.logger.info(f"Searching {domain} domain with query: {domain_query[:50]}...")
            
            # Try with state filter first
            results = self.rag.search_with_filters(
                query=domain_query,
                required_filters=['state'],
                top_k=apis_per_domain
            )
            
            # If no results, try without filters
            if not results:
                results = self.rag.search(domain_query, top_k=apis_per_domain, include_metadata=True)
            
            self.logger.info(f"Found {len(results)} APIs for {domain} domain")
            all_results.extend(results)
        
        # Remove duplicates by resource_id
        seen_ids = set()
        unique_results = []
        for result in all_results:
            if result['resource_id'] not in seen_ids:
                seen_ids.add(result['resource_id'])
                unique_results.append(result)
        
        # Sort by score
        unique_results.sort(key=lambda x: x['score'], reverse=True)
        
        # Return more APIs for multi-domain queries
        return unique_results[:top_k * 2]
    
    def map_filters(self, decomposed: Dict, api_metadata: Dict, session_memory: SessionMemory, value_index: int = 0) -> Dict:      Dictionary of mapped filters
        """
        filter_mapping = api_metadata.get("filter_mapping", {})
        entities = decomposed.get("entities", {})
        resource_id = api_metadata["resource_id"]
        mapped_filters = {}
        
        # If no filter_mapping, try to infer from available filters
        if not filter_mapping:
            api_filters = api_metadata.get("api_filters", [])
            filter_mapping = self._infer_filter_mapping(api_filters, entities)
        
        for concept, api_field in filter_mapping.items():
            values = entities.get(f"{concept}s", []) or entities.get(concept, [])
            
            if not values:
                continue
            
            # Ensure values is a list
            if not isinstance(values, list):
                values = [values]
            
            # For multi-value concepts (e.g., multiple states), use the value at value_index
            # For single-value concepts (e.g., one crop), always use the first value
            if len(values) > 1:
                # Multi-value: use value_index if available
                if value_index < len(values):
                    user_value = values[value_index]
                else:
                    continue  # Skip if value_index exceeds available values
            else:
                # Single-value: always use the first (and only) value
                user_value = values[0]
            
            # Check session memory
            learned_value = session_memory.get_mapping(resource_id, api_field, user_value)
            if learned_value:
                mapped_filters[api_field] = learned_value
            else:
                # Check persistent mappings
                learned_mappings = api_metadata.get("learned_mappings", {})
                if api_field in learned_mappings:
                    field_mappings = learned_mappings[api_field]
                    if user_value.lower() in field_mappings:
                        mapped_filters[api_field] = field_mappings[user_value.lower()]
                        continue
                
                mapped_filters[api_field] = user_value
        
        return mapped_filters
    
    def get_max_entity_count(self, decomposed: Dict, filter_mapping: Dict) -> int:
        """
        Get the maximum number of values across all mapped entities.
        Used to determine how many API calls are needed for multi-value filters.
        """
        entities = decomposed.get("entities", {})
        max_count = 1
        
        # Check all entity types that might have multiple values
        for concept in filter_mapping.keys():
            values = entities.get(f"{concept}s", []) or entities.get(concept, [])
            if values and isinstance(values, list):
                max_count = max(max_count, len(values))
        
        # Also check states directly (common case)
        states = entities.get("states", [])
        if states and isinstance(states, list):
            max_count = max(max_count, len(states))
        
        self.logger.info(f"Max entity count for multi-value filters: {max_count}")
        return max_count
    
    def _infer_filter_mapping(self, api_filters: List[str], entities: Dict) -> Dict:
        """
        Infer filter mapping from available API filters and entities.
        Handles variations like 'state' vs 'state_ut' vs 'state_name'.
        """
        mapping = {}
        
        # State variations
        if entities.get("states"):
            state_filters = [f for f in api_filters if 'state' in f.lower()]
            if state_filters:
                # Prefer exact match, then _name, then _ut
                if 'state' in state_filters:
                    mapping['state'] = 'state'
                elif 'state_name' in state_filters:
                    mapping['state'] = 'state_name'
                elif 'state_ut' in state_filters:
                    mapping['state'] = 'state_ut'
                elif 'StateName' in state_filters:
                    mapping['state'] = 'StateName'
                else:
                    mapping['state'] = state_filters[0]
        
        # District variations
        if entities.get("districts"):
            district_filters = [f for f in api_filters if 'district' in f.lower()]
            if district_filters:
                if 'district' in district_filters:
                    mapping['district'] = 'district'
                elif 'district_name' in district_filters:
                    mapping['district'] = 'district_name'
                elif 'DistrictName' in district_filters:
                    mapping['district'] = 'DistrictName'
                else:
                    mapping['district'] = district_filters[0]
        
        # Crop variations
        if entities.get("crops"):
            crop_filters = [f for f in api_filters if 'crop' in f.lower()]
            if crop_filters:
                if 'crop' in crop_filters:
                    mapping['crop'] = 'crop'
                elif 'Crop' in crop_filters:
                    mapping['crop'] = 'Crop'
                else:
                    mapping['crop'] = crop_filters[0]
        
        # Year variations
        if entities.get("years"):
            year_filters = [f for f in api_filters if 'year' in f.lower()]
            if year_filters:
                mapping['year'] = year_filters[0]
        
        return mapping
    
    def generate_variations(self, value: str) -> List[str]:
        """Generate 3 variations: Original, UPPERCASE, Title Case."""
        variations = [value, value.upper(), value.title()]
        return list(dict.fromkeys(variations))  # Remove duplicates
    
    def __call__(self, state: Dict) -> Dict:
        """Execute Query Planner agent."""
        self.logger.info(f"Agent 1: Planning query: {state['query']}")
        
        # Decompose query
        decomposed = self.decompose_query(state["query"])
        
        # Select APIs
        selected_apis = self.select_apis(state["query"], decomposed, top_k=5)
        
        if not selected_apis:
            state["errors"].append("No relevant APIs found")
            return state
        
        # Create execution plan
        api_plans = []
        for api_result in selected_apis:
            resource_id = api_result["resource_id"]
            
            # Load metadata (tries JSON first, then parquet fallback)
            api_metadata = self.metadata_loader.get_metadata(resource_id)
            if not api_metadata:
                # Fallback to metadata from RAG result
                api_metadata = api_result.get("metadata", {})
            
            # Check if we need multiple API calls for multi-value filters
            filter_mapping = api_metadata.get("filter_mapping", {})
            if not filter_mapping:
                # Infer filter mapping if not available
                api_filters = api_metadata.get("api_filters", [])
                filter_mapping = self._infer_filter_mapping(api_filters, decomposed.get("entities", {}))
            
            max_entity_count = self.get_max_entity_count(decomposed, filter_mapping)
            self.logger.info(f"Creating {max_entity_count} API plan(s) for {api_result['title']}")
            
            # Create one API plan per entity value (e.g., one per state if comparing multiple states)
            for value_index in range(max_entity_count):
                mapped_filters = self.map_filters(decomposed, api_metadata, state["session_memory"], value_index)
                
                # Skip if no filters were mapped (happens when value_index exceeds available values)
                if not mapped_filters:
                    self.logger.debug(f"Skipping value_index {value_index} - no filters mapped")
                    continue
                
                self.logger.info(f"API plan {value_index + 1}/{max_entity_count}: {mapped_filters}")
                
                filter_variations = {}
                for filter_name, value in mapped_filters.items():
                    filter_variations[filter_name] = self.generate_variations(value)
                
                api_plans.append({
                    "resource_id": api_result["resource_id"],
                    "title": api_result["title"],
                    "score": api_result["score"],
                    "filter_mapping": filter_mapping,
                    "mapped_filters": mapped_filters,
                    "filter_variations": filter_variations,
                    "api_filters": api_result["api_filters"],
                })
        
        state["decomposed"] = decomposed
        state["selected_apis"] = selected_apis
        state["execution_plan"] = {
            "query": state["query"],
            "decomposed": decomposed,
            "apis": api_plans,
            "total_apis": len(api_plans)
        }
        state["step"] = "planning_complete"
        
        self.logger.info(f"Agent 1: Created plan with {len(api_plans)} APIs")
        return state
