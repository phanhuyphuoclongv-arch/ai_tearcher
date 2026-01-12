"""
RAG Evaluation Service - RAG评测体系
提供RAG系统的质量评估，包括检索质量、答案质量、忠实度等指标
对应课程第6章：大模型应用开发
"""
import logging
import json
import uuid
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class EvaluationMetric(str, Enum):
    """评估指标类型"""
    RELEVANCE = "relevance"           # 检索相关性
    FAITHFULNESS = "faithfulness"     # 答案忠实度
    ANSWER_QUALITY = "answer_quality" # 答案质量
    CONTEXT_RECALL = "context_recall" # 上下文召回率
    CONTEXT_PRECISION = "context_precision"  # 上下文精确率
    GROUNDEDNESS = "groundedness"     # 答案有据性


@dataclass
class RetrievalResult:
    """检索结果"""
    doc_id: str = ""
    content: str = ""
    score: float = 0.0
    source: str = ""
    is_relevant: Optional[bool] = None  # 人工标注或LLM判断


@dataclass
class EvaluationCase:
    """评测用例"""
    case_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    question: str = ""
    ground_truth: str = ""  # 标准答案（如果有）
    retrieved_contexts: List[RetrievalResult] = field(default_factory=list)
    generated_answer: str = ""
    course_id: Optional[int] = None
    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "case_id": self.case_id,
            "question": self.question,
            "ground_truth": self.ground_truth,
            "retrieved_count": len(self.retrieved_contexts),
            "generated_answer": self.generated_answer[:200] + "..." if len(self.generated_answer) > 200 else self.generated_answer,
            "course_id": self.course_id,
            "created_at": self.created_at.isoformat()
        }


@dataclass
class EvaluationResult:
    """评测结果"""
    case_id: str = ""
    metrics: Dict[str, float] = field(default_factory=dict)
    details: Dict[str, Any] = field(default_factory=dict)
    overall_score: float = 0.0
    evaluation_time: float = 0.0  # 评测耗时（秒）

    def to_dict(self) -> Dict[str, Any]:
        return {
            "case_id": self.case_id,
            "metrics": self.metrics,
            "overall_score": self.overall_score,
            "evaluation_time": self.evaluation_time,
            "details": self.details
        }


@dataclass
class BatchEvaluationResult:
    """批量评测结果"""
    batch_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    total_cases: int = 0
    evaluated_cases: int = 0
    average_metrics: Dict[str, float] = field(default_factory=dict)
    individual_results: List[EvaluationResult] = field(default_factory=list)
    evaluation_time: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "batch_id": self.batch_id,
            "total_cases": self.total_cases,
            "evaluated_cases": self.evaluated_cases,
            "average_metrics": self.average_metrics,
            "evaluation_time": self.evaluation_time,
            "results_summary": [r.to_dict() for r in self.individual_results[:10]]
        }


class RAGEvaluator:
    """
    RAG评测器

    评测维度:
    1. 检索质量 - 检索结果与问题的相关性
    2. 答案忠实度 - 答案是否基于检索内容
    3. 答案质量 - 答案的完整性、准确性、可读性
    4. 上下文利用 - 检索内容的利用程度
    """

    def __init__(self, db: Session):
        """初始化RAG评测器"""
        self.db = db
        from services.ai_service import AIService
        self.ai_service = AIService()

    async def evaluate_single(
        self,
        case: EvaluationCase,
        metrics: Optional[List[EvaluationMetric]] = None
    ) -> EvaluationResult:
        """
        评测单个用例

        Args:
            case: 评测用例
            metrics: 要评测的指标列表，默认全部

        Returns:
            EvaluationResult: 评测结果
        """
        import time
        start_time = time.time()

        trace_id = str(uuid.uuid4())
        logger.info(f"[{trace_id}] Evaluating case: {case.case_id}")

        if metrics is None:
            metrics = [
                EvaluationMetric.RELEVANCE,
                EvaluationMetric.FAITHFULNESS,
                EvaluationMetric.ANSWER_QUALITY
            ]

        result = EvaluationResult(case_id=case.case_id)
        details = {}

        # 评测各指标
        for metric in metrics:
            try:
                if metric == EvaluationMetric.RELEVANCE:
                    score, detail = await self._evaluate_relevance(case)
                elif metric == EvaluationMetric.FAITHFULNESS:
                    score, detail = await self._evaluate_faithfulness(case)
                elif metric == EvaluationMetric.ANSWER_QUALITY:
                    score, detail = await self._evaluate_answer_quality(case)
                elif metric == EvaluationMetric.CONTEXT_RECALL:
                    score, detail = await self._evaluate_context_recall(case)
                elif metric == EvaluationMetric.CONTEXT_PRECISION:
                    score, detail = await self._evaluate_context_precision(case)
                elif metric == EvaluationMetric.GROUNDEDNESS:
                    score, detail = await self._evaluate_groundedness(case)
                else:
                    continue

                result.metrics[metric.value] = score
                details[metric.value] = detail

            except Exception as e:
                logger.error(f"[{trace_id}] Error evaluating {metric.value}: {e}")
                result.metrics[metric.value] = 0.0
                details[metric.value] = {"error": str(e)}

        # 计算综合得分
        if result.metrics:
            result.overall_score = sum(result.metrics.values()) / len(result.metrics)

        result.details = details
        result.evaluation_time = time.time() - start_time

        logger.info(f"[{trace_id}] Evaluation complete, overall score: {result.overall_score:.2f}")
        return result

    async def evaluate_batch(
        self,
        cases: List[EvaluationCase],
        metrics: Optional[List[EvaluationMetric]] = None
    ) -> BatchEvaluationResult:
        """
        批量评测

        Args:
            cases: 评测用例列表
            metrics: 要评测的指标列表

        Returns:
            BatchEvaluationResult: 批量评测结果
        """
        import time
        start_time = time.time()

        batch_result = BatchEvaluationResult(total_cases=len(cases))

        for case in cases:
            try:
                result = await self.evaluate_single(case, metrics)
                batch_result.individual_results.append(result)
                batch_result.evaluated_cases += 1
            except Exception as e:
                logger.error(f"Error evaluating case {case.case_id}: {e}")

        # 计算平均指标
        if batch_result.individual_results:
            all_metrics = {}
            for result in batch_result.individual_results:
                for metric, score in result.metrics.items():
                    if metric not in all_metrics:
                        all_metrics[metric] = []
                    all_metrics[metric].append(score)

            batch_result.average_metrics = {
                metric: sum(scores) / len(scores)
                for metric, scores in all_metrics.items()
            }

        batch_result.evaluation_time = time.time() - start_time
        return batch_result

    async def create_evaluation_case(
        self,
        question: str,
        course_id: Optional[int] = None,
        ground_truth: Optional[str] = None
    ) -> EvaluationCase:
        """
        创建评测用例（执行RAG并记录结果）

        Args:
            question: 问题
            course_id: 课程ID
            ground_truth: 标准答案（可选）

        Returns:
            EvaluationCase: 评测用例
        """
        from services.enhanced_rag_service import get_enhanced_rag_service

        case = EvaluationCase(
            question=question,
            ground_truth=ground_truth or "",
            course_id=course_id
        )

        try:
            # 执行RAG检索和生成
            rag_service = get_enhanced_rag_service(self.db)
            result = await rag_service.query(
                question=question,
                course_id=course_id,
                use_rerank=True,
                top_k=5
            )

            # 记录检索结果
            case.retrieved_contexts = [
                RetrievalResult(
                    doc_id=str(c.doc_id),
                    content=c.snippet,
                    score=c.score,
                    source=c.source
                )
                for c in result.citations
            ]

            # 记录生成的答案
            case.generated_answer = result.answer

        except Exception as e:
            logger.error(f"Error creating evaluation case: {e}")
            case.generated_answer = f"Error: {str(e)}"

        return case

    # ==================== 评测方法 ====================

    async def _evaluate_relevance(
        self,
        case: EvaluationCase
    ) -> Tuple[float, Dict[str, Any]]:
        """
        评估检索相关性

        判断检索到的文档是否与问题相关
        """
        from services.ai_service import normalize_llm_output

        if not case.retrieved_contexts:
            return 0.0, {"reason": "No retrieved contexts"}

        contexts_text = "\n\n".join([
            f"[文档{i+1}]: {ctx.content[:300]}"
            for i, ctx in enumerate(case.retrieved_contexts[:5])
        ])

        prompt = f"""请评估以下检索结果与问题的相关性。

问题：{case.question}

检索到的文档：
{contexts_text}

请对每个文档判断是否与问题相关，并给出整体相关性评分。

用JSON格式输出：
{{
    "document_relevance": [
        {{"doc_index": 1, "is_relevant": true/false, "reason": "原因"}},
        ...
    ],
    "overall_score": 0.0-1.0,
    "reasoning": "整体评估理由"
}}"""

        try:
            response, _ = self.ai_service.chat(prompt)
            response = normalize_llm_output(response)
            result = json.loads(self._clean_json(response))

            score = float(result.get("overall_score", 0.5))
            return score, result

        except Exception as e:
            logger.warning(f"Relevance evaluation error: {e}")
            # 降级：使用检索分数作为相关性估计
            avg_score = sum(ctx.score for ctx in case.retrieved_contexts) / len(case.retrieved_contexts)
            return avg_score, {"fallback": True, "avg_retrieval_score": avg_score}

    async def _evaluate_faithfulness(
        self,
        case: EvaluationCase
    ) -> Tuple[float, Dict[str, Any]]:
        """
        评估答案忠实度

        判断生成的答案是否忠实于检索到的内容，没有幻觉
        """
        from services.ai_service import normalize_llm_output

        if not case.generated_answer or not case.retrieved_contexts:
            return 0.0, {"reason": "Missing answer or contexts"}

        contexts_text = "\n\n".join([
            f"[来源{i+1}]: {ctx.content[:400]}"
            for i, ctx in enumerate(case.retrieved_contexts[:5])
        ])

        prompt = f"""请评估生成的答案是否忠实于参考资料，没有编造信息。

参考资料：
{contexts_text}

生成的答案：
{case.generated_answer}

请分析：
1. 答案中的每个关键陈述是否有参考资料支持
2. 是否存在幻觉（编造的信息）
3. 是否存在与参考资料矛盾的内容

用JSON格式输出：
{{
    "supported_claims": ["有支持的陈述1", "有支持的陈述2"],
    "unsupported_claims": ["无支持的陈述（如果有）"],
    "contradictions": ["矛盾之处（如果有）"],
    "faithfulness_score": 0.0-1.0,
    "reasoning": "评估理由"
}}"""

        try:
            response, _ = self.ai_service.chat(prompt)
            response = normalize_llm_output(response)
            result = json.loads(self._clean_json(response))

            score = float(result.get("faithfulness_score", 0.5))
            return score, result

        except Exception as e:
            logger.warning(f"Faithfulness evaluation error: {e}")
            return 0.5, {"error": str(e)}

    async def _evaluate_answer_quality(
        self,
        case: EvaluationCase
    ) -> Tuple[float, Dict[str, Any]]:
        """
        评估答案质量

        从完整性、准确性、可读性等维度评估
        """
        from services.ai_service import normalize_llm_output

        if not case.generated_answer:
            return 0.0, {"reason": "No generated answer"}

        prompt = f"""请评估以下答案的质量。

问题：{case.question}

生成的答案：
{case.generated_answer}

{"标准答案：" + case.ground_truth if case.ground_truth else ""}

请从以下维度评估（每项0-1分）：
1. 完整性：是否完整回答了问题
2. 准确性：信息是否准确
3. 清晰度：表达是否清晰易懂
4. 结构性：是否有良好的组织结构

用JSON格式输出：
{{
    "completeness": 0.0-1.0,
    "accuracy": 0.0-1.0,
    "clarity": 0.0-1.0,
    "structure": 0.0-1.0,
    "overall_score": 0.0-1.0,
    "strengths": ["优点1", "优点2"],
    "weaknesses": ["不足1", "不足2"],
    "reasoning": "评估理由"
}}"""

        try:
            response, _ = self.ai_service.chat(prompt)
            response = normalize_llm_output(response)
            result = json.loads(self._clean_json(response))

            score = float(result.get("overall_score", 0.5))
            return score, result

        except Exception as e:
            logger.warning(f"Answer quality evaluation error: {e}")
            return 0.5, {"error": str(e)}

    async def _evaluate_context_recall(
        self,
        case: EvaluationCase
    ) -> Tuple[float, Dict[str, Any]]:
        """
        评估上下文召回率

        判断标准答案中的关键信息是否被检索到
        需要有ground_truth
        """
        from services.ai_service import normalize_llm_output

        if not case.ground_truth:
            return 0.0, {"reason": "No ground truth provided"}

        if not case.retrieved_contexts:
            return 0.0, {"reason": "No retrieved contexts"}

        contexts_text = "\n\n".join([
            f"[文档{i+1}]: {ctx.content[:300]}"
            for i, ctx in enumerate(case.retrieved_contexts[:5])
        ])

        prompt = f"""请评估检索结果是否包含了回答问题所需的关键信息。

问题：{case.question}

标准答案：{case.ground_truth}

检索到的文档：
{contexts_text}

请分析：
1. 标准答案中的关键信息点
2. 哪些信息点在检索结果中能找到
3. 哪些信息点缺失

用JSON格式输出：
{{
    "key_points_in_ground_truth": ["关键点1", "关键点2"],
    "points_found_in_context": ["找到的点1", "找到的点2"],
    "points_missing": ["缺失的点（如果有）"],
    "recall_score": 0.0-1.0,
    "reasoning": "评估理由"
}}"""

        try:
            response, _ = self.ai_service.chat(prompt)
            response = normalize_llm_output(response)
            result = json.loads(self._clean_json(response))

            score = float(result.get("recall_score", 0.5))
            return score, result

        except Exception as e:
            logger.warning(f"Context recall evaluation error: {e}")
            return 0.5, {"error": str(e)}

    async def _evaluate_context_precision(
        self,
        case: EvaluationCase
    ) -> Tuple[float, Dict[str, Any]]:
        """
        评估上下文精确率

        判断检索到的内容中有多少是真正有用的
        """
        from services.ai_service import normalize_llm_output

        if not case.retrieved_contexts:
            return 0.0, {"reason": "No retrieved contexts"}

        contexts_text = "\n\n".join([
            f"[文档{i+1}]: {ctx.content[:300]}"
            for i, ctx in enumerate(case.retrieved_contexts[:5])
        ])

        prompt = f"""请评估检索结果的精确率，即检索到的内容中有多少是真正有用的。

问题：{case.question}

检索到的文档：
{contexts_text}

请分析每个文档：
1. 是否包含回答问题所需的信息
2. 信息的相关程度

用JSON格式输出：
{{
    "document_analysis": [
        {{"doc_index": 1, "is_useful": true/false, "usefulness_score": 0.0-1.0, "reason": "原因"}}
    ],
    "useful_docs_count": 数量,
    "total_docs_count": 总数,
    "precision_score": 0.0-1.0,
    "reasoning": "评估理由"
}}"""

        try:
            response, _ = self.ai_service.chat(prompt)
            response = normalize_llm_output(response)
            result = json.loads(self._clean_json(response))

            score = float(result.get("precision_score", 0.5))
            return score, result

        except Exception as e:
            logger.warning(f"Context precision evaluation error: {e}")
            return 0.5, {"error": str(e)}

    async def _evaluate_groundedness(
        self,
        case: EvaluationCase
    ) -> Tuple[float, Dict[str, Any]]:
        """
        评估答案有据性

        判断答案中的每个陈述是否都有依据
        """
        from services.ai_service import normalize_llm_output

        if not case.generated_answer or not case.retrieved_contexts:
            return 0.0, {"reason": "Missing answer or contexts"}

        contexts_text = "\n\n".join([
            f"[来源{i+1}]: {ctx.content[:400]}"
            for i, ctx in enumerate(case.retrieved_contexts[:5])
        ])

        prompt = f"""请评估答案的有据性，即答案中的陈述是否都有明确的来源支持。

参考资料：
{contexts_text}

生成的答案：
{case.generated_answer}

请将答案分解为独立的陈述，并判断每个陈述：
1. 是否有参考资料明确支持
2. 支持的来源是哪个文档

用JSON格式输出：
{{
    "claims": [
        {{
            "claim": "陈述内容",
            "is_grounded": true/false,
            "source_doc": 1或null,
            "confidence": 0.0-1.0
        }}
    ],
    "grounded_claims_count": 数量,
    "total_claims_count": 总数,
    "groundedness_score": 0.0-1.0,
    "reasoning": "评估理由"
}}"""

        try:
            response, _ = self.ai_service.chat(prompt)
            response = normalize_llm_output(response)
            result = json.loads(self._clean_json(response))

            score = float(result.get("groundedness_score", 0.5))
            return score, result

        except Exception as e:
            logger.warning(f"Groundedness evaluation error: {e}")
            return 0.5, {"error": str(e)}

    def _clean_json(self, content: str) -> str:
        """清理JSON响应"""
        content = content.strip()
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
        return content.strip()


def get_rag_evaluator(db: Session) -> RAGEvaluator:
    """获取RAG评测器实例"""
    return RAGEvaluator(db)
