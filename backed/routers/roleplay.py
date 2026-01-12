"""
Roleplay Learning API Router
角色扮演学习相关的API路由
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import User
from schemas.roleplay import (
    StartRoleplayRequest,
    TurnRequest,
    EndRoleplayRequest,
    StartRoleplayResponse,
    TurnRoleplayResponse,
    EndRoleplayResponse,
    SessionResponse,
    CitationSchema,
    RubricSchema
)
from services.roleplay_service import RoleplayService
from utils.auth import get_current_user
from config import settings


router = APIRouter(prefix="/roleplay", tags=["角色扮演学习"])


def check_roleplay_feature_enabled():
    """检查角色扮演功能是否启用"""
    if not getattr(settings, 'ROLEPLAY_ENABLED', True):
        raise HTTPException(status_code=403, detail="角色扮演功能未启用")


@router.post("/start", response_model=StartRoleplayResponse, summary="开始角色扮演会话")
async def start_roleplay(
    request: StartRoleplayRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    开始角色扮演会话

    - **mode**: 模式 (teacher_followup=追问模式, defense=答辩模拟)
    - **topic**: 主题/话题
    - **course_id**: 课程ID（可选）
    - **chapter_id**: 章节ID（可选）
    - **max_rounds**: 最大轮次（默认4）

    返回会话信息、AI首轮消息和引用列表
    """
    check_roleplay_feature_enabled()

    try:
        roleplay_service = RoleplayService(db)
        session, assistant_message, citations, trace_id = roleplay_service.start_session(
            user_id=current_user.id,
            mode=request.mode,
            topic=request.topic,
            course_id=request.course_id,
            chapter_id=request.chapter_id,
            max_rounds=request.max_rounds
        )

        # 转换为响应模型
        citation_schemas = [
            CitationSchema(
                doc_id=c.doc_id,
                source=c.source,
                page=c.page,
                chunk_id=c.chunk_id,
                snippet=c.snippet,
                score=c.score,
                section_title=c.section_title
            )
            for c in citations
        ]

        return StartRoleplayResponse(
            session=SessionResponse.model_validate(session),
            assistant_message=assistant_message,
            citations=citation_schemas,
            trace_id=trace_id,
            message="角色扮演会话已开始"
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"会话启动失败: {str(e)}")


@router.post("/turn", response_model=TurnRoleplayResponse, summary="处理对话轮次")
async def process_turn(
    request: TurnRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    处理对话轮次

    - **session_id**: 会话ID
    - **user_message**: 用户消息

    返回AI回复、引用列表、评分（答辩模式）和会话状态
    """
    check_roleplay_feature_enabled()

    try:
        roleplay_service = RoleplayService(db)
        assistant_message, citations, rubric, trace_id, is_done = roleplay_service.process_turn(
            session_id=request.session_id,
            user_message=request.user_message
        )

        # 转换为响应模型
        citation_schemas = [
            CitationSchema(
                doc_id=c.doc_id,
                source=c.source,
                page=c.page,
                chunk_id=c.chunk_id,
                snippet=c.snippet,
                score=c.score,
                section_title=c.section_title
            )
            for c in citations
        ]

        # 转换评分模型（如果有）
        rubric_schema = None
        if rubric:
            rubric_schema = RubricSchema(
                logic=rubric.get("logic", 0),
                evidence=rubric.get("evidence", 0),
                tech_depth=rubric.get("tech_depth", 0),
                clarity=rubric.get("clarity", 0),
                total=rubric.get("total", 0),
                feedback=rubric.get("feedback", "")
            )

        # 获取会话信息
        from models import RoleplaySession
        session = db.query(RoleplaySession).filter(
            RoleplaySession.session_id == request.session_id
        ).first()

        return TurnRoleplayResponse(
            session_id=request.session_id,
            round_index=session.round_index,
            max_rounds=session.max_rounds,
            is_done=is_done,
            assistant_message=assistant_message,
            citations=citation_schemas,
            rubric=rubric_schema,
            trace_id=trace_id
        )

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"对话处理失败: {str(e)}")


@router.post("/end", response_model=EndRoleplayResponse, summary="结束角色扮演会话")
async def end_roleplay(
    request: EndRoleplayRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    结束角色扮演会话

    - **session_id**: 会话ID

    返回会话总结和最终评分（答辩模式）
    """
    check_roleplay_feature_enabled()

    try:
        roleplay_service = RoleplayService(db)
        summary, final_rubric = roleplay_service.end_session(
            session_id=request.session_id
        )

        # 转换最终评分模型（如果有）
        final_rubric_schema = None
        if final_rubric:
            final_rubric_schema = RubricSchema(
                logic=final_rubric.get("logic", 0),
                evidence=final_rubric.get("evidence", 0),
                tech_depth=final_rubric.get("tech_depth", 0),
                clarity=final_rubric.get("clarity", 0),
                total=final_rubric.get("total", 0),
                feedback=final_rubric.get("feedback", "")
            )

        # 获取会话信息
        from models import RoleplaySession
        session = db.query(RoleplaySession).filter(
            RoleplaySession.session_id == request.session_id
        ).first()

        return EndRoleplayResponse(
            session_id=request.session_id,
            total_rounds=session.round_index,
            summary=summary,
            final_rubric=final_rubric_schema,
            message="角色扮演会话已结束"
        )

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"会话结束失败: {str(e)}")
