"""
RAG Evaluation Framework - 评测脚手架
用于评测RAG系统的Recall、Faithfulness、Latency等指标
"""
import asyncio
import json
import time
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from database import get_db
from services.enhanced_rag_service import get_enhanced_rag_service


# ==================== 测试数据集 ====================

TEST_DATASET = [
    {
        "id": 1,
        "question": "什么是RAG？",
        "expected_keywords": ["检索增强生成", "Retrieval", "Augmented", "Generation"],
        "course_id": None
    },
    {
        "id": 2,
        "question": "向量数据库的作用是什么？",
        "expected_keywords": ["向量", "相似度", "检索", "embedding"],
        "course_id": None
    },
    {
        "id": 3,
        "question": "什么是Agent？",
        "expected_keywords": ["智能体", "自主", "工具", "决策"],
        "course_id": None
    },
    {
        "id": 4,
        "question": "LangChain是什么？",
        "expected_keywords": ["框架", "链", "LLM", "应用"],
        "course_id": None
    },
    {
        "id": 5,
        "question": "什么是Prompt Engineering？",
        "expected_keywords": ["提示词", "工程", "优化", "设计"],
        "course_id": None
    },
    # 添加更多测试用例...
    {
        "id": 6,
        "question": "如何评估RAG系统的性能？",
        "expected_keywords": ["评测", "指标", "Recall", "Precision"],
        "course_id": None
    },
    {
        "id": 7,
        "question": "什么是Few-shot Learning？",
        "expected_keywords": ["少样本", "学习", "示例", "上下文"],
        "course_id": None
    },
    {
        "id": 8,
        "question": "向量检索和关键词检索有什么区别？",
        "expected_keywords": ["语义", "BM25", "相似度", "匹配"],
        "course_id": None
    },
    {
        "id": 9,
        "question": "什么是Rerank？",
        "expected_keywords": ["重排", "排序", "相关性", "打分"],
        "course_id": None
    },
    {
        "id": 10,
        "question": "如何防止提示注入攻击？",
        "expected_keywords": ["注入", "安全", "防护", "检测"],
        "course_id": None
    },
]


# ==================== 评测指标 ====================

class RAGEvaluator:
    """RAG评测器"""

    def __init__(self, db: Session):
        self.db = db
        self.results = []

    async def evaluate_single(
        self,
        test_case: Dict[str, Any],
        use_enhanced_rag: bool = True,
        use_rerank: bool = True
    ) -> Dict[str, Any]:
        """评测单个测试用例"""
        start_time = time.time()

        # 执行查询
        rag_service = get_enhanced_rag_service(self.db)
        result = await rag_service.query(
            question=test_case["question"],
            course_id=test_case.get("course_id"),
            use_rerank=use_rerank,
            top_k=5
        )

        latency_ms = int((time.time() - start_time) * 1000)

        # 计算指标
        metrics = {
            "test_id": test_case["id"],
            "question": test_case["question"],
            "latency_ms": latency_ms,
            "rag_used": result.rag_used,
            "citations_count": len(result.citations),
            "trace": result.trace
        }

        # Recall@K: 检查是否检索到相关内容
        if result.citations:
            answer_text = result.answer.lower()
            keywords_found = sum(
                1 for kw in test_case["expected_keywords"]
                if kw.lower() in answer_text
            )
            metrics["recall"] = keywords_found / len(test_case["expected_keywords"])
        else:
            metrics["recall"] = 0.0

        # Faithfulness: 检查是否有引用支持
        metrics["has_citations"] = len(result.citations) > 0
        metrics["faithfulness"] = 1.0 if metrics["has_citations"] else 0.0

        return metrics

    async def run_evaluation(
        self,
        test_cases: List[Dict[str, Any]],
        config_name: str,
        use_enhanced_rag: bool = True,
        use_rerank: bool = True
    ) -> Dict[str, Any]:
        """运行完整评测"""
        print(f"\n{'='*60}")
        print(f"Running evaluation: {config_name}")
        print(f"{'='*60}")

        results = []
        for i, test_case in enumerate(test_cases, 1):
            print(f"[{i}/{len(test_cases)}] Testing: {test_case['question'][:50]}...")
            try:
                metrics = await self.evaluate_single(
                    test_case,
                    use_enhanced_rag=use_enhanced_rag,
                    use_rerank=use_rerank
                )
                results.append(metrics)
                print(f"  Latency: {metrics['latency_ms']}ms | Recall: {metrics['recall']:.2f}")
            except Exception as e:
                print(f"  ERROR: {e}")
                results.append({
                    "test_id": test_case["id"],
                    "error": str(e)
                })

        # 计算汇总指标
        valid_results = [r for r in results if "error" not in r]
        summary = {
            "config": config_name,
            "total_tests": len(test_cases),
            "successful_tests": len(valid_results),
            "failed_tests": len(results) - len(valid_results),
            "avg_latency_ms": sum(r["latency_ms"] for r in valid_results) / len(valid_results) if valid_results else 0,
            "avg_recall": sum(r["recall"] for r in valid_results) / len(valid_results) if valid_results else 0,
            "avg_faithfulness": sum(r["faithfulness"] for r in valid_results) / len(valid_results) if valid_results else 0,
            "citation_rate": sum(1 for r in valid_results if r["has_citations"]) / len(valid_results) if valid_results else 0,
        }

        return {
            "summary": summary,
            "details": results
        }


# ==================== 对比实验 ====================

async def run_comparison_experiments():
    """运行对比实验"""
    db = next(get_db())
    evaluator = RAGEvaluator(db)

    # 使用前10个测试用例
    test_cases = TEST_DATASET[:10]

    experiments = []

    # 实验1: 基础RAG（无rerank）
    print("\n" + "="*60)
    print("Experiment 1: Basic RAG (No Rerank)")
    print("="*60)
    exp1 = await evaluator.run_evaluation(
        test_cases,
        config_name="Basic RAG",
        use_enhanced_rag=True,
        use_rerank=False
    )
    experiments.append(exp1)

    # 实验2: 增强RAG（有rerank）
    print("\n" + "="*60)
    print("Experiment 2: Enhanced RAG (With Rerank)")
    print("="*60)
    exp2 = await evaluator.run_evaluation(
        test_cases,
        config_name="Enhanced RAG + Rerank",
        use_enhanced_rag=True,
        use_rerank=True
    )
    experiments.append(exp2)

    # 输出对比结果
    print("\n" + "="*60)
    print("COMPARISON RESULTS")
    print("="*60)

    for exp in experiments:
        summary = exp["summary"]
        print(f"\n{summary['config']}:")
        print(f"  Success Rate: {summary['successful_tests']}/{summary['total_tests']}")
        print(f"  Avg Latency: {summary['avg_latency_ms']:.0f}ms")
        print(f"  Avg Recall@K: {summary['avg_recall']:.2%}")
        print(f"  Avg Faithfulness: {summary['avg_faithfulness']:.2%}")
        print(f"  Citation Rate: {summary['citation_rate']:.2%}")

    # 保存结果
    output_file = "evaluation_results.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(experiments, f, ensure_ascii=False, indent=2)

    print(f"\n\nResults saved to: {output_file}")
    print("="*60)

    return experiments


# ==================== 主函数 ====================

if __name__ == "__main__":
    print("="*60)
    print("RAG EVALUATION FRAMEWORK")
    print("="*60)
    print("\nThis will evaluate the RAG system with:")
    print("- 10 test questions")
    print("- 2 configurations (Basic vs Enhanced)")
    print("- Metrics: Recall@K, Faithfulness, Latency")
    print("\nStarting evaluation...")

    asyncio.run(run_comparison_experiments())

    print("\n\nEvaluation completed!")
    print("Check 'evaluation_results.json' for detailed results.")
