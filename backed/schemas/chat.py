from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime


class ChatRequest(BaseModel):
    question: str
    session_id: Optional[str] = None
    course_id: Optional[int] = None
    use_enhanced_rag: bool = True  # 是否使用增强RAG


class Citation(BaseModel):
    """引用信息"""
    doc_id: int
    source: str
    page: Optional[int] = None
    chunk_id: int
    snippet: str
    score: float
    section_title: Optional[str] = None


class ChatResponse(BaseModel):
    answer: str
    session_id: str
    citations: Optional[List[Citation]] = None  # 引用列表
    rag_used: bool = False
    trace: Optional[Dict[str, Any]] = None  # 追踪信息
    kb_references: Optional[List[dict]] = None  # 兼容旧版
    tokens_used: int = 0
    response_time: int = 0


class ChatHistoryResponse(BaseModel):
    id: int
    question: str
    answer: str
    session_id: Optional[str] = None
    course_id: Optional[int] = None
    create_time: datetime

    class Config:
        from_attributes = True


class KBDocumentCreate(BaseModel):
    title: str
    file_name: str
    file_url: str
    file_type: str
    file_size: int = 0
    category: Optional[str] = None
    course_id: Optional[int] = None
    description: Optional[str] = None


class KBDocumentResponse(BaseModel):
    id: int
    title: str
    file_name: str
    file_url: str
    file_type: str
    file_size: int
    category: Optional[str] = None
    vector_index: Optional[str] = None
    chunk_count: int
    status: int
    create_time: datetime

    class Config:
        from_attributes = True
