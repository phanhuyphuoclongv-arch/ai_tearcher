"""
学习进度路由
提供学习进度追踪和打卡功能
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from typing import List
from datetime import date, datetime, timedelta

from database import get_db
from models import (
    User, LearningProgressDetail, StudyCheckin,
    Course, Chapter, UserCourse
)
from schemas.learning_progress import (
    LearningProgressDetailCreate, LearningProgressDetailUpdate,
    LearningProgressDetailResponse,
    StudyCheckinCreate, StudyCheckinResponse,
    CheckinStatsResponse
)
from utils.auth import get_current_user

router = APIRouter(prefix="/learning-progress", tags=["学习进度"])


# ==================== 学习进度 CRUD ====================

@router.post("/detail", response_model=LearningProgressDetailResponse, summary="记录学习进度")
async def create_progress(
    progress_data: LearningProgressDetailCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """创建或更新学习进度记录"""
    # 检查课程是否存在
    course = db.query(Course).filter(Course.id == progress_data.course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")

    # 查找是否已有记录
    existing = db.query(LearningProgressDetail).filter(
        LearningProgressDetail.user_id == current_user.id,
        LearningProgressDetail.course_id == progress_data.course_id,
        LearningProgressDetail.chapter_id == progress_data.chapter_id
    ).first()

    if existing:
        # 更新已有记录
        for key, value in progress_data.dict(exclude_unset=True).items():
            setattr(existing, key, value)
        db.commit()
        db.refresh(existing)
        return existing
    else:
        # 创建新记录
        new_progress = LearningProgressDetail(
            user_id=current_user.id,
            **progress_data.dict()
        )
        db.add(new_progress)
        db.commit()
        db.refresh(new_progress)

        # 自动选课（如果未选）
        user_course = db.query(UserCourse).filter(
            UserCourse.user_id == current_user.id,
            UserCourse.course_id == progress_data.course_id
        ).first()
        if not user_course:
            user_course = UserCourse(
                user_id=current_user.id,
                course_id=progress_data.course_id
            )
            db.add(user_course)
            db.commit()

        return new_progress


@router.get("/detail/{course_id}", response_model=List[LearningProgressDetailResponse], summary="获取课程学习进度")
async def get_course_progress(
    course_id: int,
    chapter_id: int = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取指定课程的学习进度"""
    query = db.query(LearningProgressDetail).filter(
        LearningProgressDetail.user_id == current_user.id,
        LearningProgressDetail.course_id == course_id
    )

    if chapter_id:
        query = query.filter(LearningProgressDetail.chapter_id == chapter_id)

    progress_list = query.order_by(LearningProgressDetail.create_time.desc()).all()
    return progress_list


@router.get("/overview", summary="获取学习进度概览")
async def get_progress_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取整体学习进度概览"""
    # 总学习时长（秒）
    total_duration = db.query(func.sum(LearningProgressDetail.duration)).filter(
        LearningProgressDetail.user_id == current_user.id
    ).scalar() or 0

    # 已完成章节数
    completed_count = db.query(func.count(LearningProgressDetail.id)).filter(
        LearningProgressDetail.user_id == current_user.id,
        LearningProgressDetail.is_completed == 1
    ).scalar() or 0

    # 学习中的课程数
    in_progress_courses = db.query(func.count(func.distinct(LearningProgressDetail.course_id))).filter(
        LearningProgressDetail.user_id == current_user.id
    ).scalar() or 0

    # 最近学习记录
    recent_progress = db.query(LearningProgressDetail).filter(
        LearningProgressDetail.user_id == current_user.id
    ).order_by(LearningProgressDetail.update_time.desc()).limit(5).all()

    return {
        "total_study_hours": round(total_duration / 3600, 2),
        "completed_chapters": completed_count,
        "in_progress_courses": in_progress_courses,
        "recent_progress": [
            {
                "course_id": p.course_id,
                "chapter_id": p.chapter_id,
                "progress": p.progress,
                "last_study_time": p.update_time
            }
            for p in recent_progress
        ]
    }


@router.put("/detail/{progress_id}", response_model=LearningProgressDetailResponse, summary="更新学习进度")
async def update_progress(
    progress_id: int,
    progress_data: LearningProgressDetailUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """更新学习进度"""
    progress = db.query(LearningProgressDetail).filter(
        LearningProgressDetail.id == progress_id,
        LearningProgressDetail.user_id == current_user.id
    ).first()

    if not progress:
        raise HTTPException(status_code=404, detail="进度记录不存在")

    for key, value in progress_data.dict(exclude_unset=True).items():
        setattr(progress, key, value)

    db.commit()
    db.refresh(progress)
    return progress


# ==================== 学习打卡 ====================

@router.post("/checkin", response_model=StudyCheckinResponse, summary="学习打卡")
async def checkin(
    checkin_data: StudyCheckinCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """每日学习打卡"""
    today = date.today()

    # 检查今天是否已打卡
    existing = db.query(StudyCheckin).filter(
        StudyCheckin.user_id == current_user.id,
        StudyCheckin.checkin_date == today
    ).first()

    if existing:
        raise HTTPException(status_code=400, detail="今天已经打卡过了")

    new_checkin = StudyCheckin(
        user_id=current_user.id,
        checkin_date=today,
        **checkin_data.dict()
    )
    db.add(new_checkin)
    db.commit()
    db.refresh(new_checkin)

    return new_checkin


@router.get("/checkin/stats", response_model=CheckinStatsResponse, summary="获取打卡统计")
async def get_checkin_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取打卡统计信息"""
    today = date.today()

    # 总打卡天数
    total_days = db.query(func.count(StudyCheckin.id)).filter(
        StudyCheckin.user_id == current_user.id
    ).scalar() or 0

    # 今天是否已打卡
    today_checked = db.query(StudyCheckin).filter(
        StudyCheckin.user_id == current_user.id,
        StudyCheckin.checkin_date == today
    ).first() is not None

    # 计算连续打卡天数
    continuous_days = 0
    check_date = today
    while True:
        checkin = db.query(StudyCheckin).filter(
            StudyCheckin.user_id == current_user.id,
            StudyCheckin.checkin_date == check_date
        ).first()

        if checkin:
            continuous_days += 1
            check_date -= timedelta(days=1)
        else:
            break

    # 总学习时长
    total_duration = db.query(func.sum(StudyCheckin.study_duration)).filter(
        StudyCheckin.user_id == current_user.id
    ).scalar() or 0

    return CheckinStatsResponse(
        total_checkin_days=total_days,
        continuous_checkin_days=continuous_days,
        total_study_hours=round(total_duration / 3600, 2),
        today_checked=today_checked
    )


@router.get("/checkin/history", summary="获取打卡历史")
async def get_checkin_history(
    limit: int = 30,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取打卡历史记录"""
    checkins = db.query(StudyCheckin).filter(
        StudyCheckin.user_id == current_user.id
    ).order_by(StudyCheckin.checkin_date.desc()).limit(limit).all()

    return [
        {
            "checkin_date": c.checkin_date,
            "study_duration": c.study_duration,
            "note": c.note
        }
        for c in checkins
    ]
