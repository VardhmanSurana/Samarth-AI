"""
Diagnose why frontend gets "data not found" but terminal works
"""
import requests
import json

API_URL = "http://localhost:8000"

print("="*80)
print("API DIAGNOSTICS")
print("="*80)

# 1. Check if API is running
print("\n1. Checking if API is running...")
try:
    response = requests.get(f"{API_URL}/health", timeout=5)
    print(f"   [OK] API is running")
    print(f"   Status: {response.json().get('status')}")
    print(f"   Active sessions: {response.json().get('active_sessions')}")
except requests.exceptions.ConnectionError:
    print(f"   [ERROR] API is not running!")
    print(f"   Start with: python api.py")
    exit(1)
except Exception as e:
    print(f"   [ERROR] {e}")
    exit(1)

# 2. Clear old sessions
print("\n2. Clearing old sessions...")
try:
    response = requests.post(f"{API_URL}/sessions/cleanup")
    print(f"   [OK] {response.json().get('message')}")
except Exception as e:
    print(f"   [ERROR] {e}")

# 3. Test the exact query
print("\n3. Testing query...")
query = {
    "message": "Compare the average annual rainfall in Maharashtra and Gujarat for 1996-2000. In parallel, list the top 3 most produced crops by volume in each of those states during the same period, citing all data sources."
}

try:
    response = requests.post(
        f"{API_URL}/query",
        json=query,
        headers={"Content-Type": "application/json"},
        timeout=120  # 2 minutes timeout
    )
    
    if response.status_code == 200:
        data = response.json()
        
        print(f"   [OK] Query successful")
        print(f"   Session ID: {data.get('session_id')}")
        print(f"   API Sources: {len(data.get('api_sources', []))}")
        
        answer = data.get('answer', '')
        print(f"\n   Response length: {len(answer)} characters")
        
        # Check for negative phrases
        negative_phrases = [
            'not available',
            'data not available',
            'does not contain',
            'cannot be calculated'
        ]
        
        has_negative = any(phrase in answer.lower() for phrase in negative_phrases)
        
        if has_negative:
            print(f"   [WARNING] Response contains 'not available' phrases")
            print(f"\n   First 500 characters:")
            print(f"   {answer[:500]}")
        else:
            print(f"   [OK] Response does not say 'not available'")
            
            # Check for actual data
            has_numbers = any(char.isdigit() for char in answer)
            has_maharashtra = 'maharashtra' in answer.lower()
            has_gujarat = 'gujarat' in answer.lower()
            
            print(f"   [OK] Contains numbers: {has_numbers}")
            print(f"   [OK] Mentions Maharashtra: {has_maharashtra}")
            print(f"   [OK] Mentions Gujarat: {has_gujarat}")
            
            print(f"\n   First 800 characters:")
            print(f"   {answer[:800]}")
    else:
        print(f"   [ERROR] Status code: {response.status_code}")
        print(f"   Response: {response.text}")
        
except requests.exceptions.Timeout:
    print(f"   [ERROR] Request timed out after 120 seconds")
except Exception as e:
    print(f"   [ERROR] {e}")

print("\n" + "="*80)
print("DIAGNOSIS COMPLETE")
print("="*80)

print("\nIf API test shows 'not available' but terminal test works:")
print("  1. Check if API is using old code (restart API)")
print("  2. Clear browser cache and sessions")
print("  3. Check browser console for errors")
print("  4. Verify frontend is calling correct endpoint")
