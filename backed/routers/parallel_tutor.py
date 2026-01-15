"""
Parallel Tutor Router - 多Agent并行教学API路由
实现设计文档中的并行教学系统接口
支持：并行生成 → 作答 → 批改解析 → 错题巩固 → 教学总结
"""
import logging
import uuid
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from database import get_db
from utils.auth import get_current_user
from models import User, ChatHistory
from services.parallel_tutor_service import get_parallel_tutor_service, TutorResult

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/parallel-tutor", tags=["并行教学系统"])


# ==================== Pydantic Models ====================

class ParallelTutorRequest(BaseModel):
    """并行教学请求"""
    query: str = Field(..., description="用户查询", min_length=1)
    course_id: Optional[int] = Field(None, description="课程ID")
    difficulty: str = Field("medium", description="难度: easy/medium/hard")
    question_count: int = Field(3, description="题目数量", ge=1, le=10)


class KnowledgePanelData(BaseModel):
    """知识面板数据"""
    type: str = "knowledge"
    content: str = ""
    sources: List[Dict[str, Any]] = []
    confidence: float = 0.0
    error: Optional[str] = None


class QuizPanelData(BaseModel):
    """练习面板数据"""
    type: str = "quiz"
    questions: List[Dict[str, Any]] = []
    difficulty_distribution: Dict[str, int] = {}
    error: Optional[str] = None


class ParallelTutorResponse(BaseModel):
    """并行教学响应（不含Tutor总结，等用户作答后再生成）"""
    success: bool
    left_panel: KnowledgePanelData
    right_panel: QuizPanelData
    execution_time_ms: float = 0.0
    agents_used: List[str] = []
    trace_id: str
    topic: str = ""  # 提取的主题，用于后续接口


class GradeRequest(BaseModel):
    """批改请求"""
    topic: str = Field(..., description="学习主题")
    questions: List[Dict[str, Any]] = Field(..., description="题目列表")
    user_answers: List[str] = Field(..., description="用户答案列表")


class GradeResultItem(BaseModel):
    """单题批改结果"""
    question_index: int
    question_text: str
    user_answer: str
    correct_answer: str
    is_correct: bool
    explanation: str  # 详细解析
    knowledge_point: str = ""  # 涉及的知识点


class GradeResponse(BaseModel):
    """批改响应"""
    success: bool
    total_count: int
    correct_count: int
    score: float
    results: List[GradeResultItem]
    wrong_question_indices: List[int]  # 错题索引
    weak_points: List[str] = []  # 薄弱知识点


class RecommendRequest(BaseModel):
    """推荐巩固题目请求"""
    topic: str = Field(..., description="学习主题")
    wrong_questions: List[Dict[str, Any]] = Field(..., description="错题列表")
    difficulty: str = Field("medium", description="难度")
    count: int = Field(2, description="每道错题推荐的巩固题数量", ge=1, le=3)


class RecommendResponse(BaseModel):
    """推荐巩固题目响应"""
    success: bool
    reinforcement_questions: List[Dict[str, Any]]  # 巩固题目
    related_to: List[str]  # 关联的原错题


class TutorSummaryRequest(BaseModel):
    """教学总结请求"""
    topic: str = Field(..., description="学习主题")
    knowledge_content: str = Field(..., description="知识讲解内容")
    quiz_results: Dict[str, Any] = Field(..., description="作答结果")
    reinforcement_results: Optional[Dict[str, Any]] = Field(None, description="巩固题作答结果")


class TutorSummaryResponse(BaseModel):
    """教学总结响应"""
    success: bool
    teaching_summary: str  # 教学总结
    learning_suggestions: List[str] = []  # 学习建议
    mastery_level: str = ""  # 掌握程度评估


class SystemStatusResponse(BaseModel):
    """系统状态响应"""
    status: str
    agents: List[Dict[str, str]]
    description: str


# ==================== API Endpoints ====================

@router.post("/teach", response_model=ParallelTutorResponse)
async def parallel_teach(
    request: ParallelTutorRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    并行教学接口 - 第一步

    并行调用Knowledge Agent和Quiz Agent生成知识讲解和练习题。
    不调用Tutor Agent，等用户作答后再生成教学总结。

    返回结构化数据，支持前端左右分栏展示：
    - 左侧：知识讲解 + 来源引用
    - 右侧：练习题目
    """
    trace_id = str(uuid.uuid4())
    logger.info(f"[{trace_id}] User {current_user.id} parallel teach: {request.query[:50]}...")

    try:
        # 获取并行教学服务
        tutor_service = get_parallel_tutor_service(db)

        # 执行并行生成（不调用Tutor Agent）
        result = await tutor_service.parallel_generate(
            user_input=request.query,
            course_id=request.course_id,
            difficulty=request.difficulty,
            question_count=request.question_count
        )

        return ParallelTutorResponse(
            success=True,
            left_panel=KnowledgePanelData(
                type=result.left_panel.get("type", "knowledge"),
                content=result.left_panel.get("content", ""),
                sources=result.left_panel.get("sources", []),
                confidence=result.left_panel.get("confidence", 0.0),
                error=result.left_panel.get("error")
            ),
            right_panel=QuizPanelData(
                type=result.right_panel.get("type", "quiz"),
                questions=result.right_panel.get("questions", []),
                difficulty_distribution=result.right_panel.get("difficulty_distribution", {}),
                error=result.right_panel.get("error")
            ),
            execution_time_ms=result.execution_time_ms,
            agents_used=result.agents_used,
            trace_id=trace_id,
            topic=result.topic
        )

    except Exception as e:
        logger.error(f"[{trace_id}] Parallel teach error: {e}")
        raise HTTPException(status_code=500, detail=f"教学处理失败: {str(e)}")


@router.get("/status", response_model=SystemStatusResponse)
async def get_system_status(
    current_user: User = Depends(get_current_user)
):
    """
    获取并行教学系统状态

    返回系统中可用的Agent列表和状态
    """
    agents = [
        {
            "name": "Knowledge Agent",
            "description": "知识检索与讲解专家，负责RAG检索和知识生成",
            "status": "active"
        },
        {
            "name": "Quiz Agent",
            "description": "出题专家，负责生成不同难度的练习题",
            "status": "active"
        },
        {
            "name": "Tutor Agent",
            "description": "教学整合专家，负责整合知识和练习为教学内容",
            "status": "active"
        },
        {
            "name": "Orchestrator",
            "description": "编排器，负责意图分析和并行任务调度",
            "status": "active"
        }
    ]

    return SystemStatusResponse(
        status="healthy",
        agents=agents,
        description="多Agent并行教学系统 - 支持知识讲解与练习题并行生成"
    )


@router.post("/knowledge-only")
async def knowledge_only(
    topic: str,
    course_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    仅获取知识讲解

    单独调用Knowledge Agent获取知识讲解内容
    """
    trace_id = str(uuid.uuid4())
    logger.info(f"[{trace_id}] User {current_user.id} knowledge only: {topic[:50]}...")

    try:
        tutor_service = get_parallel_tutor_service(db)
        result = await tutor_service._call_knowledge_agent(topic, course_id)

        return {
            "success": result.error is None,
            "content": result.content,
            "sources": result.sources,
            "confidence": result.confidence,
            "error": result.error,
            "trace_id": trace_id
        }

    except Exception as e:
        logger.error(f"[{trace_id}] Knowledge only error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/quiz-only")
async def quiz_only(
    topic: str,
    count: int = 3,
    difficulty: str = "medium",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    仅生成练习题

    单独调用Quiz Agent生成练习题
    """
    trace_id = str(uuid.uuid4())
    logger.info(f"[{trace_id}] User {current_user.id} quiz only: {topic[:50]}...")

    try:
        tutor_service = get_parallel_tutor_service(db)
        result = await tutor_service._call_quiz_agent(topic, count, difficulty)

        return {
            "success": result.error is None,
            "questions": result.questions,
            "difficulty_distribution": result.difficulty_distribution,
            "error": result.error,
            "trace_id": trace_id
        }

    except Exception as e:
        logger.error(f"[{trace_id}] Quiz only error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/grade", response_model=GradeResponse)
async def grade_answers(
    request: GradeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    批改答案接口 - 第二步

    对用户提交的答案进行批改，返回详细解析和薄弱知识点。
    """
    logger.info(f"User {current_user.id} grading answers for topic: {request.topic}")

    try:
        tutor_service = get_parallel_tutor_service(db)
        result = await tutor_service.grade_answers(
            topic=request.topic,
            questions=request.questions,
            user_answers=request.user_answers
        )

        return GradeResponse(
            success=True,
            total_count=result["total_count"],
            correct_count=result["correct_count"],
            score=result["score"],
            results=[GradeResultItem(**item) for item in result["results"]],
            wrong_question_indices=result["wrong_question_indices"],
            weak_points=result.get("weak_points", [])
        )

    except Exception as e:
        logger.error(f"Grade answers error: {e}")
        raise HTTPException(status_code=500, detail=f"批改失败: {str(e)}")


@router.post("/recommend-similar", response_model=RecommendResponse)
async def recommend_similar_questions(
    request: RecommendRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    推荐同类型巩固题目接口 - 第三步（可选）

    根据用户的错题，生成同类型的巩固练习题。
    """
    logger.info(f"User {current_user.id} requesting similar questions for topic: {request.topic}")

    try:
        tutor_service = get_parallel_tutor_service(db)
        result = await tutor_service.recommend_similar_questions(
            topic=request.topic,
            wrong_questions=request.wrong_questions,
            difficulty=request.difficulty,
            count=request.count
        )

        return RecommendResponse(
            success=True,
            reinforcement_questions=result["reinforcement_questions"],
            related_to=result["related_to"]
        )

    except Exception as e:
        logger.error(f"Recommend similar questions error: {e}")
        raise HTTPException(status_code=500, detail=f"推荐题目失败: {str(e)}")


@router.post("/tutor-summary", response_model=TutorSummaryResponse)
async def generate_tutor_summary(
    request: TutorSummaryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    生成教学总结接口 - 最后一步

    根据用户的作答情况（包括巩固题），由Tutor Agent生成个性化教学总结。
    """
    logger.info(f"User {current_user.id} requesting tutor summary for topic: {request.topic}")

    try:
        tutor_service = get_parallel_tutor_service(db)
        result = await tutor_service.generate_tutor_summary(
            topic=request.topic,
            knowledge_content=request.knowledge_content,
            quiz_results=request.quiz_results,
            reinforcement_results=request.reinforcement_results
        )

        # 保存对话记录
        chat_record = ChatHistory(
            user_id=current_user.id,
            conversation_id=str(uuid.uuid4()),
            question=f"学习主题: {request.topic}",
            answer=result["teaching_summary"],
            course_id=None
        )
        db.add(chat_record)
        db.commit()

        return TutorSummaryResponse(
            success=True,
            teaching_summary=result["teaching_summary"],
            learning_suggestions=result.get("learning_suggestions", []),
            mastery_level=result.get("mastery_level", "")
        )

    except Exception as e:
        logger.error(f"Generate tutor summary error: {e}")
        raise HTTPException(status_code=500, detail=f"生成教学总结失败: {str(e)}")
