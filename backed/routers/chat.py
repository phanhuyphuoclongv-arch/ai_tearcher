from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import uuid
import time
import json
from dataclasses import asdict
from database import get_db
from models import User, ChatHistory
from schemas.chat import ChatRequest, ChatResponse, ChatHistoryResponse, Citation
from utils.auth import get_current_user
from services.ai_service import ai_service
from services.enhanced_rag_service import get_enhanced_rag_service
from config import settings

router = APIRouter(prefix="/chat", tags=["AI对话"])


@router.post("/", response_model=ChatResponse, summary="AI对话")
async def chat(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    AI对话接口（增强版）
    - question: 用户问题
    - session_id: 会话ID(可选,用于关联对话历史)
    - course_id: 课程ID(可选,用于课程相关问答)
    - use_enhanced_rag: 是否使用增强RAG（默认True）
    """
    start_time = time.time()

    # 生成或使用会话ID
    session_id = request.session_id or str(uuid.uuid4())

    # Feature flag: 是否启用增强RAG
    use_enhanced = request.use_enhanced_rag and getattr(settings, 'ENABLE_ENHANCED_RAG', True)

    if use_enhanced:
        # 使用增强RAG服务
        rag_service = get_enhanced_rag_service(db)
        result = await rag_service.query(
            question=request.question,
            course_id=request.course_id,
            use_rerank=True,
            top_k=5
        )

        answer = result.answer
        # 保留dataclass citations用于数据库序列化
        dataclass_citations = result.citations
        # 转换为Pydantic citations用于API响应
        citations = [
            Citation(
                doc_id=c.doc_id,
                source=c.source,
                page=c.page,
                chunk_id=c.chunk_id,
                snippet=c.snippet,
                score=c.score,
                section_title=c.section_title
            )
            for c in result.citations
        ]
        rag_used = result.rag_used
        trace = result.trace
        tokens_used = trace.get("tokens_used", 0)

    else:
        # 降级：使用原有RAG服务
        collection_name = f"course_{request.course_id}" if request.course_id else "default"
        answer, references, tokens_used = await ai_service.chat_with_rag_async(
            question=request.question,
            collection_name=collection_name
        )
        dataclass_citations = None
        citations = None
        rag_used = bool(references)
        trace = None

    # 计算响应时间
    response_time = int((time.time() - start_time) * 1000)

    # 保存对话记录
    # TODO: 暂时跳过citations保存，先验证API返回功能
    # 序列化citations为JSON字符串 - 使用dataclass citations
    kb_references_json = None
    # if dataclass_citations:
    #     # 使用asdict将dataclass对象转换为dict
    #     citations_list = [asdict(c) for c in dataclass_citations]
    #     kb_references_json = json.dumps(citations_list, ensure_ascii=False)

    chat_history = ChatHistory(
        user_id=current_user.id,
        session_id=session_id,
        question=request.question,
        answer=answer,
        course_id=request.course_id,
        kb_references=None,  # 暂时设为None，避免序列化问题
        tokens_used=tokens_used,
        response_time=response_time
    )
    db.add(chat_history)
    db.commit()

    return ChatResponse(
        answer=answer,
        session_id=session_id,
        citations=citations,
        rag_used=rag_used,
        trace=trace,
        tokens_used=tokens_used,
        response_time=response_time
    )


@router.get("/history", response_model=list[ChatHistoryResponse], summary="获取对话历史")
async def get_chat_history(
    session_id: str = None,
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取对话历史
    - session_id: 会话ID(可选,不传则返回所有对话)
    - limit: 返回数量限制
    """
    query = db.query(ChatHistory).filter(ChatHistory.user_id == current_user.id)
    
    if session_id:
        query = query.filter(ChatHistory.session_id == session_id)
    
    history = query.order_by(ChatHistory.create_time.desc()).limit(limit).all()
    
    return history


@router.delete("/history/{chat_id}", summary="删除对话记录")
async def delete_chat_history(
    chat_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """删除指定的对话记录"""
    chat = db.query(ChatHistory).filter(
        ChatHistory.id == chat_id,
        ChatHistory.user_id == current_user.id
    ).first()
    
    if not chat:
        raise HTTPException(status_code=404, detail="对话记录不存在")
    
    db.delete(chat)
    db.commit()
    
    return {"message": "删除成功"}
