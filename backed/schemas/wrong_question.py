"""
错题本相关 Schemas
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class WrongQuestionBookBase(BaseModel):
    question_id: Optional[int] = Field(None, description="题目ID（动态生成的题目为NULL）")
    note: Optional[str] = Field(None, description="笔记")


class WrongQuestionBookCreate(WrongQuestionBookBase):
    wrong_answer: Optional[str] = Field(None, description="错误答案")
    # 动态题目字段（当question_id为NULL时使用）
    question_text: Optional[str] = Field(None, description="题目内容（动态生成）")
    question_type: Optional[str] = Field(None, description="题型（动态生成）")
    options: Optional[str] = Field(None, description="选项JSON（动态生成）")
    correct_answer: Optional[str] = Field(None, description="正确答案（动态生成）")
    explanation: Optional[str] = Field(None, description="解析（动态生成）")
    course_id: Optional[int] = Field(None, description="课程ID")
    chapter_id: Optional[int] = Field(None, description="章节ID")


class WrongQuestionBookUpdate(BaseModel):
    is_mastered: Optional[bool] = Field(None, description="是否已掌握")
    note: Optional[str] = Field(None, description="笔记")


class WrongQuestionBookResponse(WrongQuestionBookBase):
    id: int
    user_id: int
    wrong_answer: Optional[str]
    is_mastered: bool
    wrong_count: int
    last_practice_time: Optional[datetime]
    create_time: datetime
    update_time: datetime

    # 扩展信息
    question_text: Optional[str] = None
    question_type: Optional[str] = None
    correct_answer: Optional[str] = None
    explanation: Optional[str] = None

    class Config:
        from_attributes = True


class WrongQuestionStatsResponse(BaseModel):
    total_wrong: int = Field(..., description="总错题数")
    mastered_count: int = Field(..., description="已掌握数量")
    unmastered_count: int = Field(..., description="未掌握数量")
