"""
快速验证脚本 - 测试Agentic RAG系统核心功能
Quick Verification Script for Agentic RAG System
"""
import sys
import asyncio

print("="*60)
print("Agentic RAG System - Quick Verification")
print("="*60)

# Test 1: Config
print("\n[1/5] Testing Config...")
try:
    from config import settings
    print(f"  [OK] Config loaded")
    print(f"  - Enhanced RAG: {settings.ENABLE_ENHANCED_RAG}")
    print(f"  - Agent Workflow: {settings.ENABLE_AGENT_WORKFLOW}")
    print(f"  - Model: {settings.MODEL_NAME}")
except Exception as e:
    print(f"  [ERROR] Config failed: {e}")
    sys.exit(1)

# Test 2: Database Models
print("\n[2/5] Testing Database Models...")
try:
    from models import User, ChatHistory, LearningProgress, DocumentChunk
    print(f"  [OK] All models imported successfully")
except Exception as e:
    print(f"  [ERROR] Models failed: {e}")
    sys.exit(1)

# Test 3: Services
print("\n[3/5] Testing Services...")
try:
    from services.ai_service import ai_service
    print(f"  [OK] AI Service OK")

    # Note: enhanced_rag_service需要db session，这里只测试导入
    from services import enhanced_rag_service
    print(f"  [OK] Enhanced RAG Service module OK")

    from services import agent_tools
    print(f"  [OK] Agent Tools module OK")

    from services import agent_workflow
    print(f"  [OK] Agent Workflow module OK")
except Exception as e:
    print(f"  [ERROR] Services failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 4: Routers
print("\n[4/5] Testing Routers...")
try:
    from routers import auth, chat, study
    print(f"  [OK] Auth router OK")
    print(f"  [OK] Chat router OK")
    print(f"  [OK] Study router OK")
except Exception as e:
    print(f"  [ERROR] Routers failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 5: Main App
print("\n[5/5] Testing Main App...")
try:
    from main import app
    print(f"  [OK] FastAPI app created")
    print(f"  [OK] App title: {app.title}")
    print(f"  [OK] App version: {app.version}")
except Exception as e:
    print(f"  [ERROR] Main app failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "="*60)
print("[SUCCESS] ALL TESTS PASSED!")
print("="*60)
print("\nSystem is ready to start!")
print("\nNext steps:")
print("1. Run database migration: python run_migration.py")
print("2. Start backend: python main.py")
print("3. Test API: curl http://localhost:8000/")
print("\n" + "="*60)
