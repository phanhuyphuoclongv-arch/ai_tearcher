"""
Parallel Tutor Router - 多Agent并行教学API路由
实现设计文档中的并行教学系统接口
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
    """并行教学响应"""
    success: bool
    teaching_text: str = ""
    left_panel: KnowledgePanelData
    right_panel: QuizPanelData
    execution_time_ms: float = 0.0
    agents_used: List[str] = []
    trace_id: str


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
    并行教学接口

    根据用户输入，并行调用Knowledge Agent和Quiz Agent，
    然后由Tutor Agent整合为教学内容。

    返回结构化数据，支持前端左右分栏展示：
    - 左侧：知识讲解 + 来源引用
    - 右侧：练习题目
    - 中间：教学整合文本
    """
    trace_id = str(uuid.uuid4())
    logger.info(f"[{trace_id}] User {current_user.id} parallel teach: {request.query[:50]}...")

    try:
        # 获取并行教学服务
        tutor_service = get_parallel_tutor_service(db)

        # 执行并行教学编排
        result: TutorResult = await tutor_service.orchestrate(
            user_input=request.query,
            course_id=request.course_id,
            difficulty=request.difficulty,
            question_count=request.question_count
        )

        # 保存对话记录
        chat_record = ChatHistory(
            user_id=current_user.id,
            conversation_id=trace_id,
            question=request.query,
            answer=result.teaching_text,
            trace_id=trace_id,
            course_id=request.course_id
        )
        db.add(chat_record)
        db.commit()

        return ParallelTutorResponse(
            success=True,
            teaching_text=result.teaching_text,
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
            trace_id=trace_id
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
