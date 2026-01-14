"""
知识图谱调试脚本 - 按照排查思路逐步检查
"""
import asyncio
import sys
import json

print("=" * 60)
print("知识图谱调试脚本")
print("=" * 60)

# Step 1: 检查导入
print("\n[Step 1] 检查模块导入...")
try:
    from services.ai_service import AIService, normalize_llm_output
    print("  ✓ ai_service 导入成功")
except Exception as e:
    print(f"  ✗ ai_service 导入失败: {e}")
    sys.exit(1)

try:
    from services.knowledge_graph_service import KnowledgeGraphService, KnowledgeGraph
    print("  ✓ knowledge_graph_service 导入成功")
except Exception as e:
    print(f"  ✗ knowledge_graph_service 导入失败: {e}")
    sys.exit(1)

# Step 2: 测试LLM API调用
print("\n[Step 2] 测试LLM API调用...")

async def test_llm_api():
    ai_service = AIService()

    # 简单测试
    test_prompt = "请用JSON格式返回一个包含name和age的对象，例如：{\"name\": \"张三\", \"age\": 25}"

    print(f"  发送测试请求...")
    try:
        response = await ai_service.chat_async(
            question=test_prompt,
            system_prompt="只输出JSON，不要其他内容。"
        )

        print(f"  原始响应类型: {type(response)}")
        print(f"  原始响应内容: {str(response)[:200]}")

        # 处理元组
        if isinstance(response, tuple):
            print(f"  检测到元组，提取第一个元素...")
            response = response[0]

        # 规范化
        response = normalize_llm_output(response)
        print(f"  规范化后: {response[:200] if response else 'None'}")

        return True, response
    except Exception as e:
        print(f"  ✗ LLM API调用失败: {e}")
        import traceback
        traceback.print_exc()
        return False, str(e)

# Step 3: 测试知识图谱抽取
async def test_kg_extraction():
    print("\n[Step 3] 测试知识图谱抽取...")

    # 简单测试文本
    test_text = """
    机器学习是人工智能的一个子领域。深度学习是机器学习的一种方法。
    CNN是一种常用的深度学习模型，主要用于图像识别。
    Transformer是另一种重要的深度学习架构，主要用于自然语言处理。
    """

    ai_service = AIService()

    prompt = f"""你是一位人工智能领域的知识图谱专家。请从以下文本中抽取知识实体和关系。

文本：{test_text}

输出JSON格式：
{{
    "entities": [
        {{"id": "e1", "name": "实体名", "type": "concept", "description": "描述", "importance": 8}}
    ],
    "relations": [
        {{"source": "e1", "target": "e2", "type": "is_a"}}
    ]
}}

只输出JSON，不要其他内容。"""

    print(f"  发送知识图谱抽取请求...")
    try:
        response = await ai_service.chat_async(
            question=prompt,
            system_prompt="你是知识图谱抽取专家。只输出有效的JSON格式数据，不要包含任何其他内容。"
        )

        print(f"  原始响应类型: {type(response)}")

        # 处理元组
        if isinstance(response, tuple):
            print(f"  检测到元组，提取第一个元素...")
            response = response[0]

        response = normalize_llm_output(response)
        print(f"  规范化后内容（前500字符）:\n{response[:500] if response else 'None'}")

        # 尝试解析JSON
        json_str = response.strip()

        # 移除markdown代码块
        if json_str.startswith("```"):
            lines = json_str.split("\n")
            start_idx = 1
            end_idx = len(lines)
            for i, line in enumerate(lines):
                if line.strip().startswith("```") and i > 0:
                    end_idx = i
                    break
            json_str = "\n".join(lines[start_idx:end_idx])
            print(f"  移除markdown后:\n{json_str[:300]}")

        try:
            data = json.loads(json_str)
            print(f"\n  ✓ JSON解析成功!")
            print(f"  实体数量: {len(data.get('entities', []))}")
            print(f"  关系数量: {len(data.get('relations', []))}")

            if data.get('entities'):
                print("\n  实体列表:")
                for e in data['entities'][:5]:
                    print(f"    - {e.get('name')} ({e.get('type')}): {e.get('description', '')[:30]}")

            return True, data
        except json.JSONDecodeError as e:
            print(f"  ✗ JSON解析失败: {e}")
            return False, str(e)

    except Exception as e:
        print(f"  ✗ 知识图谱抽取失败: {e}")
        import traceback
        traceback.print_exc()
        return False, str(e)

async def main():
    # 测试LLM API
    success, result = await test_llm_api()
    if not success:
        print("\n❌ LLM API调用失败，请检查API配置！")
        return

    print("\n✓ LLM API调用成功")

    # 测试知识图谱抽取
    success, result = await test_kg_extraction()
    if not success:
        print("\n❌ 知识图谱抽取失败！")
        return

    print("\n" + "=" * 60)
    print("✓ 所有测试通过！知识图谱功能应该正常工作。")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())
