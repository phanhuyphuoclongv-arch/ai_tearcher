"""
Roleplay Learning Schemas
角色扮演学习相关的Pydantic模型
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


class RubricSchema(BaseModel):
    """评分标准 (答辩模式)"""
    logic: int = Field(..., ge=0, le=5, description="逻辑性 0-5分")
    evidence: int = Field(..., ge=0, le=5, description="证据支持 0-5分")
    tech_depth: int = Field(..., ge=0, le=5, description="技术深度 0-5分")
    clarity: int = Field(..., ge=0, le=5, description="表达清晰度 0-5分")
    total: int = Field(..., ge=0, le=20, description="总分 0-20分")
    feedback: str = Field(..., description="评分反馈")


class StartRoleplayRequest(BaseModel):
    """开始角色扮演会话的请求"""
    mode: str = Field(..., description="模式: teacher_followup(追问) 或 defense(答辩)")
    topic: str = Field(..., description="主题/话题")
    course_id: Optional[int] = Field(None, description="课程ID")
    chapter_id: Optional[int] = Field(None, description="章节ID")
    max_rounds: int = Field(default=4, ge=1, le=10, description="最大轮次")


class TurnRequest(BaseModel):
    """对话轮次请求"""
    session_id: str = Field(..., description="会话ID")
    user_message: str = Field(..., description="用户消息")


class EndRoleplayRequest(BaseModel):
    """结束角色扮演会话的请求"""
    session_id: str = Field(..., description="会话ID")


class TurnResponse(BaseModel):
    """对话轮次响应"""
    role: str = Field(..., description="角色: user 或 assistant")
    content: str = Field(..., description="内容")
    citations: List[CitationSchema] = Field(default_factory=list, description="引用来源")
    rubric: Optional[RubricSchema] = Field(None, description="评分 (仅答辩模式)")
    trace_id: str = Field(..., description="追踪ID")
    create_time: datetime


class SessionResponse(BaseModel):
    """会话响应"""
    session_id: str
    user_id: int
    mode: str
    topic: str
    course_id: Optional[int] = None
    chapter_id: Optional[int] = None
    round_index: int
    max_rounds: int
    is_done: bool
    create_time: datetime
    update_time: datetime

    class Config:
        from_attributes = True


class StartRoleplayResponse(BaseModel):
    """开始角色扮演响应"""
    session: SessionResponse
    assistant_message: str = Field(..., description="AI首轮消息")
    citations: List[CitationSchema] = Field(default_factory=list, description="引用来源")
    trace_id: str = Field(..., description="追踪ID")
    message: str = "角色扮演会话已开始"


class TurnRoleplayResponse(BaseModel):
    """对话轮次响应"""
    session_id: str
    round_index: int
    max_rounds: int
    is_done: bool
    assistant_message: str = Field(..., description="AI回复消息")
    citations: List[CitationSchema] = Field(default_factory=list, description="引用来源")
    rubric: Optional[RubricSchema] = Field(None, description="评分 (仅答辩模式)")
    trace_id: str = Field(..., description="追踪ID")


class EndRoleplayResponse(BaseModel):
    """结束角色扮演响应"""
    session_id: str
    total_rounds: int
    summary: str = Field(..., description="会话总结")
    final_rubric: Optional[RubricSchema] = Field(None, description="最终评分 (仅答辩模式)")
    message: str = "角色扮演会话已结束"


class SessionHistoryResponse(BaseModel):
    """会话历史响应"""
    session: SessionResponse
    turns: List[TurnResponse]
