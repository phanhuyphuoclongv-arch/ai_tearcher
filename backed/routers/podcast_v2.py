"""
播客API路由 V2 - 增强版
支持多音色、双主持人、音频生成、模板选择
"""
import os
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from database import get_db
from models import User, PodcastEpisode
from routers.auth import get_current_user
from schemas.podcast_v2 import (
    GeneratePodcastRequest,
    GenerateFromChatRequest,
    GenerateFromBlogRequest,
    GenerateFromAttemptRequest,
    GenerateFromTextRequest,
    RegenerateAudioRequest,
    UpdatePodcastRequest,
    PodcastResponse,
    PodcastGenerationResponse,
    PodcastListResponse,
    VoiceListResponse,
    TemplateListResponse,
    VoiceInfo,
    TemplateInfo,
    PodcastMeta
)
from services.podcast_service_v2 import PodcastServiceV2
from services.tts_service import TTSService, VOICE_PROFILES, PODCAST_TEMPLATES
from config import settings
from pathlib import Path

router = APIRouter(prefix="/podcast-v2", tags=["播客V2"])

# 音频文件目录
AUDIO_DIR = Path(__file__).parent.parent / "static" / "audio"


def check_podcast_feature_enabled():
    """检查播客功能是否启用"""
    if not getattr(settings, 'PODCAST_ENABLED', True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Podcast feature is not enabled"
        )


# ==================== 配置接口 ====================

@router.get("/voices", response_model=VoiceListResponse)
async def get_voices(
    language: str = None,
    current_user: User = Depends(get_current_user)
):
    """获取可用音色列表"""
    tts_service = TTSService()
    voices = tts_service.get_available_voices(language)
    return VoiceListResponse(
        voices=[VoiceInfo(**v) for v in voices],
        total=len(voices)
    )


@router.get("/templates", response_model=TemplateListResponse)
async def get_templates(
    current_user: User = Depends(get_current_user)
):
    """获取播客模板列表"""
    templates = {
        k: TemplateInfo(**v) for k, v in PODCAST_TEMPLATES.items()
    }
    return TemplateListResponse(templates=templates)


# ==================== 播客生成接口 ====================

@router.post("/generate", response_model=PodcastGenerationResponse)
async def generate_podcast(
    request: GeneratePodcastRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """统一播客生成接口"""
    check_podcast_feature_enabled()

    try:
        podcast_service = PodcastServiceV2(db)
        episode = await podcast_service.generate_podcast(
            user_id=current_user.id,
            source_type=request.source_type,
            source_id=request.source_id,
            template=request.template,
            voice_host=request.voice_host,
            voice_guest=request.voice_guest,
            language=request.language,
            speed=request.speed,
            generate_audio=request.generate_audio
        )

        # 构建响应
        meta = getattr(episode, 'meta', None)
        audio_url = meta.get('audio_url') if meta else None

        return PodcastGenerationResponse(
            episode=_build_podcast_response(episode, meta),
            message="播客生成成功",
            audio_url=audio_url
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成失败: {str(e)}")


@router.post("/generate_from_chat", response_model=PodcastGenerationResponse)
async def generate_from_chat(
    request: GenerateFromChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """从聊天历史生成播客"""
    check_podcast_feature_enabled()

    try:
        podcast_service = PodcastServiceV2(db)
        episode = await podcast_service.generate_podcast(
            user_id=current_user.id,
            source_type="chat",
            source_id=request.conversation_id,
            template=request.template,
            voice_host=request.voice_host,
            voice_guest=request.voice_guest,
            language=request.language,
            speed=request.speed,
            generate_audio=request.generate_audio
        )

        meta = getattr(episode, 'meta', None)
        return PodcastGenerationResponse(
            episode=_build_podcast_response(episode, meta),
            message="播客生成成功",
            audio_url=meta.get('audio_url') if meta else None
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成失败: {str(e)}")


@router.post("/generate_from_blog", response_model=PodcastGenerationResponse)
async def generate_from_blog(
    request: GenerateFromBlogRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """从博客生成播客"""
    check_podcast_feature_enabled()

    try:
        podcast_service = PodcastServiceV2(db)
        episode = await podcast_service.generate_podcast(
            user_id=current_user.id,
            source_type="blog",
            source_id=str(request.blog_id),
            template=request.template,
            voice_host=request.voice_host,
            voice_guest=request.voice_guest,
            language=request.language,
            speed=request.speed,
            generate_audio=request.generate_audio
        )

        meta = getattr(episode, 'meta', None)
        return PodcastGenerationResponse(
            episode=_build_podcast_response(episode, meta),
            message="博客播客版生成成功",
            audio_url=meta.get('audio_url') if meta else None
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成失败: {str(e)}")


@router.post("/generate_from_attempt", response_model=PodcastGenerationResponse)
async def generate_from_attempt(
    request: GenerateFromAttemptRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """从答题记录生成播客"""
    check_podcast_feature_enabled()

    try:
        podcast_service = PodcastServiceV2(db)
        episode = await podcast_service.generate_podcast(
            user_id=current_user.id,
            source_type="attempt",
            source_id=str(request.attempt_id),
            template=request.template,
            voice_host=request.voice_host,
            voice_guest=request.voice_guest,
            language=request.language,
            speed=request.speed,
            generate_audio=request.generate_audio
        )

        meta = getattr(episode, 'meta', None)
        return PodcastGenerationResponse(
            episode=_build_podcast_response(episode, meta),
            message="错题复习播客生成成功",
            audio_url=meta.get('audio_url') if meta else None
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成失败: {str(e)}")


@router.post("/generate_from_text", response_model=PodcastGenerationResponse)
async def generate_from_text(
    request: GenerateFromTextRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """从自定义文本生成播客"""
    check_podcast_feature_enabled()

    try:
        podcast_service = PodcastServiceV2(db)
        episode = await podcast_service.generate_podcast(
            user_id=current_user.id,
            source_type="custom",
            source_id=request.content,
            template=request.template,
            voice_host=request.voice_host,
            voice_guest=request.voice_guest,
            language=request.language,
            speed=request.speed,
            generate_audio=request.generate_audio
        )

        meta = getattr(episode, 'meta', None)
        return PodcastGenerationResponse(
            episode=_build_podcast_response(episode, meta),
            message="自定义播客生成成功",
            audio_url=meta.get('audio_url') if meta else None
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成失败: {str(e)}")


# ==================== 播客管理接口 ====================

@router.get("/", response_model=PodcastListResponse)
async def list_episodes(
    status: str = None,
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取播客列表"""
    check_podcast_feature_enabled()

    query = db.query(PodcastEpisode).filter(
        PodcastEpisode.user_id == current_user.id
    )

    if status:
        query = query.filter(PodcastEpisode.status == status)

    episodes = query.order_by(
        PodcastEpisode.create_time.desc()
    ).limit(limit).all()

    return PodcastListResponse(
        total=len(episodes),
        episodes=[_build_podcast_response(ep) for ep in episodes]
    )


@router.get("/{episode_id}", response_model=PodcastResponse)
async def get_episode(
    episode_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取播客详情"""
    check_podcast_feature_enabled()

    episode = db.query(PodcastEpisode).filter(
        PodcastEpisode.id == episode_id,
        PodcastEpisode.user_id == current_user.id
    ).first()

    if not episode:
        raise HTTPException(status_code=404, detail="播客不存在")

    return _build_podcast_response(episode)


@router.put("/{episode_id}", response_model=PodcastResponse)
async def update_episode(
    episode_id: int,
    request: UpdatePodcastRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """更新播客"""
    check_podcast_feature_enabled()

    episode = db.query(PodcastEpisode).filter(
        PodcastEpisode.id == episode_id,
        PodcastEpisode.user_id == current_user.id
    ).first()

    if not episode:
        raise HTTPException(status_code=404, detail="播客不存在")

    if request.title:
        episode.title = request.title
    if request.script_md:
        episode.script_md = request.script_md
        # 重新生成纯文本
        import re
        text = re.sub(r'#+\s+', '', request.script_md)
        text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
        text = re.sub(r'\*(.+?)\*', r'\1', text)
        episode.script_plain = text.strip()

    db.commit()
    db.refresh(episode)

    return _build_podcast_response(episode)


@router.post("/{episode_id}/ready", response_model=PodcastResponse)
async def mark_ready(
    episode_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """标记播客为可播放状态"""
    check_podcast_feature_enabled()

    episode = db.query(PodcastEpisode).filter(
        PodcastEpisode.id == episode_id,
        PodcastEpisode.user_id == current_user.id
    ).first()

    if not episode:
        raise HTTPException(status_code=404, detail="播客不存在")

    episode.status = 'ready'
    db.commit()
    db.refresh(episode)

    return _build_podcast_response(episode)


@router.delete("/{episode_id}")
async def delete_episode(
    episode_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """删除播客"""
    check_podcast_feature_enabled()

    episode = db.query(PodcastEpisode).filter(
        PodcastEpisode.id == episode_id,
        PodcastEpisode.user_id == current_user.id
    ).first()

    if not episode:
        raise HTTPException(status_code=404, detail="播客不存在")

    db.delete(episode)
    db.commit()

    return {"message": "删除成功"}


# ==================== 辅助函数 ====================

def _build_podcast_response(episode: PodcastEpisode, meta: dict = None) -> PodcastResponse:
    """构建播客响应"""
    # 优先使用传入的meta，否则从数据库读取meta_json
    meta_data = meta or getattr(episode, 'meta_json', None)

    podcast_meta = None
    if meta_data:
        podcast_meta = PodcastMeta(
            template=meta_data.get('template'),
            voice_host=meta_data.get('voice_host'),
            voice_guest=meta_data.get('voice_guest'),
            audio_url=meta_data.get('audio_url'),
            is_dialogue=meta_data.get('is_dialogue', False),
            language=meta_data.get('language', 'zh'),
            speed=meta_data.get('speed', 'normal')
        )

    return PodcastResponse(
        id=episode.id,
        user_id=episode.user_id,
        source_type=episode.source_type,
        source_ref_id=episode.source_ref_id,
        title=episode.title,
        script_md=episode.script_md,
        script_plain=episode.script_plain,
        duration_est_sec=episode.duration_est_sec,
        voice=episode.voice,
        status=episode.status,
        create_time=episode.create_time,
        update_time=episode.update_time,
        meta=podcast_meta
    )
