from sqlalchemy import Column, Integer, String, Text, DateTime, Enum, SmallInteger, DECIMAL, BigInteger, Float, JSON
from sqlalchemy.sql import func
from database import Base
import enum


class UserRole(str, enum.Enum):
    student = "student"
    teacher = "teacher"
    admin = "admin"


class User(Base):
    __tablename__ = "user"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    password = Column(String(255), nullable=False)
    username = Column(String(50), nullable=False)
    role = Column(Enum(UserRole), nullable=False, default=UserRole.student)
    avatar = Column(String(255))
    phone = Column(String(20))
    status = Column(SmallInteger, nullable=False, default=1)
    last_login_time = Column(DateTime)
    create_time = Column(DateTime, nullable=False, server_default=func.now())
    update_time = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())


class ChatHistory(Base):
    __tablename__ = "chat_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    session_id = Column(String(100), index=True)
    conversation_id = Column(String(100), index=True, comment="对话会话ID")
    role = Column(Enum('user', 'assistant', 'system'), default='user', comment="消息角色")
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    course_id = Column(Integer)
    chapter_id = Column(Integer)
    kb_references = Column(Text)
    citations_json = Column(JSON, comment="引用来源JSON")
    trace_id = Column(String(100), comment="追踪ID")
    tokens_used = Column(Integer, default=0)
    response_time = Column(Integer, default=0)
    create_time = Column(DateTime, nullable=False, server_default=func.now(), index=True)


class KBDocument(Base):
    __tablename__ = "kb_document"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_url = Column(String(500), nullable=False)
    file_type = Column(String(50), nullable=False)
    file_size = Column(BigInteger, default=0)
    category = Column(String(100))
    vector_index = Column(String(255))
    chunk_count = Column(Integer, default=0)
    upload_user_id = Column(Integer, nullable=False, index=True)
    course_id = Column(Integer, index=True)
    status = Column(SmallInteger, nullable=False, default=1, index=True)
    description = Column(Text)
    create_time = Column(DateTime, nullable=False, server_default=func.now())
    update_time = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())


class Course(Base):
    __tablename__ = "course"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text)
    cover_image = Column(String(500))
    teacher_id = Column(Integer, nullable=False, index=True)
    category = Column(String(100))
    level = Column(Enum('beginner', 'intermediate', 'advanced'), default='beginner')
    status = Column(SmallInteger, nullable=False, default=1, index=True)
    student_count = Column(Integer, default=0)
    view_count = Column(Integer, default=0)
    create_time = Column(DateTime, nullable=False, server_default=func.now())
    update_time = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())


class Chapter(Base):
    __tablename__ = "chapter"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, nullable=False, index=True)
    parent_id = Column(Integer, index=True)
    title = Column(String(200), nullable=False)
    content = Column(Text)
    video_url = Column(String(500))
    attachment_urls = Column(Text)
    sort_order = Column(Integer, default=0, index=True)
    duration = Column(Integer, default=0)
    is_free = Column(SmallInteger, default=0)
    create_time = Column(DateTime, nullable=False, server_default=func.now())
    update_time = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())


class UserCourse(Base):
    __tablename__ = "user_course"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    course_id = Column(Integer, nullable=False, index=True)
    progress = Column(DECIMAL(5, 2), default=0.00, comment="学习进度(%)")
    last_learn_chapter_id = Column(Integer, comment="最后学习章节ID")
    total_study_time = Column(Integer, default=0, comment="总学习时长(秒)")
    enroll_time = Column(DateTime, nullable=False, server_default=func.now())
    last_study_time = Column(DateTime)
    create_time = Column(DateTime, nullable=False, server_default=func.now())
    update_time = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())


class QuestionBank(Base):
    __tablename__ = "question_bank"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, index=True)
    chapter_id = Column(Integer, index=True)
    question_type = Column(Enum('single_choice', 'multiple_choice', 'fill_blank', 'short_answer'), nullable=False)
    question = Column(Text, nullable=False)
    options = Column(Text)
    answer = Column(Text, nullable=False)
    explanation = Column(Text)
    difficulty = Column(Enum('easy', 'medium', 'hard'), default='medium', index=True)
    score = Column(Integer, default=10)
    creator_id = Column(Integer, nullable=False)
    create_time = Column(DateTime, nullable=False, server_default=func.now())
    update_time = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())


class PracticeRecord(Base):
    __tablename__ = "practice_record"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    question_id = Column(Integer, nullable=False, index=True)
    user_answer = Column(Text)
    is_correct = Column(SmallInteger)
    score = Column(Integer, default=0)
    time_spent = Column(Integer, default=0)
    create_time = Column(DateTime, nullable=False, server_default=func.now(), index=True)


class Announcement(Base):
    __tablename__ = "announcement"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    type = Column(Enum('system', 'course', 'event'), default='system', index=True)
    priority = Column(SmallInteger, default=0)
    publisher_id = Column(Integer, nullable=False)
    status = Column(SmallInteger, nullable=False, default=1, index=True)
    publish_time = Column(DateTime)
    create_time = Column(DateTime, nullable=False, server_default=func.now())


class VerificationCode(Base):
    __tablename__ = "verification_code"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(100), nullable=False, index=True)
    code = Column(String(10), nullable=False, index=True)
    type = Column(Enum('register', 'reset_password', 'login'), nullable=False)
    used = Column(SmallInteger, default=0)
    expire_time = Column(DateTime, nullable=False)
    create_time = Column(DateTime, nullable=False, server_default=func.now())


# ==================== Agentic RAG 新增模型 ====================

class UserProfile(Base):
    """用户学习画像"""
    __tablename__ = "user_profile"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, unique=True, index=True)
    preferences = Column(JSON, comment="学习偏好：节奏、语言、例子/公式等")
    learning_style = Column(String(50), comment="学习风格：visual/auditory/kinesthetic")
    difficulty_preference = Column(Enum('easy', 'medium', 'hard'), default='medium')
    create_time = Column(DateTime, nullable=False, server_default=func.now())
    update_time = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())


class LearningProgress(Base):
    """学习进度和掌握度"""
    __tablename__ = "learning_progress"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    course_id = Column(Integer, nullable=False, index=True)
    chapter_id = Column(Integer, index=True)
    mastery_score = Column(Float, default=0.0, comment="掌握度 0-1")
    weak_concepts = Column(JSON, comment="薄弱知识点列表")
    last_practiced_at = Column(DateTime)
    confidence = Column(Float, default=0.5, comment="学习信心 0-1")
    total_attempts = Column(Integer, default=0)
    correct_attempts = Column(Integer, default=0)
    create_time = Column(DateTime, nullable=False, server_default=func.now())
    update_time = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())


class QuizAttempt(Base):
    """答题记录"""
    __tablename__ = "quiz_attempt"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    question_id = Column(Integer, index=True, comment="题库题目ID")
    generated_question = Column(Text, comment="AI生成的题目")
    user_answer = Column(Text, nullable=False)
    correct_answer = Column(Text)
    is_correct = Column(SmallInteger, comment="0=错误, 1=正确, 2=部分正确")
    score = Column(Float, default=0.0)
    feedback = Column(Text, comment="AI批改反馈")
    time_spent = Column(Integer, default=0, comment="答题用时(秒)")
    course_id = Column(Integer, index=True)
    chapter_id = Column(Integer, index=True)
    create_time = Column(DateTime, nullable=False, server_default=func.now())


class DocumentChunk(Base):
    """文档切片（用于RAG检索）"""
    __tablename__ = "document_chunk"

    id = Column(Integer, primary_key=True, index=True)
    doc_id = Column(Integer, nullable=False, index=True, comment="关联kb_document")
    course_id = Column(Integer, index=True)
    chapter_id = Column(Integer, index=True)
    chunk_id = Column(Integer, nullable=False, comment="切片序号")
    content = Column(Text, nullable=False)
    text_hash = Column(String(64), index=True, comment="内容hash用于去重")
    page_start = Column(Integer, comment="PDF起始页")
    page_end = Column(Integer, comment="PDF结束页")
    section_title = Column(String(500), comment="章节标题")
    source_name = Column(String(255), nullable=False, comment="文件名")
    extra_metadata = Column(JSON, comment="其他元数据")
    vector_id = Column(String(100), comment="向量数据库ID")
    create_time = Column(DateTime, nullable=False, server_default=func.now())


# ==================== Blog Generation 新增模型 ====================

class BlogPost(Base):
    """博客文章"""
    __tablename__ = "blog_post"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    conversation_id = Column(String(100), index=True, comment="关联对话ID")
    source_type = Column(Enum('chat', 'quiz_attempt', 'study_session', 'custom'), nullable=False, comment="来源类型")
    source_ref_id = Column(Integer, comment="来源记录ID")
    blog_type = Column(Enum('study_notes', 'wrong_answer_review', 'custom'), nullable=False, index=True, comment="博客类型")
    title = Column(String(500), nullable=False)
    status = Column(Enum('draft', 'published'), default='draft', nullable=False, index=True)
    content_md = Column(Text, nullable=False, comment="Markdown内容")
    citations_json = Column(JSON, comment="引用来源JSON数组")
    trace_id = Column(String(100), comment="生成追踪ID")
    generation_params = Column(JSON, comment="生成参数(length/style/language)")
    published_at = Column(DateTime)
    create_time = Column(DateTime, nullable=False, server_default=func.now())
    update_time = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())


class BlogRevision(Base):
    """博客修订历史"""
    __tablename__ = "blog_revision"

    id = Column(Integer, primary_key=True, index=True)
    blog_id = Column(Integer, nullable=False, index=True)
    version = Column(Integer, nullable=False)
    title = Column(String(500), nullable=False)
    content_md = Column(Text, nullable=False)
    citations_json = Column(JSON)
    revision_note = Column(Text, comment="修订说明")
    create_time = Column(DateTime, nullable=False, server_default=func.now())


class PodcastEpisode(Base):
    """播客节目"""
    __tablename__ = "podcast_episode"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    source_type = Column(Enum('chat', 'attempt', 'blog', 'custom'), nullable=False, comment="来源类型")
    source_ref_id = Column(String(100), comment="来源记录ID")
    title = Column(String(500), nullable=False)
    script_md = Column(Text, nullable=False, comment="播客稿Markdown")
    script_plain = Column(Text, nullable=False, comment="播客稿纯文本用于朗读")
    duration_est_sec = Column(Integer, default=0, comment="估算时长秒")
    voice = Column(String(50), comment="语音选择")
    status = Column(Enum('draft', 'ready'), default='draft', nullable=False, index=True)
    meta_json = Column(JSON, comment="元数据JSON(音色、音频URL等)")
    create_time = Column(DateTime, nullable=False, server_default=func.now())
    update_time = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())


class RoleplaySession(Base):
    """角色扮演会话"""
    __tablename__ = "roleplay_session"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), unique=True, nullable=False, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    mode = Column(Enum('teacher_followup', 'defense'), nullable=False, comment="模式")
    topic = Column(String(500), comment="主题")
    course_id = Column(Integer, comment="课程ID")
    chapter_id = Column(Integer, comment="章节ID")
    state_json = Column(JSON, comment="状态JSON")
    round_index = Column(Integer, default=1, comment="当前轮次")
    max_rounds = Column(Integer, default=4, comment="最大轮次")
    is_done = Column(SmallInteger, default=0, comment="是否完成")
    create_time = Column(DateTime, nullable=False, server_default=func.now())
    update_time = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())


class RoleplayTurn(Base):
    """角色扮演对话轮次"""
    __tablename__ = "roleplay_turn"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), nullable=False, index=True)
    role = Column(Enum('user', 'assistant'), nullable=False, comment="角色")
    content = Column(Text, nullable=False, comment="内容")
    citations_json = Column(JSON, comment="引用来源JSON")
    rubric_json = Column(JSON, comment="评分JSON")
    trace_id = Column(String(100), comment="追踪ID")
    create_time = Column(DateTime, nullable=False, server_default=func.now())


class ConceptNode(Base):
    """概念节点"""
    __tablename__ = "concept_node"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, index=True)
    course_id = Column(Integer, index=True)
    chapter_id = Column(Integer, index=True)
    definition = Column(Text, comment="定义")
    misconceptions_json = Column(JSON, comment="常见误区JSON")
    example_questions_json = Column(JSON, comment="典型例题JSON")
    create_time = Column(DateTime, nullable=False, server_default=func.now())


class ConceptEdge(Base):
    """概念关系边"""
    __tablename__ = "concept_edge"

    id = Column(Integer, primary_key=True, index=True)
    source_id = Column(Integer, nullable=False, index=True)
    target_id = Column(Integer, nullable=False, index=True)
    relation_type = Column(Enum('related_to', 'prerequisite', 'similar'), nullable=False, comment="关系类型")
    weight = Column(Float, default=1.0, comment="权重")
    create_time = Column(DateTime, nullable=False, server_default=func.now())


# ==================== 新增功能模型 ====================
# 从 new_features.py 导入新功能的数据模型
from models.new_features import (
    LearningProgressDetail,
    WrongQuestionBook,
    StudyNote,
    Notification,
    LearningStatistics,
    StudyCheckin,
    Achievement,
    UserAchievement,
    NotificationType,
    NoteType,
    AchievementConditionType
)

# ==================== 漫画生成功能 ====================
from models.comic import (
    ComicGeneration,
    ComicTemplate,
    ComicStyle
)
