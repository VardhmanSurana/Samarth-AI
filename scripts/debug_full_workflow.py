"""
Debug the full workflow for multi-domain query
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from agents.orchestrator import run_query
from utils.session_memory import SessionMemory
import json

query = "Compare the average annual rainfall in Maharashtra and Gujarat. In parallel, list the top 3 most produced crops by volume in each of those states for 1996-2000, citing all data sources."

print("="*100)
print("FULL WORKFLOW DEBUG")
print("="*100)
print(f"\nQuery: {query}\n")

memory = SessionMemory()

print("-"*100)
print("RUNNING QUERY...")
print("-"*100)

result = run_query(query, memory)

print("\n" + "="*100)
print("AGENT 1: EXECUTION PLAN")
print("="*100)

if result.get('execution_plan'):
    plan = result['execution_plan']
    print(f"\nTotal API plans: {plan.get('total_apis', 0)}")
    
    for i, api in enumerate(plan.get('apis', []), 1):
        print(f"\n{i}. {api['title']}")
        print(f"   Resource ID: {api['resource_id']}")
        print(f"   Mapped filters: {api.get('mapped_filters', {})}")
        print(f"   Filter variations: {api.get('filter_variations', {})}")

print("\n" + "="*100)
print("AGENT 2: DATA RETRIEVAL")
print("="*100)

print(f"\nSuccessful API calls: {len(result.get('successful_apis', []))}")

if result.get('retrieved_data'):
    print(f"\nData retrieved: {len(result['retrieved_data'])} datasets")
    
    for i, data in enumerate(result['retrieved_data'], 1):
        print(f"\n{i}. Resource ID: {data.get('resource_id', 'Unknown')}")
        print(f"   Filters used: {data.get('filters', {})}")
        print(f"   Records: {len(data.get('records', []))}")
        
        if data.get('records') and len(data['records']) > 0:
            first_record = data['records'][0]
            print(f"   Sample fields: {list(first_record.keys())[:10]}")
            
            # Check for year/date fields
            year_fields = [k for k in first_record.keys() if 'year' in k.lower() or 'date' in k.lower()]
            if year_fields:
                print(f"   Year/Date fields: {year_fields}")
                print(f"   Sample year value: {first_record[year_fields[0]]}")
            
            # Check for crop fields
            crop_fields = [k for k in first_record.keys() if 'crop' in k.lower()]
            if crop_fields:
                print(f"   Crop fields: {crop_fields}")
                if crop_fields:
                    print(f"   Sample crop value: {first_record[crop_fields[0]]}")
            
            # Check for production/rainfall fields
            data_fields = [k for k in first_record.keys() if 'production' in k.lower() or 'rainfall' in k.lower() or 'annual' in k.lower()]
            if data_fields:
                print(f"   Data fields: {data_fields}")
else:
    print("\n[WARNING] No retrieved_data in result!")

print("\n" + "="*100)
print("AGENT 2: AGGREGATED DATA")
print("="*100)

# This is not in the result, need to check the state
# For now, let's just note that aggregation should be happening

print("\n" + "="*100)
print("AGENT 3: ANALYSIS RESULTS")
print("="*100)

if result.get('analysis_results'):
    analysis = result['analysis_results']
    print(f"\nAnalysis results available: {len(analysis)}")
    
    for key, value in analysis.items():
        print(f"\n{key}:")
        if isinstance(value, dict):
            print(json.dumps(value, indent=2)[:500])
        else:
            print(f"  {str(value)[:200]}")

print("\n" + "="*100)
print("RESPONSE")
print("="*100)

response = result.get('response', '')
print(f"\nResponse length: {len(response)} characters")
print(f"\n{response[:1000]}")

if len(response) > 1000:
    print("\n... (truncated)")

print("\n" + "="*100)
print("DIAGNOSIS")
print("="*100)

# Check if data was actually retrieved
retrieved_data = result.get('retrieved_data', [])
has_rainfall_data = False
has_crop_data = False

for data in retrieved_data:
    if data.get('records'):
        first_record = data['records'][0]
        fields = list(first_record.keys())
        
        # Check for rainfall indicators
        if any('rainfall' in f.lower() or 'annual' in f.lower() or 'precipitation' in f.lower() for f in fields):
            has_rainfall_data = True
        
        # Check for crop/production indicators
        if any('crop' in f.lower() or 'production' in f.lower() for f in fields):
            has_crop_data = True

print(f"\nRainfall data retrieved: {has_rainfall_data}")
print(f"Crop production data retrieved: {has_crop_data}")

# Check if data has the required years (1996-2000)
target_years = ['1996', '1997', '1998', '1999', '2000']
years_found = set()

if retrieved_data:
    for data in retrieved_data:
        if data.get('records'):
            for record in data['records'][:10]:  # Check first 10 records
                for key, value in record.items():
                    if 'year' in key.lower():
                        year_str = str(value)
                        if any(ty in year_str for ty in target_years):
                            years_found.add(year_str)

if years_found:
    print(f"\nYears found in data: {sorted(years_found)}")
    missing_years = set(target_years) - years_found
    if missing_years:
        print(f"Missing years: {sorted(missing_years)}")
else:
    print(f"\n[WARNING] No year data found for 1996-2000 period")

print("\n" + "="*100)
print("RECOMMENDATIONS")
print("="*100)

if not has_rainfall_data:
    print("\n[ISSUE] No rainfall data retrieved")
    print("  - Check if rainfall API was called")
    print("  - Check if filters matched any records")

if not has_crop_data:
    print("\n[ISSUE] No crop production data retrieved")
    print("  - Check if crop API was called")
    print("  - Check if filters matched any records")

if has_rainfall_data and has_crop_data:
    print("\n[OK] Both data types retrieved")
    print("  - Issue may be in Agent 3 (synthesis/aggregation)")
    print("  - Check if Agent 3 is properly analyzing the data")
    print("  - Check if temporal filtering (1996-2000) is working")
