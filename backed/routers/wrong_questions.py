"""
错题本路由
提供错题收集、管理和复习功能
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime

from database import get_db
from models import User, WrongQuestionBook, QuestionBank, PracticeRecord
from schemas.wrong_question import (
    WrongQuestionBookCreate, WrongQuestionBookUpdate,
    WrongQuestionBookResponse, WrongQuestionStatsResponse
)
from utils.auth import get_current_user

router = APIRouter(prefix="/wrong-questions", tags=["错题本"])


@router.post("/", response_model=WrongQuestionBookResponse, summary="添加错题")
async def add_wrong_question(
    wrong_data: WrongQuestionBookCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """添加错题到错题本"""
    # 检查题目是否存在
    question = db.query(QuestionBank).filter(QuestionBank.id == wrong_data.question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="题目不存在")

    # 查找是否已存在
    existing = db.query(WrongQuestionBook).filter(
        WrongQuestionBook.user_id == current_user.id,
        WrongQuestionBook.question_id == wrong_data.question_id
    ).first()

    if existing:
        # 更新错误次数
        existing.wrong_count += 1
        existing.last_practice_time = datetime.now()
        if wrong_data.note:
            existing.note = wrong_data.note
        db.commit()
        db.refresh(existing)
        return existing
    else:
        # 创建新错题记录
        new_wrong = WrongQuestionBook(
            user_id=current_user.id,
            **wrong_data.dict()
        )
        db.add(new_wrong)
        db.commit()
        db.refresh(new_wrong)
        return new_wrong


@router.get("/", response_model=List[WrongQuestionBookResponse], summary="获取错题列表")
async def get_wrong_questions(
    is_mastered: bool = None,
    course_id: int = None,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取错题列表"""
    query = db.query(WrongQuestionBook).filter(
        WrongQuestionBook.user_id == current_user.id
    )

    if is_mastered is not None:
        query = query.filter(WrongQuestionBook.is_mastered == is_mastered)

    # 关联题目表获取详细信息
    query = query.join(QuestionBank, WrongQuestionBook.question_id == QuestionBank.id)

    if course_id:
        query = query.filter(QuestionBank.course_id == course_id)

    wrong_questions = query.order_by(
        WrongQuestionBook.is_mastered.asc(),
        WrongQuestionBook.wrong_count.desc(),
        WrongQuestionBook.update_time.desc()
    ).limit(limit).all()

    # 添加题目详细信息
    result = []
    for wq in wrong_questions:
        question = db.query(QuestionBank).filter(QuestionBank.id == wq.question_id).first()
        result.append({
            **WrongQuestionBookResponse.from_orm(wq).dict(),
            "question_text": question.question if question else None,
            "question_type": question.question_type if question else None,
            "correct_answer": question.answer if question else None,
            "explanation": question.explanation if question else None
        })

    return result


@router.get("/stats", response_model=WrongQuestionStatsResponse, summary="获取错题统计")
async def get_wrong_question_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取错题统计信息"""
    total = db.query(WrongQuestionBook).filter(
        WrongQuestionBook.user_id == current_user.id
    ).count()

    mastered = db.query(WrongQuestionBook).filter(
        WrongQuestionBook.user_id == current_user.id,
        WrongQuestionBook.is_mastered == 1
    ).count()

    return WrongQuestionStatsResponse(
        total_wrong=total,
        mastered_count=mastered,
        unmastered_count=total - mastered
    )


@router.put("/{wrong_id}", response_model=WrongQuestionBookResponse, summary="更新错题")
async def update_wrong_question(
    wrong_id: int,
    wrong_data: WrongQuestionBookUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """更新错题信息（标记掌握、添加笔记等）"""
    wrong = db.query(WrongQuestionBook).filter(
        WrongQuestionBook.id == wrong_id,
        WrongQuestionBook.user_id == current_user.id
    ).first()

    if not wrong:
        raise HTTPException(status_code=404, detail="错题记录不存在")

    for key, value in wrong_data.dict(exclude_unset=True).items():
        setattr(wrong, key, value)

    db.commit()
    db.refresh(wrong)

    # 添加题目详细信息
    question = db.query(QuestionBank).filter(QuestionBank.id == wrong.question_id).first()
    return {
        **WrongQuestionBookResponse.from_orm(wrong).dict(),
        "question_text": question.question if question else None,
        "question_type": question.question_type if question else None,
        "correct_answer": question.answer if question else None,
        "explanation": question.explanation if question else None
    }


@router.delete("/{wrong_id}", summary="删除错题")
async def delete_wrong_question(
    wrong_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """从错题本中删除"""
    wrong = db.query(WrongQuestionBook).filter(
        WrongQuestionBook.id == wrong_id,
        WrongQuestionBook.user_id == current_user.id
    ).first()

    if not wrong:
        raise HTTPException(status_code=404, detail="错题记录不存在")

    db.delete(wrong)
    db.commit()

    return {"message": "删除成功"}


@router.post("/practice/{wrong_id}", summary="练习错题")
async def practice_wrong_question(
    wrong_id: int,
    user_answer: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """练习错题并自动判分"""
    # 获取错题记录
    wrong = db.query(WrongQuestionBook).filter(
        WrongQuestionBook.id == wrong_id,
        WrongQuestionBook.user_id == current_user.id
    ).first()

    if not wrong:
        raise HTTPException(status_code=404, detail="错题记录不存在")

    # 获取题目信息
    question = db.query(QuestionBank).filter(QuestionBank.id == wrong.question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="题目不存在")

    # 判断答案
    user_answer_clean = user_answer.strip().lower()
    correct_answer_clean = question.answer.strip().lower()

    # 支持提取首字母（如 "A. xxx" -> "A"）
    if len(user_answer_clean) > 0 and user_answer_clean[0].isalpha():
        user_answer_first = user_answer_clean[0]
        is_correct = user_answer_first == correct_answer_clean
    else:
        is_correct = user_answer_clean == correct_answer_clean

    # 如果答对了，标记为已掌握
    if is_correct:
        wrong.is_mastered = 1

    wrong.last_practice_time = datetime.now()
    db.commit()

    # 创建练习记录
    practice = PracticeRecord(
        user_id=current_user.id,
        question_id=question.id,
        user_answer=user_answer,
        is_correct=1 if is_correct else 0,
        score=question.score if is_correct else 0
    )
    db.add(practice)
    db.commit()

    return {
        "is_correct": is_correct,
        "correct_answer": question.answer,
        "explanation": question.explanation,
        "is_mastered": wrong.is_mastered
    }
