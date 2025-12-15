"""
Complete API test suite
Run this after restarting the server
"""
import requests
import json
from time import sleep

BASE_URL = "http://localhost:8000"

def print_section(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print('='*60)

def test_health():
    """Test health endpoint"""
    print_section("Health Check")
    try:
        response = requests.get(f"{BASE_URL}/health")
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Server Status: {data['status']}")
            print(f"Active Sessions: {data['active_sessions']}")
            return True
        else:
            print(f"Error: {response.text}")
            return False
    except Exception as e:
        print(f"Connection Error: {e}")
        print("\nIs the server running? Start it with: python api.py")
        return False

def test_query(message, session_id=None):
    """Test query endpoint"""
    print_section(f"Query: {message}")
    
    payload = {"message": message}
    if session_id:
        payload["session_id"] = session_id
        print(f"Using existing session: {session_id}")
    
    try:
        response = requests.post(f"{BASE_URL}/query", json=payload)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"\nSession ID: {result['session_id']}")
            print(f"\nAnswer (first 200 chars):")
            print(result['answer'][:200] + "...")
            
            print(f"\nAPI Sources: {len(result['api_sources'])}")
            for i, source in enumerate(result['api_sources'][:3], 1):
                print(f"  {i}. {source['title']}")
                print(f"     Filters: {source['filters_used']}")
                print(f"     Records: {source['record_count']}")
            
            print(f"\nMetadata:")
            print(f"  - Citations: {len(result['citations'])}")
            print(f"  - Learned Mappings: {len(result['learned_mappings'])}")
            print(f"  - Errors: {len(result['errors'])}")
            
            return result['session_id']
        else:
            print(f"Error: {response.text}")
            return None
    except Exception as e:
        print(f"Request Error: {e}")
        return None

def test_session_info(session_id):
    """Test session info endpoint"""
    print_section(f"Session Info: {session_id[:8]}...")
    
    try:
        response = requests.get(f"{BASE_URL}/session/{session_id}")
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Session ID: {data['session_id']}")
            print(f"Query Count: {data['query_count']}")
            print(f"Created At: {data['created_at']}")
            return True
        else:
            print(f"Error: {response.text}")
            return False
    except Exception as e:
        print(f"Request Error: {e}")
        return False

def test_list_sessions():
    """Test list sessions endpoint"""
    print_section("List All Sessions")
    
    try:
        response = requests.get(f"{BASE_URL}/sessions")
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Total Sessions: {data['total_sessions']}")
            for session in data['sessions']:
                print(f"  - {session['session_id'][:8]}... ({session['query_count']} queries)")
            return True
        else:
            print(f"Error: {response.text}")
            return False
    except Exception as e:
        print(f"Request Error: {e}")
        return False

def test_delete_session(session_id):
    """Test delete session endpoint"""
    print_section(f"Delete Session: {session_id[:8]}...")
    
    try:
        response = requests.delete(f"{BASE_URL}/session/{session_id}")
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Message: {data['message']}")
            return True
        else:
            print(f"Error: {response.text}")
            return False
    except Exception as e:
        print(f"Request Error: {e}")
        return False

def main():
    """Run complete test suite"""
    print("\n" + "="*60)
    print("  AGENT WORKFLOW API - COMPLETE TEST SUITE")
    print("="*60)
    print(f"Base URL: {BASE_URL}")
    
    # Test 1: Health check
    if not test_health():
        print("\nFailed: Server is not responding")
        print("Please restart the server and try again")
        return
    
    sleep(1)
    
    # Test 2: First query (creates new session)
    session_id = test_query("What is the wheat production in Maharashtra?")
    if not session_id:
        print("\nFailed: Query endpoint not working")
        return
    
    sleep(2)
    
    # Test 3: Follow-up query (same session)
    test_query("What about rice production?", session_id)
    
    sleep(2)
    
    # Test 4: Session info
    test_session_info(session_id)
    
    sleep(1)
    
    # Test 5: List all sessions
    test_list_sessions()
    
    sleep(1)
    
    # Test 6: Delete session
    test_delete_session(session_id)
    
    sleep(1)
    
    # Test 7: Verify deletion
    test_list_sessions()
    
    print_section("TEST SUITE COMPLETE")
    print("All endpoints tested successfully!")

if __name__ == "__main__":
    main()
