"""
RAG Evaluation Router - RAG评测API
提供RAG系统评测的API接口
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session

from database import get_db
from services.rag_evaluation import (
    get_rag_evaluator,
    EvaluationMetric,
    EvaluationCase,
    RetrievalResult
)

router = APIRouter(prefix="/evaluation", tags=["RAG Evaluation"])


# ==================== 请求/响应模型 ====================

class CreateCaseRequest(BaseModel):
    """创建评测用例请求"""
    question: str = Field(..., description="问题")
    course_id: Optional[int] = Field(None, description="课程ID")
    ground_truth: Optional[str] = Field(None, description="标准答案（可选）")


class EvaluateCaseRequest(BaseModel):
    """评测用例请求"""
    case_id: str = Field(..., description="用例ID")
    metrics: Optional[List[str]] = Field(
        None,
        description="要评测的指标列表，可选: relevance, faithfulness, answer_quality, context_recall, context_precision, groundedness"
    )


class QuickEvaluateRequest(BaseModel):
    """快速评测请求（创建用例并评测）"""
    question: str = Field(..., description="问题")
    course_id: Optional[int] = Field(None, description="课程ID")
    ground_truth: Optional[str] = Field(None, description="标准答案（可选）")
    metrics: Optional[List[str]] = Field(None, description="要评测的指标列表")


class BatchEvaluateRequest(BaseModel):
    """批量评测请求"""
    questions: List[str] = Field(..., description="问题列表")
    course_id: Optional[int] = Field(None, description="课程ID")
    ground_truths: Optional[List[str]] = Field(None, description="标准答案列表（可选）")
    metrics: Optional[List[str]] = Field(None, description="要评测的指标列表")


class EvaluationCaseResponse(BaseModel):
    """评测用例响应"""
    case_id: str
    question: str
    ground_truth: str
    retrieved_count: int
    generated_answer: str
    course_id: Optional[int]


class EvaluationResultResponse(BaseModel):
    """评测结果响应"""
    case_id: str
    metrics: Dict[str, float]
    overall_score: float
    evaluation_time: float
    details: Dict[str, Any]


class BatchEvaluationResponse(BaseModel):
    """批量评测响应"""
    batch_id: str
    total_cases: int
    evaluated_cases: int
    average_metrics: Dict[str, float]
    evaluation_time: float
    results_summary: List[Dict[str, Any]]


# ==================== 存储评测用例 ====================
_evaluation_cases: Dict[str, EvaluationCase] = {}


# ==================== API端点 ====================

@router.post("/case/create", response_model=EvaluationCaseResponse)
async def create_evaluation_case(
    request: CreateCaseRequest,
    db: Session = Depends(get_db)
):
    """
    创建评测用例

    执行RAG检索和生成，记录结果用于后续评测
    """
    try:
        evaluator = get_rag_evaluator(db)
        case = await evaluator.create_evaluation_case(
            question=request.question,
            course_id=request.course_id,
            ground_truth=request.ground_truth
        )

        # 存储用例
        _evaluation_cases[case.case_id] = case

        return EvaluationCaseResponse(
            case_id=case.case_id,
            question=case.question,
            ground_truth=case.ground_truth,
            retrieved_count=len(case.retrieved_contexts),
            generated_answer=case.generated_answer[:500] + "..." if len(case.generated_answer) > 500 else case.generated_answer,
            course_id=case.course_id
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建评测用例失败: {str(e)}")


@router.post("/evaluate", response_model=EvaluationResultResponse)
async def evaluate_case(
    request: EvaluateCaseRequest,
    db: Session = Depends(get_db)
):
    """
    评测指定用例

    对已创建的评测用例进行质量评估
    """
    case = _evaluation_cases.get(request.case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"评测用例不存在: {request.case_id}")

    try:
        evaluator = get_rag_evaluator(db)

        # 解析指标
        metrics = None
        if request.metrics:
            metrics = [EvaluationMetric(m) for m in request.metrics]

        result = await evaluator.evaluate_single(case, metrics)

        return EvaluationResultResponse(
            case_id=result.case_id,
            metrics=result.metrics,
            overall_score=result.overall_score,
            evaluation_time=result.evaluation_time,
            details=result.details
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"无效的评测指标: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"评测失败: {str(e)}")


@router.post("/quick-evaluate", response_model=EvaluationResultResponse)
async def quick_evaluate(
    request: QuickEvaluateRequest,
    db: Session = Depends(get_db)
):
    """
    快速评测

    一步完成：创建用例 + 执行评测
    """
    try:
        evaluator = get_rag_evaluator(db)

        # 创建用例
        case = await evaluator.create_evaluation_case(
            question=request.question,
            course_id=request.course_id,
            ground_truth=request.ground_truth
        )

        # 存储用例
        _evaluation_cases[case.case_id] = case

        # 解析指标
        metrics = None
        if request.metrics:
            metrics = [EvaluationMetric(m) for m in request.metrics]

        # 执行评测
        result = await evaluator.evaluate_single(case, metrics)

        return EvaluationResultResponse(
            case_id=result.case_id,
            metrics=result.metrics,
            overall_score=result.overall_score,
            evaluation_time=result.evaluation_time,
            details=result.details
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"无效的评测指标: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"快速评测失败: {str(e)}")


@router.post("/batch-evaluate", response_model=BatchEvaluationResponse)
async def batch_evaluate(
    request: BatchEvaluateRequest,
    db: Session = Depends(get_db)
):
    """
    批量评测

    对多个问题进行批量评测，返回汇总结果
    """
    try:
        evaluator = get_rag_evaluator(db)

        # 创建所有用例
        cases = []
        ground_truths = request.ground_truths or [None] * len(request.questions)

        for i, question in enumerate(request.questions):
            gt = ground_truths[i] if i < len(ground_truths) else None
            case = await evaluator.create_evaluation_case(
                question=question,
                course_id=request.course_id,
                ground_truth=gt
            )
            cases.append(case)
            _evaluation_cases[case.case_id] = case

        # 解析指标
        metrics = None
        if request.metrics:
            metrics = [EvaluationMetric(m) for m in request.metrics]

        # 批量评测
        batch_result = await evaluator.evaluate_batch(cases, metrics)

        return BatchEvaluationResponse(
            batch_id=batch_result.batch_id,
            total_cases=batch_result.total_cases,
            evaluated_cases=batch_result.evaluated_cases,
            average_metrics=batch_result.average_metrics,
            evaluation_time=batch_result.evaluation_time,
            results_summary=[r.to_dict() for r in batch_result.individual_results[:10]]
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"无效的评测指标: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量评测失败: {str(e)}")


@router.get("/case/{case_id}", response_model=EvaluationCaseResponse)
async def get_case(case_id: str):
    """获取评测用例详情"""
    case = _evaluation_cases.get(case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"评测用例不存在: {case_id}")

    return EvaluationCaseResponse(
        case_id=case.case_id,
        question=case.question,
        ground_truth=case.ground_truth,
        retrieved_count=len(case.retrieved_contexts),
        generated_answer=case.generated_answer[:500] + "..." if len(case.generated_answer) > 500 else case.generated_answer,
        course_id=case.course_id
    )


@router.get("/case/{case_id}/contexts")
async def get_case_contexts(case_id: str):
    """获取评测用例的检索上下文"""
    case = _evaluation_cases.get(case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"评测用例不存在: {case_id}")

    return {
        "case_id": case_id,
        "contexts": [
            {
                "doc_id": ctx.doc_id,
                "content": ctx.content,
                "score": ctx.score,
                "source": ctx.source
            }
            for ctx in case.retrieved_contexts
        ]
    }


@router.get("/metrics")
async def list_metrics():
    """列出所有可用的评测指标"""
    return {
        "metrics": [
            {
                "name": EvaluationMetric.RELEVANCE.value,
                "description": "检索相关性 - 检索结果与问题的相关程度"
            },
            {
                "name": EvaluationMetric.FAITHFULNESS.value,
                "description": "答案忠实度 - 答案是否忠实于检索内容，无幻觉"
            },
            {
                "name": EvaluationMetric.ANSWER_QUALITY.value,
                "description": "答案质量 - 完整性、准确性、清晰度、结构性"
            },
            {
                "name": EvaluationMetric.CONTEXT_RECALL.value,
                "description": "上下文召回率 - 标准答案中的信息是否被检索到（需要ground_truth）"
            },
            {
                "name": EvaluationMetric.CONTEXT_PRECISION.value,
                "description": "上下文精确率 - 检索内容中有多少是真正有用的"
            },
            {
                "name": EvaluationMetric.GROUNDEDNESS.value,
                "description": "答案有据性 - 答案中的陈述是否都有明确来源支持"
            }
        ]
    }


@router.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "service": "rag_evaluation",
        "features": [
            "relevance_evaluation",
            "faithfulness_evaluation",
            "answer_quality_evaluation",
            "context_recall_evaluation",
            "context_precision_evaluation",
            "groundedness_evaluation",
            "batch_evaluation"
        ]
    }
