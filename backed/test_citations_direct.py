"""
Direct test of Enhanced RAG citations generation (bypassing API/database)
"""
import sys
import os

# Add backed directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal
from services.enhanced_rag_service import get_enhanced_rag_service

def test_citations_direct():
    """Test citations generation directly"""
    print("="*60)
    print("Direct Citations Test - Enhanced RAG Service")
    print("="*60)

    db = SessionLocal()

    try:
        # Get enhanced RAG service
        rag_service = get_enhanced_rag_service(db)
        print("[OK] Enhanced RAG service initialized")

        # Test query
        question = "什么是RAG?"
        print(f"\nQuestion: {question}")
        print("Calling rag_service.query()...")

        # Import asyncio to run async function
        import asyncio
        result = asyncio.run(rag_service.query(
            question=question,
            course_id=1,
            use_rerank=True,
            top_k=5
        ))

        print("\n" + "="*60)
        print("RESULT")
        print("="*60)

        print(f"\nAnswer type: {type(result.answer)}")
        print(f"Answer: {str(result.answer)[:200]}...")
        print(f"\nRAG Used: {result.rag_used}")
        print(f"\nCitations Count: {len(result.citations)}")

        if result.citations:
            print("\nCitations:")
            for i, citation in enumerate(result.citations, 1):
                print(f"\n[{i}] Source: {citation.source}")
                print(f"    Page: {citation.page}")
                print(f"    Score: {citation.score:.3f}")
                print(f"    Snippet: {citation.snippet[:100]}...")
        else:
            print("\n[WARNING] No citations generated!")

        print(f"\nTrace: {result.trace}")

        print("\n" + "="*60)
        if result.citations and len(result.citations) > 0:
            print("[SUCCESS] Citations generated successfully!")
        else:
            print("[FAILED] No citations were generated")
        print("="*60)

    except Exception as e:
        print(f"\n[ERROR] {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    test_citations_direct()
