from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import User, Course, Chapter, UserCourse
from schemas.course import (
    CourseCreate, CourseUpdate, CourseResponse,
    ChapterCreate, ChapterResponse
)
from utils.auth import get_current_user, require_roles

router = APIRouter(prefix="/courses", tags=["课程管理"])


@router.post("/", response_model=CourseResponse, summary="创建课程")
async def create_course(
    course_data: CourseCreate,
    current_user: User = Depends(require_roles(["teacher", "admin"])),
    db: Session = Depends(get_db)
):
    """创建课程(仅教师和管理员)"""
    course = Course(
        **course_data.dict(),
        teacher_id=current_user.id,
        status=2  # 草稿状态
    )
    
    db.add(course)
    db.commit()
    db.refresh(course)
    
    return course


@router.get("/", response_model=list[CourseResponse], summary="获取课程列表")
async def get_courses(
    category: str = None,
    level: str = None,
    status: int = 1,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """获取课程列表"""
    query = db.query(Course)
    
    if category:
        query = query.filter(Course.category == category)
    if level:
        query = query.filter(Course.level == level)
    if status is not None:
        query = query.filter(Course.status == status)
    
    courses = query.order_by(Course.create_time.desc()).limit(limit).all()
    
    return courses


@router.get("/{course_id}", response_model=CourseResponse, summary="获取课程详情")
async def get_course(
    course_id: int,
    db: Session = Depends(get_db)
):
    """获取课程详情"""
    course = db.query(Course).filter(Course.id == course_id).first()
    
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")
    
    # 增加浏览次数
    course.view_count += 1
    db.commit()
    
    return course


@router.put("/{course_id}", response_model=CourseResponse, summary="更新课程")
async def update_course(
    course_id: int,
    course_data: CourseUpdate,
    current_user: User = Depends(require_roles(["teacher", "admin"])),
    db: Session = Depends(get_db)
):
    """更新课程(仅教师和管理员)"""
    course = db.query(Course).filter(Course.id == course_id).first()
    
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")
    
    # 检查权限
    if course.teacher_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="无权限修改此课程")
    
    # 更新课程信息
    for field, value in course_data.dict(exclude_unset=True).items():
        setattr(course, field, value)
    
    db.commit()
    db.refresh(course)
    
    return course


@router.delete("/{course_id}", summary="删除课程")
async def delete_course(
    course_id: int,
    current_user: User = Depends(require_roles(["teacher", "admin"])),
    db: Session = Depends(get_db)
):
    """删除课程(仅教师和管理员)"""
    course = db.query(Course).filter(Course.id == course_id).first()
    
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")
    
    # 检查权限
    if course.teacher_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="无权限删除此课程")
    
    db.delete(course)
    db.commit()
    
    return {"message": "删除成功"}


# 章节管理
@router.post("/{course_id}/chapters", response_model=ChapterResponse, summary="创建章节")
async def create_chapter(
    course_id: int,
    chapter_data: ChapterCreate,
    current_user: User = Depends(require_roles(["teacher", "admin"])),
    db: Session = Depends(get_db)
):
    """创建章节(仅教师和管理员)"""
    course = db.query(Course).filter(Course.id == course_id).first()
    
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")
    
    # 检查权限
    if course.teacher_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="无权限操作此课程")
    
    chapter = Chapter(**chapter_data.dict())
    
    db.add(chapter)
    db.commit()
    db.refresh(chapter)
    
    return chapter


@router.get("/{course_id}/chapters", response_model=list[ChapterResponse], summary="获取章节列表")
async def get_chapters(
    course_id: int,
    db: Session = Depends(get_db)
):
    """获取课程章节列表"""
    chapters = db.query(Chapter).filter(
        Chapter.course_id == course_id
    ).order_by(Chapter.sort_order).all()

    return chapters


@router.post("/{course_id}/enroll", summary="加入学习课程")
async def enroll_course(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """学生加入学习课程"""
    # 检查课程是否存在
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")

    # 检查是否已经加入
    existing = db.query(UserCourse).filter(
        UserCourse.user_id == current_user.id,
        UserCourse.course_id == course_id
    ).first()

    if existing:
        raise HTTPException(status_code=400, detail="已经加入该课程")

    # 创建加入记录
    enrollment = UserCourse(
        user_id=current_user.id,
        course_id=course_id
    )
    db.add(enrollment)

    # 增加课程学生数
    course.student_count += 1

    db.commit()
    return {"message": "加入学习成功"}


@router.get("/{course_id}/enroll", summary="检查是否已加入课程")
async def check_enrollment(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """检查当前用户是否已加入课程"""
    enrollment = db.query(UserCourse).filter(
        UserCourse.user_id == current_user.id,
        UserCourse.course_id == course_id
    ).first()

    return {"enrolled": enrollment is not None}


@router.delete("/{course_id}/enroll", summary="取消学习课程")
async def unenroll_course(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """学生取消学习课程"""
    # 检查课程是否存在
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")

    # 查找加入记录
    enrollment = db.query(UserCourse).filter(
        UserCourse.user_id == current_user.id,
        UserCourse.course_id == course_id
    ).first()

    if not enrollment:
        raise HTTPException(status_code=400, detail="未加入该课程")

    # 删除加入记录
    db.delete(enrollment)

    # 减少课程学生数
    if course.student_count > 0:
        course.student_count -= 1

    db.commit()
    return {"message": "取消学习成功"}
