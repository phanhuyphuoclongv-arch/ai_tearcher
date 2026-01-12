"""
Pydantic schemas for podcast feature
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class GenerateFromChatRequest(BaseModel):
    """从聊天历史生成播客请求"""
    conversation_id: str = Field(..., description="对话会话ID")
    style: str = Field(default="lecture", description="播客风格: lecture(讲解式) | review(复习式)")
    language: str = Field(default="zh", description="语言: zh | en")
    speed: str = Field(default="normal", description="语速: slow | normal | fast")


class GenerateFromAttemptRequest(BaseModel):
    """从答题记录生成播客请求"""
    attempt_id: int = Field(..., description="答题记录ID")
    style: str = Field(default="review", description="播客风格")
    language: str = Field(default="zh", description="语言")
    speed: str = Field(default="normal", description="语速")


class GenerateFromBlogRequest(BaseModel):
    """从博客生成播客请求"""
    blog_id: int = Field(..., description="博客ID")
    style: str = Field(default="lecture", description="播客风格")
    language: str = Field(default="zh", description="语言")
    speed: str = Field(default="normal", description="语速")


class UpdatePodcastRequest(BaseModel):
    """更新播客请求"""
    title: Optional[str] = Field(None, description="标题")
    script_md: Optional[str] = Field(None, description="播客稿Markdown")
    voice: Optional[str] = Field(None, description="语音选择")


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

    class Config:
        from_attributes = True


class PodcastGenerationResponse(BaseModel):
    """播客生成响应"""
    episode: PodcastResponse
    message: str


class PodcastListResponse(BaseModel):
    """播客列表响应"""
    total: int
    episodes: List[PodcastResponse]
