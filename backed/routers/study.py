"""
Study Router - 学习工作流API
支持：复习→出题→批改→诊断→推荐
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from database import get_db
from models import User
from utils.auth import get_current_user
from services.agent_workflow import (
    get_study_workflow,
    WorkflowContext,
    WorkflowState,
    workflow_manager
)

router = APIRouter(prefix="/study", tags=["学习工作流"])


# ==================== Schemas ====================

class StartStudyRequest(BaseModel):
    """开始学习请求"""
    course_id: int
    chapter_id: int


class StartStudyResponse(BaseModel):
    """开始学习响应"""
    trace_id: str
    state: str
    progress: dict
    keypoints: str
    quiz: List[dict]


class SubmitAnswersRequest(BaseModel):
    """提交答案请求"""
    trace_id: str
    answers: List[str]


class SubmitAnswersResponse(BaseModel):
    """提交答案响应"""
    trace_id: str
    grading_result: dict
    diagnosis: dict
    progress_update: dict
    recommendation: dict
    trace: dict


# ==================== Endpoints ====================

@router.post("/start", response_model=StartStudyResponse, summary="开始学习流程")
async def start_study(
    request: StartStudyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    开始学习流程

    流程：
    1. 获取学习进度
    2. 检索章节要点
    3. 生成个性化讲解
    4. 生成难度递进的测验题

    返回：要点讲解 + 测验题目
    """
    # 创建工作流上下文
    context = WorkflowContext(
        trace_id="",  # 会在init时生成
        user_id=current_user.id,
        course_id=request.course_id,
        chapter_id=request.chapter_id
    )

    # 运行工作流直到WAIT_ANSWERS状态
    workflow = get_study_workflow(db)
    context = await workflow.run(context)

    # 保存工作流状态
    workflow_manager.save(context)

    if context.state == WorkflowState.ERROR:
        raise HTTPException(status_code=500, detail=f"Workflow error: {context.error}")

    if context.state != WorkflowState.WAIT_ANSWERS:
        raise HTTPException(status_code=500, detail=f"Unexpected state: {context.state}")

    return StartStudyResponse(
        trace_id=context.trace_id,
        state=context.state.value,
        progress=context.progress or {},
        keypoints=context.keypoints or "",
        quiz=context.quiz or []
    )


@router.post("/submit", response_model=SubmitAnswersResponse, summary="提交答案")
async def submit_answers(
    request: SubmitAnswersRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    提交答案并完成学习流程

    流程：
    1. 批改答案
    2. 诊断薄弱点
    3. 更新学习进度
    4. 推荐下一步

    返回：批改结果 + 诊断报告 + 学习建议
    """
    # 加载工作流状态
    context = workflow_manager.load(request.trace_id)
    if not context:
        raise HTTPException(status_code=404, detail="Workflow not found or expired")

    # 验证用户
    if context.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Unauthorized")

    # 恢复工作流并提交答案
    workflow = get_study_workflow(db)
    context = workflow.resume_from_answers(context, request.answers)

    # 继续运行工作流直到完成
    context = await workflow.run(context)

    # 清理工作流状态
    workflow_manager.delete(request.trace_id)

    if context.state == WorkflowState.ERROR:
        raise HTTPException(status_code=500, detail=f"Workflow error: {context.error}")

    if context.state != WorkflowState.COMPLETED:
        raise HTTPException(status_code=500, detail=f"Unexpected state: {context.state}")

    return SubmitAnswersResponse(
        trace_id=context.trace_id,
        grading_result=context.grading_result or {},
        diagnosis=context.diagnosis or {},
        progress_update=context.progress or {},
        recommendation=context.recommendation or {},
        trace={
            "steps": context.steps,
            "total_time_ms": int((context.steps[-1]["timestamp"] - context.start_time) * 1000) if context.steps else 0
        }
    )


@router.get("/progress/{course_id}/{chapter_id}", summary="获取学习进度")
async def get_progress(
    course_id: int,
    chapter_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取指定章节的学习进度"""
    from models import LearningProgress

    progress = db.query(LearningProgress).filter(
        LearningProgress.user_id == current_user.id,
        LearningProgress.course_id == course_id,
        LearningProgress.chapter_id == chapter_id
    ).first()

    if not progress:
        return {
            "mastery_score": 0.0,
            "weak_concepts": [],
            "confidence": 0.5,
            "total_attempts": 0,
            "correct_attempts": 0,
            "last_practiced_at": None
        }

    return {
        "mastery_score": progress.mastery_score,
        "weak_concepts": progress.weak_concepts or [],
        "confidence": progress.confidence,
        "total_attempts": progress.total_attempts,
        "correct_attempts": progress.correct_attempts,
        "correct_rate": progress.correct_attempts / progress.total_attempts if progress.total_attempts > 0 else 0,
        "last_practiced_at": progress.last_practiced_at
    }


@router.get("/workflow/{trace_id}", summary="获取工作流状态")
async def get_workflow_status(
    trace_id: str,
    current_user: User = Depends(get_current_user)
):
    """获取工作流当前状态（用于调试）"""
    context = workflow_manager.load(trace_id)
    if not context:
        raise HTTPException(status_code=404, detail="Workflow not found")

    if context.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Unauthorized")

    return {
        "trace_id": context.trace_id,
        "state": context.state.value,
        "steps": context.steps,
        "has_quiz": bool(context.quiz),
        "has_answers": bool(context.user_answers)
    }
