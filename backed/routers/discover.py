"""
Discover Sources API Router
资料发现相关的API路由
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional, List

from database import get_db
from models import User
from services.discover_service import DiscoverService
from utils.auth import get_current_user
from config import settings


router = APIRouter(prefix="/discover", tags=["资料发现"])


def check_discover_feature_enabled():
    """检查资料发现功能是否启用"""
    if not getattr(settings, 'DISCOVER_ENABLED', True):
        raise HTTPException(status_code=403, detail="资料发现功能未启用")


@router.get("", summary="发现推荐资料")
async def discover_sources(
    query: str = Query(..., description="查询文本"),
    course_id: Optional[int] = Query(None, description="课程ID"),
    chapter_id: Optional[int] = Query(None, description="章节ID"),
    top_k: int = Query(8, ge=1, le=20, description="返回数量"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    发现推荐资料

    - **query**: 查询文本（必填）
    - **course_id**: 课程ID（可选，用于限定范围）
    - **chapter_id**: 章节ID（可选，用于限定范围）
    - **top_k**: 返回数量（默认8，最多20）

    返回：
    - **recommended**: 推荐资料列表（带推荐理由）
    - **related_concepts**: 相关概念列表
    - **next_actions**: 下一步行动建议
    - **trace_id**: 追踪ID
    """
    check_discover_feature_enabled()

    try:
        discover_service = DiscoverService(db)
        recommended, concepts, actions, trace_id = discover_service.discover_sources(
            query=query,
            course_id=course_id,
            chapter_id=chapter_id,
            top_k=top_k
        )

        return {
            "recommended": recommended,
            "related_concepts": concepts,
            "next_actions": actions,
            "trace_id": trace_id,
            "message": "资料推荐成功"
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"资料发现失败: {str(e)}")
