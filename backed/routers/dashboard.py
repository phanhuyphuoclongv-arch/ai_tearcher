"""
数据统计仪表板后端路由
支持学习分析、薄弱知识点、AI学习建议等功能
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from database import get_db
from models import User, LearningStatistics, LearningProgressDetail, StudyCheckin, WrongQuestionBook, StudyNote, LearningProgress
from utils.auth import get_current_user
from datetime import date, datetime, timedelta
from typing import Optional
import random

router = APIRouter(prefix="/dashboard", tags=["学习分析"])


@router.get("/overview", summary="获取学习数据总览")
async def get_dashboard_overview(
    time_period: str = Query("week", description="时间周期: week/month/all"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取学习数据总览，支持不同时间周期
    - week: 本周数据
    - month: 本月数据
    - all: 全部数据
    """
    today = date.today()

    # 根据时间周期计算起始日期
    if time_period == "week":
        start_date = today - timedelta(days=7)
        period_days = 7
    elif time_period == "month":
        start_date = today - timedelta(days=30)
        period_days = 30
    else:  # all
        start_date = date(2020, 1, 1)  # 足够早的日期
        period_days = (today - start_date).days

    # 今日学习时长
    today_stats = db.query(LearningStatistics).filter(
        LearningStatistics.user_id == current_user.id,
        LearningStatistics.stat_date == today
    ).first()

    # 昨日学习时长（用于计算趋势）
    yesterday = today - timedelta(days=1)
    yesterday_stats = db.query(LearningStatistics).filter(
        LearningStatistics.user_id == current_user.id,
        LearningStatistics.stat_date == yesterday
    ).first()

    # 周期内学习时长
    period_stats = db.query(func.sum(LearningStatistics.study_duration)).filter(
        LearningStatistics.user_id == current_user.id,
        LearningStatistics.stat_date >= start_date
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

    # 学习趋势数据
    recent_stats = db.query(LearningStatistics).filter(
        LearningStatistics.user_id == current_user.id,
        LearningStatistics.stat_date >= start_date
    ).order_by(LearningStatistics.stat_date).all()

    # 构建趋势数据，包含题目掌握数
    trend = []
    for stat in recent_stats:
        # 获取当天掌握的题目数
        day_mastered = db.query(func.count(WrongQuestionBook.id)).filter(
            WrongQuestionBook.user_id == current_user.id,
            WrongQuestionBook.is_mastered == True,
            func.date(WrongQuestionBook.update_time) == stat.stat_date
        ).scalar() or 0

        trend.append({
            "date": stat.stat_date.strftime("%m-%d"),
            "duration": round(stat.study_duration / 60, 2),  # 转换为分钟
            "questions": day_mastered
        })

    # 计算今日趋势（与昨日对比）
    today_minutes = today_stats.study_duration / 60 if today_stats else 0
    yesterday_minutes = yesterday_stats.study_duration / 60 if yesterday_stats else 0
    today_trend = 0
    if yesterday_minutes > 0:
        today_trend = round((today_minutes - yesterday_minutes) / yesterday_minutes * 100, 1)

    return {
        "today_study_minutes": round(today_minutes, 2),
        "week_study_hours": round(period_stats / 3600, 2),
        "total_study_hours": round(total_duration / 3600, 2),
        "wrong_questions": total_wrong - mastered_wrong,
        "mastered_questions": mastered_wrong,
        "note_count": note_count,
        "week_trend": trend,
        "today_trend": today_trend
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


@router.get("/weak-points", summary="获取薄弱知识点")
async def get_weak_points(
    limit: int = Query(6, description="返回数量限制"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    分析用户的薄弱知识点
    基于错题记录和学习进度计算掌握度
    """
    # 从错题本分析薄弱知识点
    wrong_questions = db.query(WrongQuestionBook).filter(
        WrongQuestionBook.user_id == current_user.id,
        WrongQuestionBook.is_mastered == False
    ).all()

    # 按知识点分组统计
    topic_stats = {}
    for wq in wrong_questions:
        topic = wq.topic or "未分类"
        if topic not in topic_stats:
            topic_stats[topic] = {"total": 0, "wrong": 0}
        topic_stats[topic]["total"] += 1
        topic_stats[topic]["wrong"] += 1

    # 从学习进度获取更多数据
    progress_records = db.query(LearningProgress).filter(
        LearningProgress.user_id == current_user.id
    ).all()

    for pr in progress_records:
        if pr.weak_concepts:
            for concept in pr.weak_concepts:
                if concept not in topic_stats:
                    topic_stats[concept] = {"total": 10, "wrong": 0}
                # 根据掌握度计算
                mastery = pr.mastery_score or 0.5
                topic_stats[concept]["wrong"] += int((1 - mastery) * 5)

    # 计算掌握度并排序
    weak_points = []
    for topic, stats in topic_stats.items():
        if stats["total"] > 0:
            # 掌握度 = 1 - (错误数 / 总数)，转换为百分比
            mastery = max(0, min(100, int((1 - stats["wrong"] / max(stats["total"], 1)) * 100)))
            weak_points.append({
                "name": topic,
                "mastery": mastery,
                "wrong_count": stats["wrong"],
                "total_count": stats["total"]
            })

    # 按掌握度升序排序（最薄弱的在前）
    weak_points.sort(key=lambda x: x["mastery"])

    # 如果没有数据，返回默认示例
    if not weak_points:
        weak_points = [
            {"name": "基础概念", "mastery": 75, "wrong_count": 2, "total_count": 8},
            {"name": "算法理解", "mastery": 60, "wrong_count": 4, "total_count": 10},
            {"name": "代码实现", "mastery": 80, "wrong_count": 2, "total_count": 10},
            {"name": "问题分析", "mastery": 70, "wrong_count": 3, "total_count": 10},
            {"name": "综合应用", "mastery": 55, "wrong_count": 5, "total_count": 11}
        ]

    return {"weak_points": weak_points[:limit]}


@router.get("/suggestions", summary="获取AI学习建议")
async def get_ai_suggestions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    基于用户学习数据生成个性化AI学习建议
    """
    today = date.today()
    week_ago = today - timedelta(days=7)

    # 获取学习统计
    today_stats = db.query(LearningStatistics).filter(
        LearningStatistics.user_id == current_user.id,
        LearningStatistics.stat_date == today
    ).first()

    week_stats = db.query(func.sum(LearningStatistics.study_duration)).filter(
        LearningStatistics.user_id == current_user.id,
        LearningStatistics.stat_date >= week_ago
    ).scalar() or 0

    # 获取错题数量
    wrong_count = db.query(func.count(WrongQuestionBook.id)).filter(
        WrongQuestionBook.user_id == current_user.id,
        WrongQuestionBook.is_mastered == False
    ).scalar() or 0

    # 获取打卡统计
    checkin_stats = db.query(StudyCheckin).filter(
        StudyCheckin.user_id == current_user.id,
        StudyCheckin.checkin_date >= week_ago
    ).count()

    suggestions = []

    # 基于学习时长的建议
    today_minutes = today_stats.study_duration / 60 if today_stats else 0
    week_hours = week_stats / 3600

    if today_minutes < 30:
        suggestions.append({
            "type": "time",
            "title": "增加今日学习时间",
            "description": f"今日学习仅{int(today_minutes)}分钟，建议每天至少学习30分钟以保持学习状态。"
        })
    elif today_minutes >= 120:
        suggestions.append({
            "type": "time",
            "title": "注意劳逸结合",
            "description": f"今日已学习{int(today_minutes)}分钟，记得适当休息，保护眼睛和身体健康。"
        })

    # 基于错题的建议
    if wrong_count > 5:
        suggestions.append({
            "type": "practice",
            "title": "复习错题本",
            "description": f"您有{wrong_count}道错题待掌握，建议每天复习3-5道错题，巩固薄弱知识点。"
        })

    # 基于打卡的建议
    if checkin_stats < 5:
        suggestions.append({
            "type": "goal",
            "title": "保持学习连续性",
            "description": f"本周打卡{checkin_stats}天，建议每天坚持打卡，养成良好的学习习惯。"
        })

    # 基于周学习时长的建议
    if week_hours < 5:
        suggestions.append({
            "type": "review",
            "title": "制定学习计划",
            "description": "本周学习时间较少，建议制定每周学习计划，合理安排学习时间。"
        })

    # 如果没有特别建议，给出通用建议
    if not suggestions:
        suggestions = [
            {
                "type": "goal",
                "title": "学习状态良好",
                "description": "您的学习状态很好！继续保持，可以尝试挑战更难的内容。"
            },
            {
                "type": "practice",
                "title": "拓展学习范围",
                "description": "可以尝试学习新的课程或知识点，拓宽知识面。"
            }
        ]

    return {"suggestions": suggestions}
