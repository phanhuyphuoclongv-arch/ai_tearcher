"""
Socratic Tutor Router - 苏格拉底式教学API
提供苏格拉底式追问教学的API接口
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session

from database import get_db
from services.socratic_tutor import (
    get_socratic_tutor,
    SocraticResponse,
    UnderstandingLevel,
    SessionStatus
)

router = APIRouter(prefix="/socratic", tags=["Socratic Teaching"])


# ==================== 请求/响应模型 ====================

class StartSessionRequest(BaseModel):
    """开始苏格拉底对话请求"""
    question: str = Field(..., description="学生的问题")
    user_id: Optional[int] = Field(None, description="用户ID")
    course_id: Optional[int] = Field(None, description="课程ID")
    max_questions: int = Field(5, description="最大追问次数", ge=1, le=10)


class StartSessionResponse(BaseModel):
    """开始对话响应"""
    session_id: str
    response: str
    follow_up_question: Optional[str]
    response_type: str
    should_continue: bool
    session_state: Optional[Dict[str, Any]]


class ProcessResponseRequest(BaseModel):
    """处理学生回答请求"""
    session_id: str = Field(..., description="会话ID")
    response: str = Field(..., description="学生的回答")


class SocraticResponseModel(BaseModel):
    """苏格拉底回复模型"""
    response: str
    response_type: str
    follow_up_question: Optional[str] = None
    hint: Optional[str] = None
    understanding_level: str
    should_continue: bool
    session_state: Optional[Dict[str, Any]] = None


class SessionStatusResponse(BaseModel):
    """会话状态响应"""
    session_id: str
    original_question: str
    target_concept: str
    understanding_level: str
    current_step: int
    max_questions: int
    status: str
    question_count: int
    hints_count: int


class RevealAnswerRequest(BaseModel):
    """揭示答案请求"""
    session_id: str = Field(..., description="会话ID")


# ==================== API端点 ====================

@router.post("/start", response_model=StartSessionResponse)
async def start_socratic_session(
    request: StartSessionRequest,
    db: Session = Depends(get_db)
):
    """
    开始苏格拉底式对话

    通过引导性问题帮助学生自己思考和理解问题，
    而不是直接给出答案。
    """
    try:
        tutor = get_socratic_tutor(db)
        response, session_id = await tutor.start_session(
            student_question=request.question,
            user_id=request.user_id,
            course_id=request.course_id,
            max_questions=request.max_questions
        )

        return StartSessionResponse(
            session_id=session_id,
            response=response.response,
            follow_up_question=response.follow_up_question,
            response_type=response.response_type,
            should_continue=response.should_continue,
            session_state=response.session_state
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"启动对话失败: {str(e)}")


@router.post("/respond", response_model=SocraticResponseModel)
async def process_student_response(
    request: ProcessResponseRequest,
    db: Session = Depends(get_db)
):
    """
    处理学生的回答

    根据学生的回答评估理解程度，决定下一步：
    - 继续追问
    - 给出提示
    - 确认理解
    - 揭示答案
    """
    try:
        tutor = get_socratic_tutor(db)
        response = await tutor.process_response(
            session_id=request.session_id,
            student_response=request.response
        )

        return SocraticResponseModel(
            response=response.response,
            response_type=response.response_type,
            follow_up_question=response.follow_up_question,
            hint=response.hint,
            understanding_level=response.understanding_level.value,
            should_continue=response.should_continue,
            session_state=response.session_state
        )

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"处理回答失败: {str(e)}")


@router.post("/reveal", response_model=SocraticResponseModel)
async def reveal_answer(
    request: RevealAnswerRequest,
    db: Session = Depends(get_db)
):
    """
    主动揭示答案

    当学生放弃或明确要求时，揭示完整答案。
    """
    try:
        tutor = get_socratic_tutor(db)
        response = await tutor.reveal_answer(request.session_id)

        return SocraticResponseModel(
            response=response.response,
            response_type=response.response_type,
            follow_up_question=response.follow_up_question,
            hint=response.hint,
            understanding_level=response.understanding_level.value,
            should_continue=response.should_continue,
            session_state=response.session_state
        )

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"揭示答案失败: {str(e)}")


@router.get("/session/{session_id}", response_model=SessionStatusResponse)
async def get_session_status(
    session_id: str,
    db: Session = Depends(get_db)
):
    """
    获取会话状态

    返回当前对话的状态信息，包括理解程度、追问次数等。
    """
    try:
        tutor = get_socratic_tutor(db)
        state = tutor.get_session(session_id)

        if not state:
            raise HTTPException(status_code=404, detail=f"会话不存在: {session_id}")

        return SessionStatusResponse(
            session_id=state.session_id,
            original_question=state.original_question,
            target_concept=state.target_concept,
            understanding_level=state.understanding_level.value,
            current_step=state.current_step,
            max_questions=state.max_questions,
            status=state.status.value,
            question_count=len(state.question_chain),
            hints_count=len(state.hints_given)
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取状态失败: {str(e)}")


@router.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "service": "socratic_tutor",
        "features": [
            "guided_questioning",
            "understanding_assessment",
            "adaptive_hints",
            "answer_reveal"
        ]
    }
