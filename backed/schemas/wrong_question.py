"""
错题本相关 Schemas
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class WrongQuestionBookBase(BaseModel):
    question_id: int = Field(..., description="题目ID")
    note: Optional[str] = Field(None, description="笔记")


class WrongQuestionBookCreate(WrongQuestionBookBase):
    wrong_answer: Optional[str] = Field(None, description="错误答案")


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
