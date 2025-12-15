"""
Agent 3: Synthesis & Response
Aggregates data, performs analysis, and generates natural language responses.
"""
import json
from typing import Dict, Any, List
from groq import Groq
import os
from dotenv import load_dotenv

from utils.analysis_tools import DataAnalyzer
from utils.logger import get_logger

load_dotenv()


class SynthesisAgent:
    """Agent 3: Aggregates data and generates response with citations."""
    
    def __init__(self, model: str = "llama-3.3-70b-versatile"):
        self.logger = get_logger()
        self.llm = Groq(
            api_key=os.getenv("GROQ_API_KEY")
        )
        self.analyzer = DataAnalyzer()
        self.logger.info("SynthesisAgent initialized")
    
    def format_as_markdown_table(self, data: list, columns: list) -> str:
        """Format data as a markdown table."""
        if not data or not columns:
            return ""
        
        # Create header
        header = "| " + " | ".join(columns) + " |"
        separator = "|" + "|".join(["---" for _ in columns]) + "|"
        
        # Create rows
        rows = []
        for item in data:
            row_data = []
            for col in columns:
                value = item.get(col, "N/A")
                # Format numbers with commas
                if isinstance(value, (int, float)):
                    if isinstance(value, float):
                        value = f"{value:,.2f}"
                    else:
                        value = f"{value:,}"
                row_data.append(str(value))
            rows.append("| " + " | ".join(row_data) + " |")
        
        return "\n".join([header, separator] + rows)
    
    def _retry_with_stronger_prompt(self, state: Dict, analysis_results: Dict, data_summary: List) -> str:
        """Retry synthesis with an even stronger, more explicit prompt."""
        try:
            aggregated = state.get('aggregated_data', {})
            
            # Build explicit data summary
            data_facts = []
            
            if aggregated.get('rainfall'):
                data_facts.append("\n**RAINFALL DATA AVAILABLE:**")
                for state_name, data in aggregated['rainfall'].items():
                    data_facts.append(f"- {state_name}: {data['average_rainfall']:.2f} mm average rainfall")
            
            if aggregated.get('crop_production'):
                data_facts.append("\n**CROP PRODUCTION DATA AVAILABLE:**")
                for state_name, crops in aggregated['crop_production'].items():
                    data_facts.append(f"- {state_name} top 3 crops:")
                    for i, crop in enumerate(crops[:3], 1):
                        data_facts.append(f"  {i}. {crop['crop']}: {crop['total_production']:,.0f} tonnes")
            
            data_facts_str = "\n".join(data_facts)
            
            retry_prompt = f"""You are an agricultural data analyst. The user asked: "{state['query']}"

{data_facts_str}

**YOUR TASK:**
1. Use the EXACT numbers provided above
2. Create a table showing the rainfall comparison
3. Create a table showing the top 3 crops for each state
4. DO NOT say "data not available" - the data is RIGHT ABOVE
5. Format numbers with commas (e.g., 1,278.59 or 11,233,640)

Provide a clear, data-driven response using the numbers above:"""

            messages = [
                {"role": "system", "content": "You MUST use the exact data provided. DO NOT say data is not available when it's clearly listed in the prompt."},
                {"role": "user", "content": retry_prompt}
            ]
            
            response = self.llm.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=messages,
                temperature=0
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            self.logger.error(f"Retry failed: {e}")
            return None
    
    def _validate_response_uses_data(self, response: str, aggregated_data: Dict) -> Dict:
        """Validate that the response actually uses the aggregated data provided."""
        validation = {'valid': True, 'reason': ''}
        response_lower = response.lower()
        
        # Check if response says "not available" or similar (more comprehensive list)
        negative_phrases = [
            'not available',
            'data not available',
            'no data',
            'cannot be calculated',
            'insufficient data',
            'missing data',
            'not provided',
            'not supplied',
            'does not contain',
            'not present',
            'cannot determine',
            'unable to',
            'not included',
            'absence of',
            'lack of data',
            'no records',
            'not in the',
            'not found'
        ]
        
        has_negative = any(phrase in response_lower for phrase in negative_phrases)
        
        # Check if aggregated data has actual values
        has_crop_data = bool(aggregated_data.get('crop_production'))
        has_rainfall_data = bool(aggregated_data.get('rainfall'))
        
        # If we have data but response says "not available", that's invalid
        if has_negative and (has_crop_data or has_rainfall_data):
            validation['valid'] = False
            validation['reason'] = "Response says 'not available' but aggregated data exists"
            
            # Check which data is available
            available = []
            if has_crop_data:
                available.append(f"crop data for {len(aggregated_data['crop_production'])} states")
            if has_rainfall_data:
                available.append(f"rainfall data for {len(aggregated_data['rainfall'])} states")
            
            validation['available_data'] = ', '.join(available)
        
        # Check if response contains actual numbers from aggregated data
        if has_rainfall_data:
            for state, data in aggregated_data['rainfall'].items():
                avg_rainfall = data.get('average_rainfall', 0)
                # Check if this number appears in response (with some tolerance for formatting)
                rainfall_str = f"{avg_rainfall:.0f}"
                if rainfall_str in response or f"{avg_rainfall:.2f}" in response:
                    validation['used_rainfall_data'] = True
                    break
        
        if has_crop_data:
            for state, crops in aggregated_data['crop_production'].items():
                for crop in crops[:3]:  # Check top 3
                    prod = crop.get('total_production', 0)
                    prod_str = f"{prod:.0f}"
                    if prod_str in response or f"{prod:,}" in response:
                        validation['used_crop_data'] = True
                        break
                if validation.get('used_crop_data'):
                    break
        
        return validation
    
    def use_aggregated_data(self, state: Dict) -> Dict[str, Any]:
        """Use pre-aggregated data from Agent 2 for faster analysis."""
        if not state.get('aggregated_data'):
            return {}
        
        aggregated = state['aggregated_data']
        analysis_results = {}
        
        # Process crop production data
        if aggregated.get('crop_production'):
            crop_data = aggregated['crop_production']
            
            # Format for each state
            for state_name, crops in crop_data.items():
                if not analysis_results.get('crop_rankings'):
                    analysis_results['crop_rankings'] = {}
                
                # Get top 3 crops
                top_3 = crops[:3]
                analysis_results['crop_rankings'][state_name] = top_3
        
        # Process rainfall data
        if aggregated.get('rainfall'):
            rainfall_data = aggregated['rainfall']
            analysis_results['rainfall_by_state'] = rainfall_data
        
        return analysis_results
    
    def perform_analysis(self, state: Dict) -> Dict[str, Any]:
        """Perform data analysis based on operations needed."""
        operations = state['decomposed'].get('operations', [])
        
        # First, try to use pre-aggregated data from Agent 2
        analysis_results = self.use_aggregated_data(state)
        
        if analysis_results:
            self.logger.info("Using pre-aggregated data from Agent 2")
            return analysis_results
        
        # Fallback to original analysis if no aggregated data
        self.logger.info("No aggregated data, performing analysis on raw records")
        analysis_results = {}
        
        # Combine all records from all sources
        all_records = []
        for data in state["retrieved_data"]:
            all_records.extend(data["records"])
        
        if not all_records:
            return {}
        
        # Detect value field (production, price, rainfall, etc.)
        metrics = state['decomposed'].get('metrics', [])
        value_field = None
        
        # Try to find the value field in records
        sample_record = all_records[0]
        for metric in metrics:
            for key in sample_record.keys():
                if metric.lower() in key.lower():
                    value_field = key
                    break
            if value_field:
                break
        
        # If no metric found, try common fields (case-insensitive and with variations)
        if not value_field:
            # Common field patterns - check exact matches first, then partial matches
            common_fields = [
                'production_',  # Exact match for production_ field
                'production',
                'yield',
                'price',
                'modal_price',
                'rainfall',
                'area_',  # Exact match for area_ field
                'area',
                'annual',
                'jjas'
            ]
            
            # First pass: exact matches (case-insensitive)
            for field in common_fields:
                for key in sample_record.keys():
                    if key.lower() == field.lower():
                        value_field = key
                        break
                if value_field:
                    break
            
            # Second pass: partial matches if no exact match found
            if not value_field:
                for field in common_fields:
                    for key in sample_record.keys():
                        if field.lower() in key.lower():
                            value_field = key
                            break
                    if value_field:
                        break
        
        if not value_field:
            # Log available fields for debugging
            self.logger.warning(f"Could not identify value field. Available fields: {list(sample_record.keys())}")
            return {"error": f"Could not identify value field for analysis. Available fields: {list(sample_record.keys())[:5]}"}
        
        # Check if we have district-level data but need state-level
        # If data has district field but query asks for state comparison, aggregate
        entities = state['decomposed'].get('entities', {})
        states_requested = entities.get('states', [])
        
        has_district_field = any('district' in key.lower() for key in sample_record.keys())
        has_state_field = any('state' in key.lower() for key in sample_record.keys())
        
        if has_district_field and has_state_field and len(states_requested) > 0:
            # Aggregate district data to state level
            state_field = None
            for key in sample_record.keys():
                if 'state' in key.lower():
                    state_field = key
                    break
            
            if state_field:
                # Sum/average district values by state
                state_aggregated = self.analyzer.calculate_sum(
                    all_records, value_field, group_by=state_field
                )
                if 'results' in state_aggregated:
                    analysis_results['state_aggregated'] = state_aggregated
                    self.logger.info(f"Aggregated district data to state level for {len(state_aggregated['results'])} states")
        
        # Perform operations
        if 'rank' in operations or 'highest' in state['query'].lower() or 'lowest' in state['query'].lower():
            # Find max and min - detect grouping field dynamically
            group_field = None
            for key in sample_record.keys():
                if 'district' in key.lower():
                    group_field = key
                    break
                elif 'state' in key.lower() and not group_field:
                    group_field = key
            
            analysis_results['max'] = self.analyzer.find_max(all_records, value_field, group_by=group_field)
            analysis_results['min'] = self.analyzer.find_min(all_records, value_field, group_by=group_field)
        
        if 'compare' in operations:
            # Compare groups (states, districts, etc.)
            entities = state['decomposed'].get('entities', {})
            states = entities.get('states', [])
            
            # Find state field
            state_field = None
            for key in sample_record.keys():
                if 'state' in key.lower():
                    state_field = key
                    break
            
            if states and len(states) > 1 and state_field:
                analysis_results['comparison'] = self.analyzer.compare_groups(
                    all_records, value_field, state_field, states
                )
        
        if 'aggregate' in operations or 'average' in state['query'].lower():
            # Try to find grouping field
            group_field = None
            if 'state' in sample_record or 'State' in sample_record or 'state_name' in sample_record:
                for key in sample_record.keys():
                    if 'state' in key.lower():
                        group_field = key
                        break
            
            if group_field:
                analysis_results['average'] = self.analyzer.calculate_average(
                    all_records, value_field, group_by=group_field
                )
            else:
                analysis_results['average'] = self.analyzer.calculate_average(
                    all_records, value_field
                )
        
        if 'trend' in operations:
            # Try to find year field
            year_field = None
            for key in sample_record.keys():
                if 'year' in key.lower():
                    year_field = key
                    break
            
            if year_field:
                analysis_results['by_year'] = self.analyzer.calculate_average(
                    all_records, value_field, group_by=year_field
                )
        
        return analysis_results
    
    def __call__(self, state: Dict) -> Dict:
        """Execute Synthesis agent."""
        self.logger.info("Agent 3: Synthesizing response")
        
        if not state["retrieved_data"]:
            state["final_response"] = "I couldn't find any relevant data for your query."
            state["citations"] = []
            return state
        
        # Perform analysis using tools
        analysis_results = self.perform_analysis(state)
        self.logger.info(f"Analysis performed: {list(analysis_results.keys())}")
        
        # Prepare data summary for LLM
        data_summary = []
        sample_records_for_table = []
        
        for data in state["retrieved_data"]:
            summary = {
                "source": data["title"],
                "resource_id": data["resource_id"],
                "filters": data["filters_used"],
                "record_count": len(data["records"])
            }
            data_summary.append(summary)
            
            # Collect sample records for table formatting
            if data["records"]:
                sample_records_for_table.extend(data["records"][:10])  # Take first 10 records
        
        # Add formatted table to analysis results if we have records
        if sample_records_for_table:
            # Detect important columns
            sample = sample_records_for_table[0]
            important_cols = []
            
            # Priority columns (including underscore variations)
            priority_keys = ['state', 'state_name', 'district', 'district_name', 'crop', 
                           'year', 'crop_year', 'season', 'production_', 'production', 
                           'yield', 'area_', 'area', 'price', 'modal_price', 
                           'rainfall', 'annual', 'jjas']
            
            for key in priority_keys:
                if key in sample or key.lower() in [k.lower() for k in sample.keys()]:
                    # Find the actual key (case-insensitive)
                    actual_key = next((k for k in sample.keys() if k.lower() == key.lower()), None)
                    if actual_key and actual_key not in important_cols:
                        important_cols.append(actual_key)
            
            # If we have important columns, create a table
            if important_cols and len(important_cols) <= 6:  # Limit columns for readability
                analysis_results['sample_table'] = self.format_as_markdown_table(
                    sample_records_for_table[:10], 
                    important_cols
                )
        
        # Include aggregated data if available
        aggregated_summary = ""
        if state.get('aggregated_data'):
            agg_data = state['aggregated_data']
            aggregated_summary = f"""

**PRE-AGGREGATED DATA (Use this for faster analysis):**

Crop Production by State (Top 3 crops per state):
{json.dumps(analysis_results.get('crop_rankings', {}), indent=2)}

Rainfall by State (Average annual rainfall):
{json.dumps(analysis_results.get('rainfall_by_state', {}), indent=2)}
"""
        
        # Generate response
        prompt = f"""You are an agricultural data analyst. Analyze the data and answer the user's question.

User Question: {state['query']}

Query Intent: {state['decomposed'].get('intent', 'N/A')}

Operations Needed: {', '.join(state['decomposed'].get('operations', []))}

Retrieved Data Sources:
{json.dumps(data_summary, indent=2)}
{aggregated_summary}

Sample Records (first 15 records from all sources):
{json.dumps(sample_records_for_table[:15], indent=2)}

Analysis Results (pre-computed):
{json.dumps(analysis_results, indent=2)}

**CRITICAL INSTRUCTIONS:**
1. **USE THE PRE-AGGREGATED DATA ABOVE** - It contains the answers to the user's question!
2. **Crop Rankings**: The "Crop Production by State" section shows the top 3 crops with total production
3. **Rainfall Data**: The "Rainfall by State" section shows average_rainfall for each state
4. **DO NOT say "data not available"** if the Pre-Aggregated Data contains the information
5. **ONLY use data from the Pre-Aggregated Data, Sample Records, and Analysis Results provided above**
6. **DO NOT use any external data sources** (like FAOSTAT, World Bank, etc.)
7. **DO NOT make up or estimate data** that is not in the provided records
8. If specific data is truly missing from all sections above, then state: "The available data does not contain [specific information]"
9. **NEVER cite external sources** - only cite the Retrieved Data Sources listed above
10. Be specific with numbers and facts from the actual data provided
11. Cite sources using [Source: <title from Retrieved Data Sources>]
12. **ALWAYS use proper Markdown tables** to present data
13. For comparisons, rankings, or lists, create tables with proper headers and data rows
14. Format numbers with commas for readability (e.g., 1,234,567)
15. Keep tables concise - show top results or key comparisons

**EXAMPLE - How to use Pre-Aggregated Data:**
If Pre-Aggregated Data shows Maharashtra with average_rainfall: 1278.59 and district_count: 35,
Then you MUST report: "Maharashtra has an average annual rainfall of 1,278.59 mm (averaged across 35 districts)"
DO NOT say "data not available" when it's clearly provided above!

Example table format:
| State   | District    | Production (tonnes) |
|---------|-------------|---------------------|
| Punjab  | Sangrur     | 1,902,000           |
| Haryana | Panchkula   | 41,000              |

If data is missing or insufficient:
- State clearly what information is not available
- Do NOT supplement with external data
- Suggest what type of data would be needed

Provide a comprehensive, data-driven response using ONLY the provided data:"""

        try:
            messages = [
                {"role": "system", "content": "You are a data analyst for data.gov.in agricultural datasets. You MUST use the Pre-Aggregated Data provided in the user's message - it contains the answers! DO NOT say 'data not available' if the Pre-Aggregated Data section contains the information. ONLY use the data provided. NEVER use external sources."},
                {"role": "user", "content": prompt}
            ]
            response = self.llm.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=messages,
                temperature=0  # Deterministic responses
            )
            final_response = response.choices[0].message.content.strip()
            
            # Validate response uses aggregated data
            if state.get('aggregated_data'):
                validation_result = self._validate_response_uses_data(
                    final_response, 
                    state['aggregated_data']
                )
                if not validation_result['valid']:
                    self.logger.warning(f"Response validation failed: {validation_result['reason']}")
                    self.logger.warning(f"Available: {validation_result.get('available_data', 'unknown')}")
                    
                    # Retry with even stronger prompt
                    self.logger.info("Retrying with stronger prompt...")
                    retry_response = self._retry_with_stronger_prompt(
                        state, 
                        analysis_results, 
                        data_summary
                    )
                    if retry_response:
                        final_response = retry_response
                        self.logger.info("Retry successful")
            
            # Extract citations
            citations = []
            for data in state["retrieved_data"]:
                citations.append({
                    "resource_id": data["resource_id"],
                    "title": data["title"],
                    "filters_used": data["filters_used"],
                    "record_count": len(data["records"])
                })
            
            state["final_response"] = final_response
            state["citations"] = citations
            state["analysis_results"] = analysis_results  # Store analysis results
            state["step"] = "synthesis_complete"
            
            self.logger.info("Agent 3: Response generated")
            return state
            
        except Exception as e:
            self.logger.error(f"Synthesis failed: {e}")
            state["final_response"] = "I encountered an error while generating the response."
            state["citations"] = []
            return state
