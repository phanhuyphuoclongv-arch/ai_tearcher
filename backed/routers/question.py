from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional, List
from database import get_db
from models import User, QuestionBank, ChatHistory
from schemas.course import QuestionCreate, QuestionResponse, PracticeSubmit, PracticeResponse
from utils.auth import get_current_user, require_roles
import json

router = APIRouter(prefix="/questions", tags=["题库管理"])


class GenerateFromChatRequest(BaseModel):
    """从对话生成题目请求"""
    conversation_id: str = Field(..., description="对话会话ID")
    count: int = Field(5, description="生成题目数量")
    difficulty: str = Field("medium", description="难度")


@router.post("/", response_model=QuestionResponse, summary="创建题目")
async def create_question(
    question_data: QuestionCreate,
    current_user: User = Depends(require_roles(["teacher", "admin"])),
    db: Session = Depends(get_db)
):
    """创建题目(仅教师和管理员)"""
    question = QuestionBank(
        **question_data.dict(),
        creator_id=current_user.id
    )
    
    db.add(question)
    db.commit()
    db.refresh(question)
    
    return question


@router.get("/", response_model=list[QuestionResponse], summary="获取题目列表")
async def get_questions(
    course_id: int = None,
    chapter_id: int = None,
    difficulty: str = None,
    question_type: str = None,
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取题目列表"""
    query = db.query(QuestionBank)
    
    if course_id:
        query = query.filter(QuestionBank.course_id == course_id)
    if chapter_id:
        query = query.filter(QuestionBank.chapter_id == chapter_id)
    if difficulty:
        query = query.filter(QuestionBank.difficulty == difficulty)
    if question_type:
        query = query.filter(QuestionBank.question_type == question_type)
    
    questions = query.limit(limit).all()
    
    return questions


@router.get("/{question_id}", response_model=QuestionResponse, summary="获取题目详情")
async def get_question(
    question_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取题目详情"""
    question = db.query(QuestionBank).filter(QuestionBank.id == question_id).first()
    
    if not question:
        raise HTTPException(status_code=404, detail="题目不存在")
    
    return question


@router.post("/practice", response_model=PracticeResponse, summary="提交答案")
async def submit_practice(
    practice_data: PracticeSubmit,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """提交答案并判断正误"""
    question = db.query(QuestionBank).filter(
        QuestionBank.id == practice_data.question_id
    ).first()
    
    if not question:
        raise HTTPException(status_code=404, detail="题目不存在")
    
    # 判断答案（支持提取首字母，如 "A. xxx" -> "A"）
    user_answer = practice_data.user_answer.strip().lower()
    correct_answer = question.answer.strip().lower()

    # 如果用户答案是选项格式（如 "a. xxx"），提取首字母
    if len(user_answer) > 0 and user_answer[0].isalpha():
        user_answer_first_char = user_answer[0]
        if user_answer_first_char == correct_answer:
            is_correct = True
        else:
            is_correct = user_answer == correct_answer
    else:
        is_correct = user_answer == correct_answer
    score = question.score if is_correct else 0
    
    return PracticeResponse(
        is_correct=is_correct,
        score=score,
        correct_answer=question.answer,
        explanation=question.explanation
    )


@router.delete("/{question_id}", summary="删除题目")
async def delete_question(
    question_id: int,
    current_user: User = Depends(require_roles(["teacher", "admin"])),
    db: Session = Depends(get_db)
):
    """删除题目(仅教师和管理员)"""
    question = db.query(QuestionBank).filter(QuestionBank.id == question_id).first()
    
    if not question:
        raise HTTPException(status_code=404, detail="题目不存在")
    
    db.delete(question)
    db.commit()

    return {"message": "删除成功"}


@router.post("/generate-from-chat", summary="从对话生成题目")
async def generate_from_chat(
    request: GenerateFromChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    从对话历史生成练习题目

    - **conversation_id**: 对话会话ID
    - **count**: 生成题目数量
    - **difficulty**: 难度 (easy/medium/hard)
    """
    try:
        # 获取对话历史
        history = db.query(ChatHistory).filter(
            ChatHistory.user_id == current_user.id,
            ChatHistory.session_id == request.conversation_id
        ).order_by(ChatHistory.create_time.asc()).all()

        if not history:
            raise HTTPException(status_code=404, detail="对话不存在或为空")

        # 提取对话内容作为知识点
        conversation_content = "\n".join([
            f"问: {h.question}\n答: {h.answer}" for h in history
        ])

        # 使用AI生成题目
        from services.ai_service import AIService
        ai_service = AIService()

        prompt = f"""请根据以下对话内容生成{request.count}道练习题目。

对话内容：
{conversation_content[:3000]}

要求：
1. 题目应该覆盖对话中的主要知识点
2. 难度为：{request.difficulty}
3. 包含选择题和简答题

请按以下JSON格式输出：
{{
  "questions": [
    {{
      "question": "题目内容",
      "type": "choice",
      "options": ["A. 选项1", "B. 选项2", "C. 选项3", "D. 选项4"],
      "answer": "A",
      "explanation": "答案解析",
      "difficulty": "{request.difficulty}",
      "concept": "考察的知识点"
    }}
  ]
}}

只返回JSON，不要其他内容。"""

        response, _ = ai_service.chat(prompt)

        # 解析JSON
        import re
        json_match = re.search(r'\{[\s\S]*\}', response)
        if json_match:
            result = json.loads(json_match.group())
            return {
                "success": True,
                "questions": result.get("questions", []),
                "count": len(result.get("questions", [])),
                "conversation_id": request.conversation_id
            }
        else:
            raise HTTPException(status_code=500, detail="题目生成格式错误")

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成题目失败: {str(e)}")
