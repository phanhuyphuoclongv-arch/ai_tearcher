"""
Pydantic schemas for podcast feature V2
支持多音色、双主持人、音频生成
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class PodcastTemplate(str, Enum):
    """播客模板类型"""
    LECTURE = "lecture"      # 讲解式
    DIALOGUE = "dialogue"    # 对话式
    INTERVIEW = "interview"  # 访谈式
    REVIEW = "review"        # 复习式
    STORY = "story"          # 故事式


class PodcastSourceType(str, Enum):
    """播客来源类型"""
    CHAT = "chat"
    BLOG = "blog"
    ATTEMPT = "attempt"
    CUSTOM = "custom"


class VoiceInfo(BaseModel):
    """音色信息"""
    id: str
    name: str
    engine: str
    language: str
    gender: str
    style: str
    description: str


class TemplateInfo(BaseModel):
    """模板信息"""
    name: str
    description: str
    hosts: int
    structure: List[str]


class AudioSegment(BaseModel):
    """音频片段"""
    index: int
    speaker: str
    audio_url: str
    duration: int


# ==================== 请求模型 ====================

class GeneratePodcastRequest(BaseModel):
    """生成播客请求 - 统一入口"""
    source_type: str = Field(..., description="来源类型: chat/blog/attempt/custom")
    source_id: str = Field(..., description="来源ID或自定义内容")
    template: str = Field(default="lecture", description="播客模板")
    voice_host: str = Field(default="zh_xiaoxiao", description="主持人音色ID")
    voice_guest: Optional[str] = Field(None, description="嘉宾音色ID（双人模式）")
    language: str = Field(default="zh", description="语言: zh/en")
    speed: str = Field(default="normal", description="语速: slow/normal/fast")
    generate_audio: bool = Field(default=True, description="是否生成音频文件")


class GenerateFromChatRequest(BaseModel):
    """从聊天历史生成播客请求"""
    conversation_id: str = Field(..., description="对话会话ID")
    template: str = Field(default="lecture", description="播客模板")
    voice_host: str = Field(default="zh_xiaoxiao", description="主持人音色")
    voice_guest: Optional[str] = Field(None, description="嘉宾音色")
    language: str = Field(default="zh", description="语言")
    speed: str = Field(default="normal", description="语速")
    generate_audio: bool = Field(default=True, description="是否生成音频")


class GenerateFromBlogRequest(BaseModel):
    """从博客生成播客请求"""
    blog_id: int = Field(..., description="博客ID")
    template: str = Field(default="lecture", description="播客模板")
    voice_host: str = Field(default="zh_xiaoxiao", description="主持人音色")
    voice_guest: Optional[str] = Field(None, description="嘉宾音色")
    language: str = Field(default="zh", description="语言")
    speed: str = Field(default="normal", description="语速")
    generate_audio: bool = Field(default=True, description="是否生成音频")


class GenerateFromAttemptRequest(BaseModel):
    """从答题记录生成播客请求"""
    attempt_id: int = Field(..., description="答题记录ID")
    template: str = Field(default="review", description="播客模板")
    voice_host: str = Field(default="zh_xiaoxiao", description="主持人音色")
    voice_guest: Optional[str] = Field(None, description="嘉宾音色")
    language: str = Field(default="zh", description="语言")
    speed: str = Field(default="normal", description="语速")
    generate_audio: bool = Field(default=True, description="是否生成音频")


class GenerateFromTextRequest(BaseModel):
    """从自定义文本生成播客请求"""
    content: str = Field(..., description="自定义内容文本")
    title: Optional[str] = Field(None, description="播客标题")
    template: str = Field(default="lecture", description="播客模板")
    voice_host: str = Field(default="zh_xiaoxiao", description="主持人音色")
    voice_guest: Optional[str] = Field(None, description="嘉宾音色")
    language: str = Field(default="zh", description="语言")
    speed: str = Field(default="normal", description="语速")
    generate_audio: bool = Field(default=True, description="是否生成音频")


class RegenerateAudioRequest(BaseModel):
    """重新生成音频请求"""
    voice_host: str = Field(..., description="主持人音色")
    voice_guest: Optional[str] = Field(None, description="嘉宾音色")
    speed: str = Field(default="normal", description="语速")


class UpdatePodcastRequest(BaseModel):
    """更新播客请求"""
    title: Optional[str] = Field(None, description="标题")
    script_md: Optional[str] = Field(None, description="播客稿Markdown")


# ==================== 响应模型 ====================

class PodcastMeta(BaseModel):
    """播客元数据"""
    template: Optional[str] = None
    voice_host: Optional[str] = None
    voice_guest: Optional[str] = None
    audio_url: Optional[str] = None
    audio_segments: Optional[List[AudioSegment]] = None
    is_dialogue: bool = False
    language: str = "zh"
    speed: str = "normal"


class PodcastResponse(BaseModel):
    """播客响应"""
    id: int
    user_id: int
    source_type: str
    source_ref_id: Optional[str]
    title: str
    script_md: str
    script_plain: str
    duration_est_sec: int
    voice: Optional[str]
    status: str
    create_time: datetime
    update_time: datetime
    meta: Optional[PodcastMeta] = None

    class Config:
        from_attributes = True


class PodcastGenerationResponse(BaseModel):
    """播客生成响应"""
    episode: PodcastResponse
    message: str
    audio_url: Optional[str] = None


class PodcastListResponse(BaseModel):
    """播客列表响应"""
    total: int
    episodes: List[PodcastResponse]


class VoiceListResponse(BaseModel):
    """音色列表响应"""
    voices: List[VoiceInfo]
    total: int


class TemplateListResponse(BaseModel):
    """模板列表响应"""
    templates: Dict[str, TemplateInfo]
