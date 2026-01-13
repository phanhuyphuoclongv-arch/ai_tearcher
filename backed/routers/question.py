from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import User, QuestionBank
from schemas.course import QuestionCreate, QuestionResponse, PracticeSubmit, PracticeResponse
from utils.auth import get_current_user, require_roles
import json

router = APIRouter(prefix="/questions", tags=["题库管理"])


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
