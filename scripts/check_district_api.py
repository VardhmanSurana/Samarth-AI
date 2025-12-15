"""
Check if District Rainfall API is properly indexed in ChromaDB
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from utils.rag_tool import HybridRAG

# Initialize RAG
print("Initializing HybridRAG...")
rag = HybridRAG()

# Search for district rainfall API
query = "district rainfall data Maharashtra Gujarat"
print(f"\nSearching for: '{query}'")
print("="*80)

results = rag.search(query, top_k=10)

print(f"\nFound {len(results)} results:\n")

for i, result in enumerate(results, 1):
    print(f"{i}. {result['title']}")
    print(f"   Resource ID: {result['resource_id']}")
    print(f"   Score: {result['score']:.4f}")
    
    if result.get('description'):
        print(f"   Description: {result['description'][:100]}...")
    
    # Check if it has district/state fields
    if result.get('fields'):
        has_district = any('district' in f.lower() for f in result['fields'])
        has_state = any('state' in f.lower() for f in result['fields'])
        print(f"   Has district field: {has_district}")
        print(f"   Has state field: {has_state}")
        
        # Show relevant fields
        district_fields = [f for f in result['fields'] if 'district' in f.lower() or 'state' in f.lower()]
        if district_fields:
            print(f"   Relevant fields: {district_fields}")
    
    print()

# Now search specifically for the District Rainfall API by ID
print("\n" + "="*80)
print("Checking if District Rainfall API exists in ChromaDB...")
print("="*80)

# Search by title
district_api_query = "District-wise Rainfall Normal"
results = rag.search(district_api_query, top_k=5)

print(f"\nSearching for: '{district_api_query}'")
print(f"Found {len(results)} results:\n")

for i, result in enumerate(results, 1):
    print(f"{i}. {result['title']}")
    print(f"   Resource ID: {result['resource_id']}")
    print(f"   Score: {result['score']:.4f}")
    print()

# Check the expected District Rainfall API ID
expected_id = "d0419b03-b41b-4226-b48b-0bc92bf139f8"
print(f"\nLooking for expected District Rainfall API: {expected_id}")

# Search through all datasets
found = False
for dataset in rag.datasets:
    if dataset['resource_id'] == expected_id:
        found = True
        print(f"\n[FOUND] District Rainfall API in ChromaDB:")
        print(f"  Title: {dataset['title']}")
        print(f"  Description: {dataset['description']}")
        print(f"  Fields: {dataset.get('fields', [])}")
        break

if not found:
    print(f"\n[NOT FOUND] District Rainfall API with ID {expected_id} is NOT in ChromaDB!")
    print("\nThis means the API was not indexed. Check:")
    print("  1. Is the API in the original JSON file?")
    print("  2. Was ChromaDB rebuilt after adding the API?")
    print("  3. Run: python utils/build_chroma.py")
