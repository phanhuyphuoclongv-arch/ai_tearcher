"""
数据统计仪表板后端路由
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from database import get_db
from models import User, LearningStatistics, LearningProgressDetail, StudyCheckin, WrongQuestionBook, StudyNote
from utils.auth import get_current_user
from datetime import date, datetime, timedelta

router = APIRouter(prefix="/dashboard", tags=["数据统计"])

@router.get("/overview", summary="获取学习数据总览")
async def get_dashboard_overview(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    today = date.today()
    week_ago = today - timedelta(days=7)

    # 今日学习时长
    today_stats = db.query(LearningStatistics).filter(
        LearningStatistics.user_id == current_user.id,
        LearningStatistics.stat_date == today
    ).first()

    # 本周学习时长
    week_stats = db.query(func.sum(LearningStatistics.study_duration)).filter(
        LearningStatistics.user_id == current_user.id,
        LearningStatistics.stat_date >= week_ago
    ).scalar() or 0

    # 总学习时长
    total_duration = db.query(func.sum(LearningProgressDetail.duration)).filter(
        LearningProgressDetail.user_id == current_user.id
    ).scalar() or 0

    # 错题统计
    wrong_stats = db.query(WrongQuestionBook).filter(
        WrongQuestionBook.user_id == current_user.id
    ).all()
    total_wrong = len(wrong_stats)
    mastered_wrong = len([w for w in wrong_stats if w.is_mastered])

    # 笔记数量
    note_count = db.query(func.count(StudyNote.id)).filter(
        StudyNote.user_id == current_user.id
    ).scalar() or 0

    # 最近7天学习趋势
    recent_stats = db.query(LearningStatistics).filter(
        LearningStatistics.user_id == current_user.id,
        LearningStatistics.stat_date >= week_ago
    ).order_by(LearningStatistics.stat_date).all()

    trend = []
    for stat in recent_stats:
        trend.append({
            "date": stat.stat_date.strftime("%m-%d"),
            "duration": round(stat.study_duration / 60, 2)  # 转换为分钟
        })

    return {
        "today_study_minutes": round(today_stats.study_duration / 60 if today_stats else 0, 2),
        "week_study_hours": round(week_duration / 3600, 2) if week_stats else 0,
        "total_study_hours": round(total_duration / 3600, 2),
        "wrong_questions": total_wrong - mastered_wrong,
        "mastered_questions": mastered_wrong,
        "note_count": note_count,
        "week_trend": trend
    }

@router.get("/course-progress", summary="获取各课程学习进度")
async def get_course_progress(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    progress = db.query(
        LearningProgressDetail.course_id,
        func.avg(LearningProgressDetail.progress).label('avg_progress'),
        func.count(LearningProgressDetail.id).label('chapter_count')
    ).filter(
        LearningProgressDetail.user_id == current_user.id
    ).group_by(LearningProgressDetail.course_id).all()

    return [
        {
            "course_id": p.course_id,
            "progress": round(p.avg_progress, 2),
            "chapters": p.chapter_count
        }
        for p in progress
    ]
