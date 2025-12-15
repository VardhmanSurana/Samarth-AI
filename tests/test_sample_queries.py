"""
Test Suite for 4 Sample Question Types from Samarth.md
Tests the complete workflow with realistic queries.
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.orchestrator import run_query
from utils.session_memory import SessionMemory
import time


def print_result(query_type: str, query: str, result: dict, show_sample_data: bool = True):
    """Pretty print test results."""
    print("\n" + "="*100)
    print(f"TEST: {query_type}")
    print("="*100)
    print(f"\nQuery:\n{query}")
    print("\n" + "-"*100)
    print(f"\nResponse:\n{result['response']}")
    print("\n" + "-"*100)
    print(f"\nMetadata:")
    print(f"  - Citations: {len(result['citations'])} sources")
    for i, citation in enumerate(result['citations'], 1):
        print(f"    {i}. {citation['title'][:70]}... ({citation['record_count']} records)")
        print(f"       Filters used: {citation['filters_used']}")
    
    print(f"\n  - Successful APIs: {len(result['successful_apis'])}")
    
    print(f"\n  - Learned Mappings: {len(result['learned_mappings'])}")
    for mapping in result['learned_mappings']:
        print(f"    - {mapping['filter_name']}: '{mapping['user_input']}' → '{mapping['working_value']}'")
    
    print(f"\n  - Errors: {result['errors']}")
    
    # Print sample data from each source
    if show_sample_data and result.get('sample_records'):
        print(f"\n  - Sample Data (First Record from Each Source):")
        for i, sample in enumerate(result['sample_records'], 1):
            print(f"\n    Source {i}: {sample['title'][:60]}...")
            print(f"    Filters: {sample['filters_used']}")
            print(f"    Total records: {sample['total_records']}")
            if sample['first_record']:
                print(f"    First record:")
                # Print first 5 fields of the record
                for j, (key, value) in enumerate(list(sample['first_record'].items())[:5]):
                    print(f"      - {key}: {value}")
                if len(sample['first_record']) > 5:
                    print(f"      ... ({len(sample['first_record']) - 5} more fields)")
    
    print("="*100)


def test_comparison_query():
    """
    Test 1: Comparison Query
    Compare the average annual rainfall in Maharashtra and Gujarat for the last 5 years.
    List the top 3 most produced crops (by volume) in each state during the same period.
    """
    memory = SessionMemory()
    
    query = """Compare the average annual rainfall in Maharashtra and Gujarat for the last 5 available years. 
In parallel, list the top 3 most produced crops by volume in each of those states during the same period, 
citing all data sources."""
    
    print("\n[TEST 1] Running Comparison Query...")
    start_time = time.time()
    
    result = run_query(query, memory)
    
    execution_time = time.time() - start_time
    print(f"[TIME] Execution time: {execution_time:.2f} seconds")
    
    print_result("COMPARISON QUERY", query, result)
    
    # Assertions
    assert result['response'], "Response should not be empty"
    assert len(result['citations']) > 0, "Should have at least one citation"
    
    return result


def test_district_level_query():
    """
    Test 2: District-Level Query
    Identify the district in Punjab with the highest wheat production in the most recent year
    and compare with the district with lowest wheat production in Haryana.
    """
    memory = SessionMemory()
    
    query = """Identify the district in Punjab with the highest production of wheat in the most recent year available 
and compare that with the district with the lowest production of wheat in Haryana."""
    
    print("\n[TEST 2] Running District-Level Query...")
    start_time = time.time()
    
    result = run_query(query, memory)
    
    execution_time = time.time() - start_time
    print(f"[TIME] Execution time: {execution_time:.2f} seconds")
    
    print_result("DISTRICT-LEVEL QUERY", query, result)
    
    # Assertions
    assert result['response'], "Response should not be empty"
    assert 'district' in result['response'].lower() or 'Punjab' in result['response'], "Should mention districts or states"
    
    return result


def test_trend_correlation_query():
    """
    Test 3: Trend & Correlation Query
    Analyze rice production trend in Eastern India over the last decade.
    Correlate with rainfall patterns and provide summary of impact.
    """
    memory = SessionMemory()
    
    query = """Analyze the production trend of rice in West Bengal over the last decade. 
Correlate this trend with the corresponding rainfall data for the same period and provide a summary 
of the apparent impact."""
    
    print("\n[TEST 3] Running Trend & Correlation Query...")
    start_time = time.time()
    
    result = run_query(query, memory)
    
    execution_time = time.time() - start_time
    print(f"[TIME] Execution time: {execution_time:.2f} seconds")
    
    print_result("TREND & CORRELATION QUERY", query, result)
    
    # Assertions
    assert result['response'], "Response should not be empty"
    assert len(result['citations']) > 0, "Should have citations"
    
    return result


def test_policy_recommendation_query():
    """
    Test 4: Policy Recommendation Query
    A policy advisor is proposing millets over rice in drought-prone regions.
    Based on last 10 years data, what are 3 most compelling data-backed arguments?
    """
    memory = SessionMemory()
    
    query = """A policy advisor is proposing a scheme to promote millets (drought-resistant) over rice (water-intensive) 
in Maharashtra. Based on historical data from the last 10 years, what are the three most compelling 
data-backed arguments to support this policy?"""
    
    print("\n[TEST 4] Running Policy Recommendation Query...")
    start_time = time.time()
    
    result = run_query(query, memory)
    
    execution_time = time.time() - start_time
    print(f"[TIME] Execution time: {execution_time:.2f} seconds")
    
    print_result("POLICY RECOMMENDATION QUERY", query, result)
    
    # Assertions
    assert result['response'], "Response should not be empty"
    assert len(result['citations']) > 0, "Should have citations"
    
    return result


def test_complex_max_min_query():
    """
    Test 5: Complex Max/Min Query (Tests Analysis Tools)
    Find district with highest wheat production in Gujarat and compare with lowest in Maharashtra.
    """
    memory = SessionMemory()
    
    query = """Identify the district in Gujarat with the highest production of wheat in the most recent year available 
and compare that with the district with the lowest production of wheat in Maharashtra in 2013."""
    
    print("\n[TEST 5] Running Complex Max/Min Query (Analysis Tools)...")
    start_time = time.time()
    
    result = run_query(query, memory)
    
    execution_time = time.time() - start_time
    print(f"[TIME] Execution time: {execution_time:.2f} seconds")
    
    print_result("COMPLEX MAX/MIN QUERY", query, result)
    
    # Assertions
    assert result['response'], "Response should not be empty"
    assert 'district' in result['response'].lower(), "Should mention districts"
    
    return result


def run_all_tests():
    """Run all test cases."""
    print("\n" + "="*100)
    print("RUNNING ALL SAMPLE QUERY TESTS")
    print("="*100)
    
    results = {}
    total_start = time.time()
    
    try:
        print("\n" + "-"*100)
        results['test1'] = test_comparison_query()
        print("\n[PASS] Test 1 PASSED")
    except Exception as e:
        print(f"\n[FAIL] Test 1 FAILED: {e}")
        results['test1'] = None
    
    try:
        print("\n" + "-"*100)
        results['test2'] = test_district_level_query()
        print("\n[PASS] Test 2 PASSED")
    except Exception as e:
        print(f"\n[FAIL] Test 2 FAILED: {e}")
        results['test2'] = None
    
    try:
        print("\n" + "-"*100)
        results['test3'] = test_trend_correlation_query()
        print("\n[PASS] Test 3 PASSED")
    except Exception as e:
        print(f"\n[FAIL] Test 3 FAILED: {e}")
        results['test3'] = None
    
    try:
        print("\n" + "-"*100)
        results['test4'] = test_policy_recommendation_query()
        print("\n[PASS] Test 4 PASSED")
    except Exception as e:
        print(f"\n[FAIL] Test 4 FAILED: {e}")
        results['test4'] = None
    
    try:
        print("\n" + "-"*100)
        results['test5'] = test_complex_max_min_query()
        print("\n[PASS] Test 5 PASSED")
    except Exception as e:
        print(f"\n[FAIL] Test 5 FAILED: {e}")
        results['test5'] = None
    
    total_time = time.time() - total_start
    
    # Summary
    print("\n" + "="*100)
    print("TEST SUMMARY")
    print("="*100)
    
    passed = sum(1 for r in results.values() if r is not None)
    total = len(results)
    
    print(f"\nTests Passed: {passed}/{total}")
    print(f"Total Execution Time: {total_time:.2f} seconds")
    print(f"Average Time per Test: {total_time/total:.2f} seconds")
    
    print("\n" + "="*100)
    
    return results


if __name__ == "__main__":
    results = run_all_tests()
