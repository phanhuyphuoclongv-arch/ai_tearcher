"""
Multimodal Router - 多模态API路由
提供图片分析、题目解答、手写批改等接口
对应课程第9章：看图说话/多模态NLP
"""
import logging
import uuid
from typing import Optional
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from database import get_db
from utils.auth import get_current_user
from models import User, ChatHistory
from services.multimodal_service import (
    MultimodalService,
    ImageInput,
    ImageType,
    SubjectType,
    get_multimodal_service
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/multimodal", tags=["多模态"])


# ==================== Pydantic Models ====================

class AnalyzeResponse(BaseModel):
    """图片分析响应"""
    success: bool
    description: str
    detected_text: Optional[str] = None
    detected_objects: list = []
    confidence: float
    trace_id: str


class SolveQuestionResponse(BaseModel):
    """题目解答响应"""
    success: bool
    question_text: str
    solution: str
    answer: str
    steps: list = []
    confidence: float
    subject: str
    trace_id: str


class GradeHandwritingResponse(BaseModel):
    """手写批改响应"""
    success: bool
    recognized_text: str
    score: int
    max_score: int
    feedback: str
    errors: list = []
    is_correct: bool
    trace_id: str


class MultimodalChatResponse(BaseModel):
    """多模态对话响应"""
    success: bool
    message: str
    has_image: bool
    trace_id: str


# ==================== Helper Functions ====================

async def process_uploaded_image(file: UploadFile) -> ImageInput:
    """处理上传的图片文件"""
    # 验证文件类型
    allowed_types = ["image/png", "image/jpeg", "image/jpg", "image/gif", "image/webp"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的图片格式: {file.content_type}，支持: {allowed_types}"
        )

    # 验证文件大小 (最大10MB)
    contents = await file.read()
    if len(contents) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="图片大小不能超过10MB")

    # 编码为base64
    import base64
    image_base64 = base64.b64encode(contents).decode("utf-8")

    # 确定图片类型
    ext = file.filename.split(".")[-1].lower() if file.filename else "png"
    try:
        image_type = ImageType(ext)
    except ValueError:
        image_type = ImageType.PNG

    return ImageInput(image_base64=image_base64, image_type=image_type)


# ==================== API Endpoints ====================

@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_image(
    file: UploadFile = File(..., description="要分析的图片"),
    prompt: Optional[str] = Form(None, description="用户的文字问题"),
    current_user: User = Depends(get_current_user)
):
    """
    通用图片分析

    分析图片内容，识别文字、对象等
    """
    trace_id = str(uuid.uuid4())
    logger.info(f"[{trace_id}] User {current_user.id} analyzing image")

    try:
        # 处理上传的图片
        image_input = await process_uploaded_image(file)
        image_input.prompt = prompt

        # 调用多模态服务
        service = get_multimodal_service()
        result = await service.analyze_image(image_input)

        return AnalyzeResponse(
            success=True,
            description=result.description,
            detected_text=result.detected_text,
            detected_objects=result.detected_objects,
            confidence=result.confidence,
            trace_id=trace_id
        )

    except TimeoutError as e:
        logger.error(f"[{trace_id}] Timeout: {e}")
        raise HTTPException(status_code=504, detail=str(e))
    except Exception as e:
        logger.error(f"[{trace_id}] Error analyzing image: {e}")
        raise HTTPException(status_code=500, detail=f"图片分析失败: {str(e)}")


@router.post("/solve-question", response_model=SolveQuestionResponse)
async def solve_image_question(
    file: UploadFile = File(..., description="包含题目的图片"),
    subject: str = Form("general", description="学科类型"),
    prompt: Optional[str] = Form(None, description="额外的问题或说明"),
    current_user: User = Depends(get_current_user)
):
    """
    解答图片中的题目

    支持数学、物理、化学、生物、计算机等学科
    """
    trace_id = str(uuid.uuid4())
    logger.info(f"[{trace_id}] User {current_user.id} solving question, subject: {subject}")

    try:
        # 处理上传的图片
        image_input = await process_uploaded_image(file)
        image_input.prompt = prompt

        # 解析学科类型
        try:
            subject_type = SubjectType(subject.lower())
        except ValueError:
            subject_type = SubjectType.GENERAL

        # 调用多模态服务
        service = get_multimodal_service()
        result = await service.solve_image_question(image_input, subject_type)

        return SolveQuestionResponse(
            success=True,
            question_text=result.question_text,
            solution=result.solution,
            answer=result.answer,
            steps=result.steps,
            confidence=result.confidence,
            subject=result.subject.value,
            trace_id=trace_id
        )

    except TimeoutError as e:
        logger.error(f"[{trace_id}] Timeout: {e}")
        raise HTTPException(status_code=504, detail=str(e))
    except Exception as e:
        logger.error(f"[{trace_id}] Error solving question: {e}")
        raise HTTPException(status_code=500, detail=f"题目解答失败: {str(e)}")


@router.post("/grade-handwriting", response_model=GradeHandwritingResponse)
async def grade_handwritten(
    file: UploadFile = File(..., description="手写答案图片"),
    question: str = Form(..., description="原题目"),
    standard_answer: str = Form(..., description="标准答案"),
    max_score: int = Form(100, description="满分分值"),
    current_user: User = Depends(get_current_user)
):
    """
    批改手写答案

    识别手写内容并与标准答案对比评分
    """
    trace_id = str(uuid.uuid4())
    logger.info(f"[{trace_id}] User {current_user.id} grading handwriting")

    try:
        # 处理上传的图片
        image_input = await process_uploaded_image(file)

        # 调用多模态服务
        service = get_multimodal_service()
        result = await service.grade_handwritten_answer(
            image_input=image_input,
            standard_answer=standard_answer,
            question=question,
            max_score=max_score
        )

        return GradeHandwritingResponse(
            success=True,
            recognized_text=result.recognized_text,
            score=result.score,
            max_score=result.max_score,
            feedback=result.feedback,
            errors=result.errors,
            is_correct=result.is_correct,
            trace_id=trace_id
        )

    except TimeoutError as e:
        logger.error(f"[{trace_id}] Timeout: {e}")
        raise HTTPException(status_code=504, detail=str(e))
    except Exception as e:
        logger.error(f"[{trace_id}] Error grading handwriting: {e}")
        raise HTTPException(status_code=500, detail=f"批改失败: {str(e)}")


@router.post("/chat", response_model=MultimodalChatResponse)
async def multimodal_chat(
    message: str = Form(..., description="用户消息"),
    file: Optional[UploadFile] = File(None, description="图片（可选）"),
    conversation_id: Optional[str] = Form(None, description="对话ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    多模态对话

    支持图片+文字混合输入的智能对话
    """
    trace_id = str(uuid.uuid4())
    has_image = file is not None
    logger.info(f"[{trace_id}] User {current_user.id} multimodal chat, has_image: {has_image}")

    try:
        # 处理图片（如果有）
        image_input = None
        if file:
            image_input = await process_uploaded_image(file)

        # 获取对话历史
        conversation_history = []
        if conversation_id:
            history = db.query(ChatHistory).filter(
                ChatHistory.user_id == current_user.id,
                ChatHistory.conversation_id == conversation_id
            ).order_by(ChatHistory.create_time.desc()).limit(10).all()

            for h in reversed(history):
                conversation_history.append({"role": "user", "content": h.question})
                conversation_history.append({"role": "assistant", "content": h.answer})

        # 调用多模态服务
        service = get_multimodal_service()
        response, metadata = await service.multimodal_chat(
            image_input=image_input,
            message=message,
            conversation_history=conversation_history
        )

        # 保存对话记录
        chat_record = ChatHistory(
            user_id=current_user.id,
            conversation_id=conversation_id or trace_id,
            question=f"[图片] {message}" if has_image else message,
            answer=response,
            trace_id=trace_id
        )
        db.add(chat_record)
        db.commit()

        return MultimodalChatResponse(
            success=True,
            message=response,
            has_image=has_image,
            trace_id=trace_id
        )

    except TimeoutError as e:
        logger.error(f"[{trace_id}] Timeout: {e}")
        raise HTTPException(status_code=504, detail=str(e))
    except Exception as e:
        logger.error(f"[{trace_id}] Error in multimodal chat: {e}")
        raise HTTPException(status_code=500, detail=f"对话失败: {str(e)}")
