"""
Test script for Chat API with Enhanced RAG
Tests Phase 1: Citations functionality
"""
import requests
import json

BASE_URL = "http://localhost:8000/api/v1"

def login():
    """Login and get access token"""
    response = requests.post(
        f"{BASE_URL}/auth/login",
        json={
            "email": "student@aiteacher.com",
            "password": "student123"
        }
    )
    if response.status_code == 200:
        data = response.json()
        print(f"[OK] Login successful")
        return data["access_token"]
    else:
        print(f"[ERROR] Login failed: {response.status_code}")
        print(response.text)
        return None

def test_chat_with_enhanced_rag(token):
    """Test chat API with enhanced RAG enabled"""
    print("\n" + "="*60)
    print("Testing Chat API with Enhanced RAG")
    print("="*60)

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    test_question = "什么是RAG?"

    payload = {
        "question": test_question,
        "use_enhanced_rag": True,
        "course_id": None
    }

    print(f"\nQuestion: {test_question}")
    print(f"Enhanced RAG: Enabled")
    print("\nSending request...")

    response = requests.post(
        f"{BASE_URL}/chat/",
        headers=headers,
        json=payload
    )

    if response.status_code == 200:
        data = response.json()
        print(f"\n[OK] Response received")
        print(f"\nAnswer: {data.get('answer', 'N/A')[:200]}...")
        print(f"\nRAG Used: {data.get('rag_used', False)}")
        print(f"Citations Count: {len(data.get('citations', []))}")

        if data.get('citations'):
            print("\nCitations:")
            for i, citation in enumerate(data['citations'][:3], 1):
                print(f"\n  [{i}] Source: {citation.get('source', 'N/A')}")
                print(f"      Page: {citation.get('page', 'N/A')}")
                print(f"      Score: {citation.get('score', 0):.3f}")
                print(f"      Snippet: {citation.get('snippet', 'N/A')[:100]}...")
        else:
            print("\n[WARNING] No citations returned!")
            print("This may be because:")
            print("  1. No documents in knowledge base")
            print("  2. No relevant documents found")
            print("  3. Enhanced RAG not properly configured")

        if data.get('trace'):
            print(f"\nTrace Info:")
            print(f"  Steps: {len(data['trace'].get('steps', []))}")
            print(f"  Total Time: {data['trace'].get('total_time_ms', 0)}ms")

        return data
    else:
        print(f"\n[ERROR] Request failed: {response.status_code}")
        print(response.text)
        return None

def test_chat_without_enhanced_rag(token):
    """Test chat API with enhanced RAG disabled (baseline)"""
    print("\n" + "="*60)
    print("Testing Chat API WITHOUT Enhanced RAG (Baseline)")
    print("="*60)

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    test_question = "什么是RAG?"

    payload = {
        "question": test_question,
        "use_enhanced_rag": False,
        "course_id": None
    }

    print(f"\nQuestion: {test_question}")
    print(f"Enhanced RAG: Disabled")
    print("\nSending request...")

    response = requests.post(
        f"{BASE_URL}/chat/",
        headers=headers,
        json=payload
    )

    if response.status_code == 200:
        data = response.json()
        print(f"\n[OK] Response received")
        print(f"\nAnswer: {data.get('answer', 'N/A')[:200]}...")
        print(f"\nRAG Used: {data.get('rag_used', False)}")
        print(f"Citations: {data.get('citations', 'N/A')}")
        return data
    else:
        print(f"\n[ERROR] Request failed: {response.status_code}")
        print(response.text)
        return None

if __name__ == "__main__":
    print("="*60)
    print("Chat API Test - Phase 1: Enhanced RAG with Citations")
    print("="*60)

    # Step 1: Login
    token = login()
    if not token:
        print("\n[FAILED] Cannot proceed without authentication")
        exit(1)

    # Step 2: Test with Enhanced RAG
    result_enhanced = test_chat_with_enhanced_rag(token)

    # Step 3: Test without Enhanced RAG (baseline)
    result_baseline = test_chat_without_enhanced_rag(token)

    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)

    if result_enhanced:
        print(f"\nEnhanced RAG Test: PASSED")
        print(f"  - Citations returned: {len(result_enhanced.get('citations', []))}")
        print(f"  - RAG used: {result_enhanced.get('rag_used', False)}")
    else:
        print(f"\nEnhanced RAG Test: FAILED")

    if result_baseline:
        print(f"\nBaseline Test: PASSED")
        print(f"  - RAG used: {result_baseline.get('rag_used', False)}")
    else:
        print(f"\nBaseline Test: FAILED")

    print("\n" + "="*60)
