from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Body
from sqlalchemy.orm import Session
import uuid
import time
import json
import base64
from typing import List, Optional, Dict, Any
from dataclasses import asdict
from pydantic import BaseModel
from database import get_db
from models import User, ChatHistory
from schemas.chat import ChatRequest, ChatResponse, ChatHistoryResponse, Citation
from utils.auth import get_current_user
from services.ai_service import ai_service
from services.enhanced_rag_service import get_enhanced_rag_service
from services.smart_chat_service import get_smart_chat_service
from config import settings

router = APIRouter(prefix="/chat", tags=["AI对话"])


# ==================== 智能对话请求模型 ====================

class SmartChatRequest(BaseModel):
    """智能对话请求"""
    question: str
    depth: Optional[str] = None  # brief/standard/deep
    enable_rag: bool = True
    enable_review: bool = True
    course_id: Optional[int] = None
    session_id: Optional[str] = None


class UserProfileUpdateRequest(BaseModel):
    """用户画像更新请求"""
    level: Optional[str] = None  # beginner/intermediate/advanced
    purpose: Optional[str] = None  # learning/exam/interview/defense/research
    style: Optional[str] = None  # concise/detailed/example_heavy/formula_friendly
    preferred_depth: Optional[str] = None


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
        conversation_id=session_id,  # 使用session_id作为conversation_id
        role="user",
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


@router.post("/multimodal", summary="多模态对话")
async def multimodal_chat(
    question: str = Form(""),
    mode: str = Form("chat"),
    session_id: Optional[str] = Form(None),
    enable_rag: bool = Form(True),
    style: str = Form("detailed"),
    files: List[UploadFile] = File(default=[]),
    images: List[UploadFile] = File(default=[]),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    多模态对话接口 - 支持文件和图片上传
    - question: 用户问题
    - mode: 对话模式 (chat/rag/code/creative)
    - session_id: 会话ID
    - enable_rag: 是否启用RAG检索
    - style: 回复风格 (concise/detailed/academic/casual)
    - files: 上传的文档文件
    - images: 上传的图片文件
    """
    start_time = time.time()
    session_id = session_id or str(uuid.uuid4())

    # 获取历史对话上下文（最近10轮）
    history_context = ""
    if session_id:
        history_records = db.query(ChatHistory).filter(
            ChatHistory.session_id == session_id,
            ChatHistory.user_id == current_user.id
        ).order_by(ChatHistory.create_time.desc()).limit(10).all()

        if history_records:
            # 按时间正序排列
            history_records = list(reversed(history_records))
            history_parts = []
            for record in history_records:
                if record.question:
                    history_parts.append(f"用户: {record.question}")
                if record.answer:
                    # 限制长度，避免上下文过长
                    answer_preview = record.answer[:1500] if len(record.answer) > 1500 else record.answer
                    history_parts.append(f"AI助教: {answer_preview}")
            history_context = "\n".join(history_parts)

    # 处理上传的文件
    file_contents = []
    for file in files:
        try:
            content = await file.read()
            file_info = {
                "name": file.filename,
                "type": file.content_type,
                "size": len(content)
            }

            # 根据文件类型处理
            if file.content_type in ["text/plain", "text/markdown", "application/json"]:
                file_info["content"] = content.decode("utf-8")
            elif file.content_type == "application/pdf" or file.filename.endswith(".pdf"):
                # PDF处理 - 使用pypdf提取文本
                try:
                    import io
                    from pypdf import PdfReader
                    pdf_reader = PdfReader(io.BytesIO(content))
                    pdf_text = ""
                    for page_num, page in enumerate(pdf_reader.pages):
                        page_text = page.extract_text()
                        if page_text:
                            pdf_text += f"\n--- 第{page_num + 1}页 ---\n{page_text}"
                    if pdf_text.strip():
                        # 限制长度，避免过长
                        if len(pdf_text) > 15000:
                            pdf_text = pdf_text[:15000] + "\n\n...[内容过长，已截断]..."
                        file_info["content"] = pdf_text
                    else:
                        file_info["content"] = f"[PDF文件: {file.filename} - 无法提取文本内容，可能是扫描版PDF]"
                except Exception as pdf_error:
                    file_info["content"] = f"[PDF文件: {file.filename} - 提取失败: {str(pdf_error)}]"
            elif "python" in (file.content_type or "") or file.filename.endswith((".py", ".js", ".java", ".cpp", ".c")):
                file_info["content"] = content.decode("utf-8")
            else:
                file_info["content"] = f"[文件: {file.filename}, 类型: {file.content_type}]"

            file_contents.append(file_info)
        except Exception as e:
            file_contents.append({"name": file.filename, "error": str(e)})

    # 处理上传的图片
    image_data = []
    for image in images:
        try:
            content = await image.read()
            base64_image = base64.b64encode(content).decode("utf-8")
            image_data.append({
                "name": image.filename,
                "type": image.content_type,
                "base64": base64_image
            })
        except Exception as e:
            image_data.append({"name": image.filename, "error": str(e)})

    # 构建增强的提示词
    enhanced_prompt = question

    # 添加历史对话上下文
    if history_context:
        enhanced_prompt = f"--- 历史对话记录 ---\n{history_context}\n\n--- 当前问题 ---\n{question}"

    # 添加文件内容到提示词
    if file_contents:
        file_context = "\n\n--- 上传的文件内容 ---\n"
        for f in file_contents:
            if "content" in f:
                file_context += f"\n### {f['name']}\n```\n{f['content'][:5000]}\n```\n"
            elif "error" in f:
                file_context += f"\n### {f['name']}: 读取失败 - {f['error']}\n"
        enhanced_prompt = file_context + "\n--- 用户问题 ---\n" + question

    # 根据模式调整系统提示
    mode_prompts = {
        "chat": "你是一个智能AI助教，请友好、专业地回答用户的问题。",
        "rag": "你是一个知识库问答助手，请基于提供的上下文准确回答问题。",
        "code": "你是一个代码专家，请帮助用户分析、解释、优化代码。提供清晰的代码示例和解释。",
        "creative": "你是一个创意写作助手，请发挥创造力，提供有趣、生动的内容。"
    }

    style_instructions = {
        "concise": "请简洁明了地回答，控制在200字以内。",
        "detailed": "请详细解释，提供充分的背景和示例。",
        "academic": "请使用学术性语言，引用相关理论和概念。",
        "casual": "请用轻松友好的语气回答，像朋友聊天一样。"
    }

    system_prompt = mode_prompts.get(mode, mode_prompts["chat"])
    system_prompt += " " + style_instructions.get(style, style_instructions["detailed"])

    # 调用AI服务
    try:
        if image_data and hasattr(ai_service, 'chat_with_vision'):
            # 使用视觉模型处理图片
            answer = await ai_service.chat_with_vision(
                question=enhanced_prompt,
                images=image_data,
                system_prompt=system_prompt
            )
            citations = []
            rag_used = False
        elif enable_rag and getattr(settings, 'ENABLE_ENHANCED_RAG', True):
            # 使用增强RAG
            rag_service = get_enhanced_rag_service(db)
            result = await rag_service.query(
                question=enhanced_prompt,
                use_rerank=True,
                top_k=5
            )
            answer = result.answer
            citations = [
                {
                    "source": c.source,
                    "page": c.page,
                    "snippet": c.snippet,
                    "score": c.score
                }
                for c in result.citations
            ]
            rag_used = result.rag_used
        else:
            # 普通对话
            answer = await ai_service.chat_async(
                question=enhanced_prompt,
                system_prompt=system_prompt
            )
            citations = []
            rag_used = False

    except Exception as e:
        answer = f"处理请求时出错: {str(e)}"
        citations = []
        rag_used = False

    # 计算响应时间
    response_time = int((time.time() - start_time) * 1000)

    # 调试日志：打印RAG检索结果
    print(f"[RAG调试] enable_rag={enable_rag}, rag_used={rag_used}")
    print(f"[RAG调试] citations数量: {len(citations)}")
    if citations:
        for i, c in enumerate(citations):
            print(f"[RAG调试] citation[{i}]: source={c.get('source')}, score={c.get('score')}")

    # 保存对话记录
    chat_history = ChatHistory(
        user_id=current_user.id,
        session_id=session_id,
        conversation_id=session_id,  # 使用session_id作为conversation_id
        role="user",
        question=question,
        answer=answer,
        tokens_used=0,
        response_time=response_time
    )
    db.add(chat_history)
    db.commit()

    return {
        "answer": answer,
        "session_id": session_id,
        "citations": citations,
        "rag_used": rag_used,
        "response_time": response_time,
        "files_processed": len(file_contents),
        "images_processed": len(image_data)
    }


@router.get("/sessions", summary="获取会话列表")
async def get_sessions(
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取用户的会话列表"""
    from sqlalchemy import func, desc

    # 按session_id分组，获取每个会话的最新消息
    sessions = db.query(
        ChatHistory.session_id,
        func.max(ChatHistory.create_time).label('last_time'),
        func.count(ChatHistory.id).label('message_count'),
        func.max(ChatHistory.question).label('last_question')
    ).filter(
        ChatHistory.user_id == current_user.id
    ).group_by(
        ChatHistory.session_id
    ).order_by(
        desc('last_time')
    ).limit(limit).all()

    return {
        "sessions": [
            {
                "id": s.session_id,
                "title": s.last_question[:50] + "..." if len(s.last_question) > 50 else s.last_question,
                "messageCount": s.message_count,
                "time": s.last_time
            }
            for s in sessions
        ]
    }


@router.get("/session/{session_id}", summary="获取会话详情")
async def get_session_detail(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取指定会话的所有消息"""
    history = db.query(ChatHistory).filter(
        ChatHistory.user_id == current_user.id,
        ChatHistory.session_id == session_id
    ).order_by(ChatHistory.create_time.asc()).all()

    messages = []
    for h in history:
        messages.append({
            "role": "user",
            "content": h.question,
            "time": h.create_time.strftime("%H:%M") if h.create_time else ""
        })
        messages.append({
            "role": "assistant",
            "content": h.answer,
            "time": h.create_time.strftime("%H:%M") if h.create_time else ""
        })

    return {"messages": messages}


@router.post("/summarize", summary="总结对话")
async def summarize_chat(
    session_id: str = Body(..., embed=True),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """总结指定会话的内容"""
    history = db.query(ChatHistory).filter(
        ChatHistory.user_id == current_user.id,
        ChatHistory.session_id == session_id
    ).order_by(ChatHistory.create_time.asc()).all()

    if not history:
        raise HTTPException(status_code=404, detail="会话不存在")

    # 构建对话内容
    conversation = "\n".join([
        f"用户: {h.question}\nAI: {h.answer}"
        for h in history
    ])

    # 调用AI生成总结
    summary_prompt = f"""请总结以下对话的主要内容和要点：

{conversation}

请提供：
1. 对话主题
2. 主要讨论的问题
3. 关键结论或答案
4. 学习建议（如果适用）"""

    try:
        summary = await ai_service.chat_async(
            question=summary_prompt,
            system_prompt="你是一个专业的内容总结助手，请提供清晰、结构化的总结。"
        )
    except Exception as e:
        summary = f"生成总结时出错: {str(e)}"

    return {"summary": summary}


# ==================== 智能对话端点 ====================

@router.post("/smart", summary="智能对话（结构化输出）")
async def smart_chat(
    request: SmartChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    智能对话接口 - 支持问题分类、用户画像、两段式生成

    特点：
    - 自动识别问题类型（概念解释/对比分析/步骤流程/代码实现/题目讲解/面试答辩）
    - 根据用户画像个性化回答
    - 两段式生成（初稿+自检补全）
    - 结构化输出（适合前端折叠面板展示）

    参数：
    - question: 用户问题
    - depth: 回答深度 (brief/standard/deep)，不传则自动判断
    - enable_rag: 是否启用RAG检索
    - enable_review: 是否启用自检补全
    - course_id: 课程ID（用于RAG）
    - session_id: 会话ID
    """
    try:
        smart_service = get_smart_chat_service(db)

        response = await smart_service.chat(
            question=request.question,
            user_id=current_user.id,
            depth=request.depth,
            enable_rag=request.enable_rag,
            enable_review=request.enable_review,
            course_id=request.course_id,
            session_id=request.session_id
        )

        # 保存对话记录
        session_id = request.session_id or str(uuid.uuid4())
        chat_history = ChatHistory(
            user_id=current_user.id,
            session_id=session_id,
            conversation_id=session_id,  # 使用session_id作为conversation_id
            role="user",
            question=request.question,
            answer=response.raw_content,
            course_id=request.course_id,
            tokens_used=0,
            response_time=int(response.processing_time * 1000)
        )
        db.add(chat_history)
        db.commit()

        # 返回前端友好格式
        return response.to_frontend_format()

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"智能对话失败: {str(e)}")


@router.get("/smart/types", summary="获取问题类型列表")
async def get_question_types(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取所有支持的问题类型"""
    smart_service = get_smart_chat_service(db)
    return {
        "question_types": smart_service.get_question_types(),
        "depth_options": smart_service.get_depth_options()
    }


@router.get("/profile", summary="获取用户学习画像")
async def get_user_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取当前用户的学习画像"""
    smart_service = get_smart_chat_service(db)
    return smart_service.get_user_profile(current_user.id)


@router.put("/profile", summary="更新用户学习画像")
async def update_user_profile(
    request: UserProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    更新用户学习画像

    参数：
    - level: 用户水平 (beginner/intermediate/advanced)
    - purpose: 学习目的 (learning/exam/interview/defense/research)
    - style: 偏好风格 (concise/detailed/example_heavy/formula_friendly)
    - preferred_depth: 偏好深度 (brief/standard/deep)
    """
    smart_service = get_smart_chat_service(db)

    updates = {}
    if request.level:
        updates["level"] = request.level
    if request.purpose:
        updates["purpose"] = request.purpose
    if request.style:
        updates["style"] = request.style
    if request.preferred_depth:
        updates["preferred_depth"] = request.preferred_depth

    if not updates:
        raise HTTPException(status_code=400, detail="没有提供要更新的字段")

    profile = await smart_service.update_user_profile(current_user.id, updates)
    return {"message": "更新成功", "profile": profile}
