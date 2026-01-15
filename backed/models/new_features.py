"""
新功能数据模型
包含：学习进度、错题本、笔记、通知、统计、打卡、成就
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, Enum, SmallInteger, DECIMAL, Boolean, JSON, Date, Float
from sqlalchemy.sql import func
from database import Base
import enum


class NotificationType(str, enum.Enum):
    system = "system"
    course = "course"
    assignment = "assignment"
    reminder = "reminder"
    achievement = "achievement"


class NoteType(str, enum.Enum):
    text = "text"
    mindmap = "mindmap"
    summary = "summary"
    question = "question"


class AchievementConditionType(str, enum.Enum):
    study_days = "study_days"
    study_hours = "study_hours"
    course_count = "course_count"
    practice_count = "practice_count"
    perfect_score = "perfect_score"


# 学习进度详细记录
class LearningProgressDetail(Base):
    __tablename__ = "learning_progress_detail"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    course_id = Column(Integer, nullable=False, index=True)
    chapter_id = Column(Integer, index=True)
    duration = Column(Integer, default=0, comment="学习时长(秒)")
    progress = Column(DECIMAL(5, 2), default=0.00, comment="进度百分比")
    is_completed = Column(SmallInteger, default=0, comment="是否完成")
    last_position = Column(Integer, default=0, comment="最后观看位置")
    create_time = Column(DateTime, nullable=False, server_default=func.now())
    update_time = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())


# 错题本
class WrongQuestionBook(Base):
    __tablename__ = "wrong_question_book"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    question_id = Column(Integer, nullable=True, index=True, comment="题目ID，动态生成的题目为NULL")
    wrong_answer = Column(Text, comment="错误答案")
    is_mastered = Column(SmallInteger, default=0, index=True, comment="是否已掌握")
    wrong_count = Column(Integer, default=1, comment="错误次数")
    last_practice_time = Column(DateTime, comment="最后练习时间")
    note = Column(Text, comment="笔记")
    # 动态题目字段（当question_id为NULL时使用）
    question_text = Column(Text, comment="题目内容（动态生成）")
    question_type = Column(String(50), comment="题型（动态生成）")
    options = Column(JSON, comment="选项（动态生成）")
    correct_answer = Column(Text, comment="正确答案（动态生成）")
    explanation = Column(Text, comment="解析（动态生成）")
    course_id = Column(Integer, index=True, comment="课程ID")
    chapter_id = Column(Integer, comment="章节ID")
    # AI增强字段
    weakness_analysis = Column(JSON, comment="薄弱点分析")
    socratic_session_id = Column(String(50), comment="苏格拉底引导会话ID")
    review_plan_id = Column(String(50), comment="复习计划ID")
    similar_questions = Column(JSON, comment="相似题目ID列表")
    create_time = Column(DateTime, nullable=False, server_default=func.now())
    update_time = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())


# 学习笔记
class StudyNote(Base):
    __tablename__ = "study_notes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    course_id = Column(Integer, index=True)
    chapter_id = Column(Integer)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    note_type = Column(Enum(NoteType), default=NoteType.text)
    is_public = Column(SmallInteger, default=0, index=True)
    is_ai_generated = Column(SmallInteger, default=0)
    tags = Column(String(500))
    # AI增强字段
    summary = Column(Text, comment="AI摘要")
    ai_tags = Column(JSON, comment="AI生成的标签")
    mindmap_id = Column(Integer, comment="关联思维导图ID")
    optimized_content = Column(Text, comment="优化后内容")
    create_time = Column(DateTime, nullable=False, server_default=func.now())
    update_time = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())


# 通知
class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    type = Column(Enum(NotificationType), default=NotificationType.system, index=True)
    priority = Column(SmallInteger, default=0)
    is_read = Column(SmallInteger, default=0, index=True)
    link_url = Column(String(500))
    extra_data = Column(JSON)
    create_time = Column(DateTime, nullable=False, server_default=func.now(), index=True)


# 学习统计
class LearningStatistics(Base):
    __tablename__ = "learning_statistics"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    stat_date = Column(Date, nullable=False, index=True)
    study_duration = Column(Integer, default=0, comment="学习时长(秒)")
    chat_count = Column(Integer, default=0)
    practice_count = Column(Integer, default=0)
    practice_correct_rate = Column(DECIMAL(5, 2), default=0.00)
    note_count = Column(Integer, default=0)
    course_progress = Column(JSON)
    create_time = Column(DateTime, nullable=False, server_default=func.now())
    update_time = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())


# 学习打卡
class StudyCheckin(Base):
    __tablename__ = "study_checkin"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    checkin_date = Column(Date, nullable=False, index=True)
    study_duration = Column(Integer, default=0)
    note = Column(String(500))
    create_time = Column(DateTime, nullable=False, server_default=func.now())


# 学习成就
class Achievement(Base):
    __tablename__ = "achievements"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    icon = Column(String(200))
    condition_type = Column(Enum(AchievementConditionType))
    condition_value = Column(Integer, default=0)
    reward_points = Column(Integer, default=0)
    create_time = Column(DateTime, nullable=False, server_default=func.now())


# 用户成就关联
class UserAchievement(Base):
    __tablename__ = "user_achievements"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    achievement_id = Column(Integer, nullable=False, index=True)
    achieved_time = Column(DateTime, nullable=False, server_default=func.now())
    progress = Column(Integer, default=0)
