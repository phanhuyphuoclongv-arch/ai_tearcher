"""
学习进度相关 Schemas
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class LearningProgressDetailBase(BaseModel):
    course_id: int = Field(..., description="课程ID")
    chapter_id: Optional[int] = Field(None, description="章节ID")
    duration: int = Field(0, description="学习时长(秒)")
    progress: float = Field(0.0, description="进度百分比(0-100)")
    is_completed: bool = Field(False, description="是否完成")
    last_position: int = Field(0, description="最后观看位置(秒)")


class LearningProgressDetailCreate(LearningProgressDetailBase):
    pass


class LearningProgressDetailUpdate(BaseModel):
    duration: Optional[int] = None
    progress: Optional[float] = None
    is_completed: Optional[bool] = None
    last_position: Optional[int] = None


class LearningProgressDetailResponse(LearningProgressDetailBase):
    id: int
    user_id: int
    create_time: datetime
    update_time: datetime

    class Config:
        from_attributes = True


class StudyCheckinBase(BaseModel):
    study_duration: int = Field(0, description="学习时长(秒)")
    note: Optional[str] = Field(None, description="打卡备注")


class StudyCheckinCreate(StudyCheckinBase):
    pass


class StudyCheckinResponse(StudyCheckinBase):
    id: int
    user_id: int
    checkin_date: datetime
    create_time: datetime

    class Config:
        from_attributes = True


class CheckinStatsResponse(BaseModel):
    total_checkin_days: int = Field(..., description="总打卡天数")
    continuous_checkin_days: int = Field(..., description="连续打卡天数")
    total_study_hours: float = Field(..., description="总学习时长(小时)")
    today_checked: bool = Field(..., description="今天是否已打卡")
