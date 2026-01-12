from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class CourseBase(BaseModel):
    title: str
    description: Optional[str] = None
    cover_image: Optional[str] = None
    category: Optional[str] = None
    level: str = "beginner"


class CourseCreate(CourseBase):
    pass


class CourseUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    cover_image: Optional[str] = None
    category: Optional[str] = None
    level: Optional[str] = None
    status: Optional[int] = None


class CourseResponse(CourseBase):
    id: int
    teacher_id: int
    status: int
    student_count: int
    view_count: int
    create_time: datetime

    class Config:
        from_attributes = True


class ChapterBase(BaseModel):
    title: str
    content: Optional[str] = None
    video_url: Optional[str] = None
    attachment_urls: Optional[str] = None
    sort_order: int = 0
    duration: int = 0
    is_free: int = 0


class ChapterCreate(ChapterBase):
    course_id: int
    parent_id: Optional[int] = None


class ChapterResponse(ChapterBase):
    id: int
    course_id: int
    parent_id: Optional[int] = None
    create_time: datetime

    class Config:
        from_attributes = True


class QuestionBase(BaseModel):
    question: str
    question_type: str
    options: Optional[str] = None
    answer: str
    explanation: Optional[str] = None
    difficulty: str = "medium"
    score: int = 10


class QuestionCreate(QuestionBase):
    course_id: Optional[int] = None
    chapter_id: Optional[int] = None


class QuestionResponse(QuestionBase):
    id: int
    course_id: Optional[int] = None
    chapter_id: Optional[int] = None
    creator_id: int
    create_time: datetime

    class Config:
        from_attributes = True


class PracticeSubmit(BaseModel):
    question_id: int
    user_answer: str


class PracticeResponse(BaseModel):
    is_correct: bool
    score: int
    correct_answer: str
    explanation: Optional[str] = None
