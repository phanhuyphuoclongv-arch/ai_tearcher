"""
Blog Generation Schemas
博客生成相关的Pydantic模型
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class CitationSchema(BaseModel):
    """引用信息"""
    doc_id: int
    source: str
    page: Optional[int] = None
    chunk_id: int
    snippet: str
    score: float
    section_title: Optional[str] = None


class GenerateFromChatRequest(BaseModel):
    """从聊天历史生成博客的请求"""
    conversation_id: str = Field(..., description="对话会话ID")
    blog_type: str = Field(default="study_notes", description="博客类型: study_notes")
    length: str = Field(default="medium", description="长度: short/medium/long")
    style: str = Field(default="formal", description="风格: formal/casual")
    language: str = Field(default="zh", description="语言: zh/en")


class GenerateFromAttemptRequest(BaseModel):
    """从答题记录生成博客的请求"""
    attempt_ids: List[int] = Field(..., description="答题记录ID列表")
    blog_type: str = Field(default="wrong_answer_review", description="博客类型: wrong_answer_review")
    length: str = Field(default="medium", description="长度: short/medium/long")
    style: str = Field(default="formal", description="风格: formal/casual")
    language: str = Field(default="zh", description="语言: zh/en")


class UpdateBlogRequest(BaseModel):
    """更新博客的请求"""
    title: Optional[str] = Field(None, description="标题")
    content_md: Optional[str] = Field(None, description="Markdown内容")


class BlogResponse(BaseModel):
    """博客响应"""
    id: int
    user_id: int
    conversation_id: Optional[str] = None
    source_type: str
    source_ref_id: Optional[int] = None
    blog_type: str
    title: str
    status: str
    content_md: str
    citations_json: Optional[List[Dict[str, Any]]] = None
    trace_id: Optional[str] = None
    generation_params: Optional[Dict[str, Any]] = None
    published_at: Optional[datetime] = None
    create_time: datetime
    update_time: datetime

    class Config:
        from_attributes = True


class BlogListResponse(BaseModel):
    """博客列表响应"""
    total: int
    blogs: List[BlogResponse]


class BlogGenerationResponse(BaseModel):
    """博客生成响应"""
    blog: BlogResponse
    citations: List[CitationSchema]
    message: str = "博客生成成功"


class PublishToPlatformRequest(BaseModel):
    """发布到平台的请求"""
    blog_id: int = Field(..., description="博客ID")
    title: str = Field(..., description="博客标题")
    content: str = Field(..., description="博客内容(Markdown)")
    tags: List[str] = Field(default=[], description="标签列表")
    config: Dict[str, Any] = Field(..., description="平台配置信息")
