"""
错题本路由
提供错题收集、管理、复习功能 + AI增强功能（相似题目、复习计划、薄弱分析、苏格拉底引导）
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel

from database import get_db
from models import User, WrongQuestionBook, QuestionBank, PracticeRecord
from schemas.wrong_question import (
    WrongQuestionBookCreate, WrongQuestionBookUpdate,
    WrongQuestionBookResponse, WrongQuestionStatsResponse
)
from utils.auth import get_current_user
from services.wrong_question_ai_service import get_wrong_question_ai_service
from services.socratic_tutor import get_socratic_tutor

router = APIRouter(prefix="/wrong-questions", tags=["错题本"])


@router.post("/", response_model=WrongQuestionBookResponse, summary="添加错题")
async def add_wrong_question(
    wrong_data: WrongQuestionBookCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """添加错题到错题本（支持数据库题目和动态生成题目）"""
    # 如果有question_id，检查题目是否存在
    if wrong_data.question_id:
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
        # 动态生成的题目，检查是否必需字段都存在
        if not wrong_data.question_text:
            raise HTTPException(status_code=400, detail="动态题目必须提供question_text")

        # 对于动态题目，不检查重复（因为没有唯一标识）
        existing = None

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
    """获取错题列表（支持数据库题目和动态生成题目）"""
    query = db.query(WrongQuestionBook).filter(
        WrongQuestionBook.user_id == current_user.id
    )

    if is_mastered is not None:
        query = query.filter(WrongQuestionBook.is_mastered == is_mastered)

    if course_id:
        # 支持动态题目的course_id过滤
        query = query.filter(
            (WrongQuestionBook.course_id == course_id) |
            (WrongQuestionBook.question_id.in_(
                db.query(QuestionBank.id).filter(QuestionBank.course_id == course_id)
            ))
        )

    wrong_questions = query.order_by(
        WrongQuestionBook.is_mastered.asc(),
        WrongQuestionBook.wrong_count.desc(),
        WrongQuestionBook.update_time.desc()
    ).limit(limit).all()

    # 添加题目详细信息
    result = []
    for wq in wrong_questions:
        if wq.question_id:
            # 数据库题目，从QuestionBank获取信息
            question = db.query(QuestionBank).filter(QuestionBank.id == wq.question_id).first()
            result.append({
                **WrongQuestionBookResponse.from_orm(wq).dict(),
                "question_text": question.question if question else None,
                "question_type": question.question_type if question else None,
                "correct_answer": question.answer if question else None,
                "explanation": question.explanation if question else None
            })
        else:
            # 动态生成的题目，使用存储的字段
            result.append({
                **WrongQuestionBookResponse.from_orm(wq).dict(),
                "question_text": wq.question_text,
                "question_type": wq.question_type,
                "correct_answer": wq.correct_answer,
                "explanation": wq.explanation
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
    if wrong.question_id:
        # 数据库题目
        question = db.query(QuestionBank).filter(QuestionBank.id == wrong.question_id).first()
        return {
            **WrongQuestionBookResponse.from_orm(wrong).dict(),
            "question_text": question.question if question else None,
            "question_type": question.question_type if question else None,
            "correct_answer": question.answer if question else None,
            "explanation": question.explanation if question else None
        }
    else:
        # 动态题目
        return {
            **WrongQuestionBookResponse.from_orm(wrong).dict(),
            "question_text": wrong.question_text,
            "question_type": wrong.question_type,
            "correct_answer": wrong.correct_answer,
            "explanation": wrong.explanation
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
    """练习错题并自动判分（支持数据库题目和动态生成题目）"""
    # 获取错题记录
    wrong = db.query(WrongQuestionBook).filter(
        WrongQuestionBook.id == wrong_id,
        WrongQuestionBook.user_id == current_user.id
    ).first()

    if not wrong:
        raise HTTPException(status_code=404, detail="错题记录不存在")

    # 获取题目信息
    if wrong.question_id:
        # 数据库题目
        question = db.query(QuestionBank).filter(QuestionBank.id == wrong.question_id).first()
        if not question:
            raise HTTPException(status_code=404, detail="题目不存在")
        correct_answer = question.answer
        explanation = question.explanation
        score = question.score
    else:
        # 动态生成的题目
        correct_answer = wrong.correct_answer
        explanation = wrong.explanation
        score = 10  # 默认分数

    # 判断答案
    user_answer_clean = user_answer.strip().lower()
    correct_answer_clean = correct_answer.strip().lower()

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

    # 创建练习记录（仅对数据库题目）
    if wrong.question_id:
        practice = PracticeRecord(
            user_id=current_user.id,
            question_id=wrong.question_id,
            user_answer=user_answer,
            is_correct=1 if is_correct else 0,
            score=score if is_correct else 0
        )
        db.add(practice)
        db.commit()

    return {
        "is_correct": is_correct,
        "correct_answer": correct_answer,
        "explanation": explanation,
        "is_mastered": wrong.is_mastered
    }


# ==================== AI增强功能 ====================

class GenerateSimilarRequest(BaseModel):
    count: int = 3
    difficulty: str = "same"  # same/easier/harder
    variation: str = "medium"  # low/medium/high

class ReviewPlanRequest(BaseModel):
    plan_type: str = "ebbinghaus"  # ebbinghaus/custom/intensive
    days: int = 7
    daily_time: int = 30  # 分钟

class WeaknessAnalysisRequest(BaseModel):
    course_id: Optional[int] = None
    time_range: int = 30  # 天

class SocraticTutorRequest(BaseModel):
    mode: str = "guided"  # guided/exploration/hint

class SocraticContinueRequest(BaseModel):
    session_id: str
    user_answer: str


@router.post("/{wrong_id}/generate-similar", summary="AI生成相似题目")
async def generate_similar_questions(
    wrong_id: int,
    request: GenerateSimilarRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """根据错题生成相似练习题"""
    # 获取错题记录
    wrong = db.query(WrongQuestionBook).filter(
        WrongQuestionBook.id == wrong_id,
        WrongQuestionBook.user_id == current_user.id
    ).first()

    if not wrong:
        raise HTTPException(status_code=404, detail="错题记录不存在")

    # 获取原题信息
    question = db.query(QuestionBank).filter(QuestionBank.id == wrong.question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="题目不存在")

    ai_service = get_wrong_question_ai_service(db)
    result = await ai_service.generate_similar_questions(
        question_text=question.question,
        question_type=question.question_type,
        answer=question.answer,
        explanation=question.explanation or "",
        count=request.count,
        difficulty=request.difficulty,
        variation=request.variation
    )

    # 保存相似题目ID到错题记录
    result["original_question_id"] = question.id
    wrong.similar_questions = result.get("similar_questions", [])
    db.commit()

    return result


@router.post("/review-plan", summary="AI生成复习计划")
async def generate_review_plan(
    request: ReviewPlanRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """根据艾宾浩斯遗忘曲线生成复习计划"""
    ai_service = get_wrong_question_ai_service(db)
    result = await ai_service.generate_review_plan(
        user_id=current_user.id,
        plan_type=request.plan_type,
        days=request.days,
        daily_time=request.daily_time
    )

    return result


@router.get("/weakness-analysis", summary="AI薄弱知识点分析")
async def analyze_weakness(
    course_id: Optional[int] = None,
    time_range: int = 30,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """分析用户的薄弱知识点"""
    ai_service = get_wrong_question_ai_service(db)
    result = await ai_service.analyze_weakness(
        user_id=current_user.id,
        course_id=course_id,
        time_range=time_range
    )

    return result


@router.post("/{wrong_id}/socratic-tutor", summary="AI苏格拉底式引导")
async def start_socratic_tutor(
    wrong_id: int,
    request: SocraticTutorRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """开始苏格拉底式引导学习"""
    # 获取错题记录
    wrong = db.query(WrongQuestionBook).filter(
        WrongQuestionBook.id == wrong_id,
        WrongQuestionBook.user_id == current_user.id
    ).first()

    if not wrong:
        raise HTTPException(status_code=404, detail="错题记录不存在")

    # 获取原题信息
    question = db.query(QuestionBank).filter(QuestionBank.id == wrong.question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="题目不存在")

    # 使用苏格拉底教学引擎
    tutor = get_socratic_tutor(db)
    response, session_id = await tutor.start_session(
        student_question=f"请帮我理解这道题：{question.question}",
        user_id=current_user.id,
        course_id=getattr(question, 'course_id', None),
        max_questions=5
    )

    # 保存会话ID到错题记录
    wrong.socratic_session_id = session_id
    db.commit()

    return {
        "session_id": session_id,
        "conversation": [
            {
                "role": "tutor",
                "content": response.response,
                "type": response.response_type,
                "hint_level": 0
            }
        ],
        "current_focus": "题目理解",
        "progress": 0.2
    }


@router.post("/socratic-continue", summary="继续苏格拉底对话")
async def continue_socratic_tutor(
    request: SocraticContinueRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """继续苏格拉底式引导对话"""
    tutor = get_socratic_tutor(db)

    try:
        response = await tutor.process_response(
            session_id=request.session_id,
            student_response=request.user_answer
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    # 计算进度
    session = tutor.get_session(request.session_id)
    progress = session.current_step / session.max_questions if session else 0.5

    return {
        "next_question": response.follow_up_question,
        "feedback": response.response,
        "hint_available": response.hint is not None,
        "progress": progress,
        "understanding_level": response.understanding_level.value,
        "should_continue": response.should_continue
    }

