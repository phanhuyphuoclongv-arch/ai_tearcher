"""检查后端导入是否正常"""
import sys
print("Python版本:", sys.version)

try:
    print("检查 services.ai_service...")
    from services.ai_service import AIService, normalize_llm_output
    print("  OK")
except Exception as e:
    print(f"  错误: {e}")

try:
    print("检查 services.knowledge_graph_service...")
    from services.knowledge_graph_service import KnowledgeGraphService
    print("  OK")
except Exception as e:
    print(f"  错误: {e}")

try:
    print("检查 routers.knowledge_graph...")
    from routers import knowledge_graph
    print("  OK")
except Exception as e:
    print(f"  错误: {e}")

try:
    print("检查 main...")
    import main
    print("  OK")
except Exception as e:
    print(f"  错误: {e}")

print("\n所有检查完成!")
