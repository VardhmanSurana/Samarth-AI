"""
Test suite for the 3-agent LangGraph workflow
Tests the modular agent system.
"""
from agents.orchestrator import run_query
from utils.session_memory import SessionMemory


def test_simple_query():
    """Test a simple query."""
    memory = SessionMemory()
    query = "Show me rice prices in Kerala"
    
    print(f"\n{'='*80}")
    print(f"Test 1: Simple Query")
    print(f"Query: {query}")
    print('='*80)
    
    result = run_query(query, memory)
    
    print(f"\nResponse:\n{result['response'][:500]}...")
    print(f"\nCitations: {len(result['citations'])} sources")
    print(f"Successful APIs: {len(result['successful_apis'])}")
    print(f"Learned Mappings: {len(result['learned_mappings'])}")
    
    assert result['response'], "Response should not be empty"
    assert len(result['citations']) > 0, "Should have at least one citation"


def test_comparison_query():
    """Test a comparison query."""
    memory = SessionMemory()
    query = "Compare rainfall in Maharashtra and Karnataka"
    
    print(f"\n{'='*80}")
    print(f"Test 2: Comparison Query")
    print(f"Query: {query}")
    print('='*80)
    
    result = run_query(query, memory)
    
    print(f"\nResponse:\n{result['response'][:500]}...")
    print(f"\nCitations: {len(result['citations'])} sources")
    print(f"Successful APIs: {len(result['successful_apis'])}")
    
    assert result['response'], "Response should not be empty"


def test_session_memory():
    """Test that session memory persists across queries."""
    memory = SessionMemory()
    
    # First query
    query1 = "What is wheat production in goa?"
    result1 = run_query(query1, memory)
    
    # Second query (should use learned mappings)
    query2 = "Show me wheat production in Punjab"
    result2 = run_query(query2, memory)
    
    print(f"\n{'='*80}")
    print(f"Test 3: Session Memory")
    print('='*80)
    print(f"Query 1: {query1}")
    print(f"  Learned: {len(result1['learned_mappings'])} mappings")
    print(f"\nQuery 2: {query2}")
    print(f"  Learned: {len(result2['learned_mappings'])} mappings")
    print(f"\nTotal queries in memory: {len(memory.get_recent_queries())}")
    
    assert len(memory.get_recent_queries()) == 2, "Should have 2 queries in memory"


def test_rainfall_and_crops_query():
    """Test a query involving rainfall and crop production comparison."""
    memory = SessionMemory()
    query = "Compare the average annual rainfall in Maharashtra and Gujarat for 1996-2000. In parallel, list the top 3 most produced crops by volume in each of those states during the same period, citing all data sources."

    print(f"\n{'='*80}")
    print(f"Test 4: Rainfall and Crops Query")
    print(f"Query: {query}")
    print('='*80)

    result = run_query(query, memory)

    print(f"\nResponse:\n{result['response'][:500]}...")
    print(f"\nCitations: {len(result['citations'])} sources")
    print(f"Successful APIs: {len(result['successful_apis'])}")
    print(f"Learned Mappings: {len(result['learned_mappings'])}")

    assert result['response'], "Response should not be empty"
    assert len(result['citations']) > 0, "Should have at least one citation"


def test_wheat_production_comparison_query():
    """Test a query comparing wheat production in different districts."""
    memory = SessionMemory()
    query = "Identify the district in Punjab with the highest wheat production in the most recent year available and compare that with the district with the lowest wheat production in Haryana."

    print(f"\n{'='*80}")
    print(f"Test 5: Wheat Production Comparison Query")
    print(f"Query: {query}")
    print('='*80)

    result = run_query(query, memory)

    print(f"\nResponse:\n{result['response'][:500]}...")
    print(f"\nCitations: {len(result['citations'])} sources")
    print(f"Successful APIs: {len(result['successful_apis'])}")
    print(f"Learned Mappings: {len(result['learned_mappings'])}")

    assert result['response'], "Response should not be empty"
    assert len(result['citations']) > 0, "Should have at least one citation"


def test_rice_production_trend_query():
    """Test a query analyzing rice production trend and correlation with rainfall."""
    memory = SessionMemory()
    query = "Analyze rice production trend in West Bengal from 1990-2000. Correlate this trend with the corresponding rainfall data for the same period and provide a summary of the apparent impact."

    print(f"\n{'='*80}")
    print(f"Test 6: Rice Production Trend Query")
    print(f"Query: {query}")
    print('='*80)

    result = run_query(query, memory)

    print(f"\nResponse:\n{result['response'][:500]}...")
    print(f"\nCitations: {len(result['citations'])} sources")
    print(f"Successful APIs: {len(result['successful_apis'])}")
    print(f"Learned Mappings: {len(result['learned_mappings'])}")

    assert result['response'], "Response should not be empty"
    assert len(result['citations']) > 0, "Should have at least one citation"


def test_millet_policy_query():
    """Test a query for data-backed arguments for a policy proposal."""
    memory = SessionMemory()
    query = "A policy advisor is proposing a scheme to promote millets (drought-resistant) over rice (water-intensive) in Maharashtra. Based on historical data from the last 10 years, what are the three most compelling data-backed arguments to support this policy?"

    print(f"\n{'='*80}")
    print(f"Test 7: Millet Policy Query")
    print(f"Query: {query}")
    print('='*80)

    result = run_query(query, memory)

    print(f"\nResponse:\n{result['response'][:500]}...")
    print(f"\nCitations: {len(result['citations'])} sources")
    print(f"Successful APIs: {len(result['successful_apis'])}")
    print(f"Learned Mappings: {len(result['learned_mappings'])}")

    assert result['response'], "Response should not be empty"
    assert len(result['citations']) > 0, "Should have at least one citation"


if __name__ == "__main__":
    print("\n" + "="*80)
    print("Running Workflow Tests")
    print("="*80)
    
    try:
        test_simple_query()
        print("\n✓ Test 1 passed")
    except Exception as e:
        print(f"\n✗ Test 1 failed: {e}")
    
    try:
        test_comparison_query()
        print("\n✓ Test 2 passed")
    except Exception as e:
        print(f"\n✗ Test 2 failed: {e}")
    
    try:
        test_session_memory()
        print("\n✓ Test 3 passed")
    except Exception as e:
        print(f"\n✗ Test 3 failed: {e}")
    
    try:
        test_rainfall_and_crops_query()
        print("\n✓ Test 4 passed")
    except Exception as e:
        print(f"\n✗ Test 4 failed: {e}")
    
    try:
        test_wheat_production_comparison_query()
        print("\n✓ Test 5 passed")
    except Exception as e:
        print(f"\n✗ Test 5 failed: {e}")
    
    try:
        test_rice_production_trend_query()
        print("\n✓ Test 6 passed")
    except Exception as e:
        print(f"\n✗ Test 6 failed: {e}")
    
    try:
        test_millet_policy_query()
        print("\n✓ Test 7 passed")
    except Exception as e:
        print(f"\n✗ Test 7 failed: {e}")
    
    print("\n" + "="*80)
    print("Tests Complete")
    print("="*80)
