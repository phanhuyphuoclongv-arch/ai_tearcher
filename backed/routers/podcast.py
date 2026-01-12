"""
播客API路由
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
from models import User
from routers.auth import get_current_user
from schemas.podcast import (
    GenerateFromChatRequest,
    GenerateFromAttemptRequest,
    GenerateFromBlogRequest,
    UpdatePodcastRequest,
    PodcastResponse,
    PodcastGenerationResponse,
    PodcastListResponse
)
from services.podcast_service import PodcastService
from config import settings

router = APIRouter(prefix="/podcast", tags=["播客"])


def check_podcast_feature_enabled():
    """检查播客功能是否启用"""
    if not getattr(settings, 'PODCAST_ENABLED', False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Podcast feature is not enabled"
        )


@router.post("/generate_from_chat", response_model=PodcastGenerationResponse)
async def generate_from_chat(
    request: GenerateFromChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """从聊天历史生成播客"""
    check_podcast_feature_enabled()

    try:
        podcast_service = PodcastService(db)
        episode = podcast_service.generate_from_chat(
            user_id=current_user.id,
            conversation_id=request.conversation_id,
            style=request.style,
            language=request.language,
            speed=request.speed
        )

        return PodcastGenerationResponse(
            episode=PodcastResponse.from_orm(episode),
            message="播客生成成功"
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate podcast: {str(e)}")


@router.post("/generate_from_attempt", response_model=PodcastGenerationResponse)
async def generate_from_attempt(
    request: GenerateFromAttemptRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """从答题记录生成播客"""
    check_podcast_feature_enabled()

    try:
        podcast_service = PodcastService(db)
        episode = podcast_service.generate_from_attempt(
            user_id=current_user.id,
            attempt_id=request.attempt_id,
            style=request.style,
            language=request.language,
            speed=request.speed
        )

        return PodcastGenerationResponse(
            episode=PodcastResponse.from_orm(episode),
            message="错题复习播客生成成功"
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate podcast: {str(e)}")


@router.post("/generate_from_blog", response_model=PodcastGenerationResponse)
async def generate_from_blog(
    request: GenerateFromBlogRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """从博客生成播客"""
    check_podcast_feature_enabled()

    try:
        podcast_service = PodcastService(db)
        episode = podcast_service.generate_from_blog(
            user_id=current_user.id,
            blog_id=request.blog_id,
            style=request.style,
            language=request.language,
            speed=request.speed
        )

        return PodcastGenerationResponse(
            episode=PodcastResponse.from_orm(episode),
            message="博客播客版生成成功"
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate podcast: {str(e)}")


@router.get("/{episode_id}", response_model=PodcastResponse)
async def get_episode(
    episode_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取播客详情"""
    check_podcast_feature_enabled()

    try:
        podcast_service = PodcastService(db)
        episode = podcast_service.get_episode(episode_id, current_user.id)
        return PodcastResponse.from_orm(episode)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.put("/{episode_id}", response_model=PodcastResponse)
async def update_episode(
    episode_id: int,
    request: UpdatePodcastRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """更新播客"""
    check_podcast_feature_enabled()

    try:
        podcast_service = PodcastService(db)
        episode = podcast_service.update_episode(
            episode_id=episode_id,
            user_id=current_user.id,
            title=request.title,
            script_md=request.script_md,
            voice=request.voice
        )
        return PodcastResponse.from_orm(episode)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/{episode_id}/ready", response_model=PodcastResponse)
async def mark_ready(
    episode_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """标记播客为可播放状态"""
    check_podcast_feature_enabled()

    try:
        podcast_service = PodcastService(db)
        episode = podcast_service.mark_ready(episode_id, current_user.id)
        return PodcastResponse.from_orm(episode)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/", response_model=PodcastListResponse)
async def list_episodes(
    status: str = None,
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取播客列表"""
    check_podcast_feature_enabled()

    podcast_service = PodcastService(db)
    episodes = podcast_service.list_episodes(
        user_id=current_user.id,
        status=status,
        limit=limit
    )

    return PodcastListResponse(
        total=len(episodes),
        episodes=[PodcastResponse.from_orm(ep) for ep in episodes]
    )
