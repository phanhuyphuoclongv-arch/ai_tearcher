"""
Multi-Agent Router - 多Agent协作API路由
提供多Agent协作查询接口
对应课程第7章：AI智能体开发
"""
import logging
import uuid
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from database import get_db
from utils.auth import get_current_user
from models import User, ChatHistory
from services.multi_agent import run_multi_agent_query, MultiAgentState

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agent", tags=["多Agent协作"])


# ==================== Pydantic Models ====================

class AgentQueryRequest(BaseModel):
    """Agent查询请求"""
    query: str = Field(..., description="用户查询", min_length=1)
    course_id: Optional[int] = Field(None, description="课程ID")
    chapter_id: Optional[int] = Field(None, description="章节ID")
    teaching_mode: str = Field("direct", description="教学模式: direct/socratic/defense")


class AgentQueryResponse(BaseModel):
    """Agent查询响应"""
    success: bool
    response: str
    citations: List[dict] = []
    agents_used: List[str] = []
    intent: Optional[str] = None
    execution_time_ms: float
    trace_id: str


class AgentStatusResponse(BaseModel):
    """Agent状态响应"""
    available_agents: List[dict]
    system_status: str


# ==================== API Endpoints ====================

@router.post("/query", response_model=AgentQueryResponse)
async def multi_agent_query(
    request: AgentQueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    多Agent协作查询

    根据用户查询自动分析意图，调用相应的Agent协作完成任务。

    支持的意图类型：
    - knowledge_query: 知识查询（调用知识检索Agent）
    - practice_request: 练习请求（调用出题Agent + 学情Agent）
    - progress_check: 进度查询（调用学情分析Agent）
    - explanation: 概念解释（调用知识Agent深度解释）
    - comprehensive: 综合学习（调用所有Agent）

    教学模式：
    - direct: 直接讲解模式
    - socratic: 苏格拉底式追问模式
    - defense: 答辩模式
    """
    trace_id = str(uuid.uuid4())
    logger.info(f"[{trace_id}] User {current_user.id} multi-agent query: {request.query[:50]}...")

    try:
        # 运行多Agent工作流
        result = await run_multi_agent_query(
            db=db,
            query=request.query,
            user_id=current_user.id,
            course_id=request.course_id,
            chapter_id=request.chapter_id,
            teaching_mode=request.teaching_mode
        )

        # 保存对话记录
        chat_record = ChatHistory(
            user_id=current_user.id,
            conversation_id=trace_id,
            question=request.query,
            answer=result.response,
            trace_id=result.trace_id,
            course_id=request.course_id
        )
        db.add(chat_record)
        db.commit()

        return AgentQueryResponse(
            success=result.status.value == "completed",
            response=result.response,
            citations=result.citations,
            agents_used=result.agents_used,
            intent=result.state.get("intent") if result.state else None,
            execution_time_ms=result.execution_time_ms,
            trace_id=result.trace_id
        )

    except Exception as e:
        logger.error(f"[{trace_id}] Multi-agent query error: {e}")
        raise HTTPException(status_code=500, detail=f"查询处理失败: {str(e)}")


@router.get("/status", response_model=AgentStatusResponse)
async def get_agent_status(
    current_user: User = Depends(get_current_user)
):
    """
    获取Agent系统状态

    返回可用的Agent列表和系统状态
    """
    available_agents = [
        {
            "type": "knowledge",
            "name": "知识检索专家",
            "description": "负责RAG检索、知识图谱查询、概念解释",
            "status": "active"
        },
        {
            "type": "quiz",
            "name": "出题专家",
            "description": "负责题目生成、难度调整、答案批改",
            "status": "active"
        },
        {
            "type": "learning_profile",
            "name": "学情分析专家",
            "description": "负责学习进度追踪、薄弱点分析、个性化建议",
            "status": "active"
        },
        {
            "type": "tutor",
            "name": "智能教师",
            "description": "负责教学对话、苏格拉底式追问、答辩模拟",
            "status": "active"
        },
        {
            "type": "orchestrator",
            "name": "协调者",
            "description": "负责意图分析、任务分发、结果整合",
            "status": "active"
        }
    ]

    return AgentStatusResponse(
        available_agents=available_agents,
        system_status="healthy"
    )


@router.post("/explain")
async def explain_concept(
    concept: str,
    depth: str = "intermediate",
    course_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    概念深度解释

    使用知识Agent对概念进行深度解释

    Args:
        concept: 要解释的概念
        depth: 解释深度 (basic/intermediate/advanced)
        course_id: 课程ID（可选，用于限定知识范围）
    """
    trace_id = str(uuid.uuid4())
    logger.info(f"[{trace_id}] User {current_user.id} explain concept: {concept}")

    try:
        from services.multi_agent.knowledge_agent import get_knowledge_agent

        agent = get_knowledge_agent(db)
        task = {
            "action": "explain",
            "query": concept,
            "depth": depth
        }
        context = {
            "trace_id": trace_id,
            "user_id": current_user.id,
            "course_id": course_id
        }

        response = await agent.execute(task, context)

        if response.success:
            return {
                "success": True,
                "concept": concept,
                "explanation": response.data.get("explanation", ""),
                "citations": response.data.get("citations", []),
                "trace_id": trace_id
            }
        else:
            raise HTTPException(status_code=500, detail=response.error)

    except Exception as e:
        logger.error(f"[{trace_id}] Explain concept error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


class GenerateQuizRequest(BaseModel):
    """生成练习题请求"""
    topic: Optional[str] = Field(None, description="题目主题")
    knowledge_points: List[str] = Field(default_factory=list, description="知识点列表")
    difficulty: str = Field("medium", description="难度")
    count: int = Field(5, description="题目数量")
    chapter_id: Optional[int] = Field(None, description="章节ID")


@router.post("/generate-quiz")
async def generate_quiz(
    request: GenerateQuizRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    生成练习题

    使用出题Agent生成练习题

    Args:
        request: 生成练习题请求，包含topic/knowledge_points/difficulty/count/chapter_id
    """
    trace_id = str(uuid.uuid4())
    logger.info(f"[{trace_id}] User {current_user.id} generate quiz")

    try:
        from services.multi_agent.quiz_agent import get_quiz_agent

        # 如果提供了topic但没有knowledge_points，将topic作为知识点
        knowledge_points = request.knowledge_points
        if not knowledge_points and request.topic:
            knowledge_points = [request.topic]

        agent = get_quiz_agent(db)
        task = {
            "action": "generate",
            "knowledge_points": knowledge_points,
            "difficulty": request.difficulty,
            "count": request.count
        }
        context = {
            "trace_id": trace_id,
            "user_id": current_user.id,
            "chapter_id": request.chapter_id
        }

        response = await agent.execute(task, context)

        if response.success:
            return {
                "success": True,
                "questions": response.data.get("questions", []),
                "count": response.data.get("count", 0),
                "trace_id": trace_id
            }
        else:
            raise HTTPException(status_code=500, detail=response.error)

    except Exception as e:
        logger.error(f"[{trace_id}] Generate quiz error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/learning-profile")
async def get_learning_profile(
    course_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取学习画像

    使用学情分析Agent获取用户的学习画像

    Args:
        course_id: 课程ID（可选）
    """
    trace_id = str(uuid.uuid4())
    logger.info(f"[{trace_id}] User {current_user.id} get learning profile")

    try:
        from services.multi_agent.profile_agent import get_profile_agent

        agent = get_profile_agent(db)
        task = {"action": "get_progress"}
        context = {
            "trace_id": trace_id,
            "user_id": current_user.id,
            "course_id": course_id
        }

        response = await agent.execute(task, context)

        if response.success:
            return {
                "success": True,
                "profile": response.data,
                "trace_id": trace_id
            }
        else:
            raise HTTPException(status_code=500, detail=response.error)

    except Exception as e:
        logger.error(f"[{trace_id}] Get learning profile error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
