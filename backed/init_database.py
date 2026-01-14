"""
AI智能助教系统 - 数据库初始化脚本
整合所有数据库表的创建，一键初始化完整数据库

执行方式：python init_database.py
"""
import pymysql
from config import settings

def parse_database_url(db_url: str) -> dict:
    """解析数据库连接字符串"""
    # mysql+pymysql://root:123456@localhost:3306/ai_teacher
    parts = db_url.replace('mysql+pymysql://', '').split('@')
    user_pass = parts[0].split(':')
    host_db = parts[1].split('/')
    host_port = host_db[0].split(':')

    return {
        'user': user_pass[0],
        'password': user_pass[1],
        'host': host_port[0],
        'port': int(host_port[1]) if len(host_port) > 1 else 3306,
        'database': host_db[1]
    }

def get_all_tables() -> dict:
    """获取所有表定义"""
    return {
        # ==================== 基础系统表 ====================
        'user': """
            CREATE TABLE IF NOT EXISTS `user` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `email` VARCHAR(100) NOT NULL UNIQUE,
                `password` VARCHAR(255) NOT NULL,
                `username` VARCHAR(50) NOT NULL,
                `role` ENUM('student', 'teacher', 'admin') NOT NULL DEFAULT 'student',
                `avatar` VARCHAR(255),
                `phone` VARCHAR(20),
                `status` SMALLINT NOT NULL DEFAULT 1,
                `last_login_time` DATETIME,
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX `idx_email` (`email`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户表'
        """,

        'verification_code': """
            CREATE TABLE IF NOT EXISTS `verification_code` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `email` VARCHAR(100) NOT NULL,
                `code` VARCHAR(10) NOT NULL,
                `type` ENUM('register', 'reset_password', 'login') NOT NULL,
                `used` SMALLINT DEFAULT 0,
                `expire_time` DATETIME NOT NULL,
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX `idx_email` (`email`),
                INDEX `idx_code` (`code`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='验证码表'
        """,

        'announcement': """
            CREATE TABLE IF NOT EXISTS `announcement` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `title` VARCHAR(200) NOT NULL,
                `content` TEXT NOT NULL,
                `type` ENUM('system', 'course', 'event') DEFAULT 'system',
                `priority` SMALLINT DEFAULT 0,
                `publisher_id` INT NOT NULL,
                `status` SMALLINT NOT NULL DEFAULT 1,
                `publish_time` DATETIME,
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX `idx_type` (`type`),
                INDEX `idx_status` (`status`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='公告表'
        """,

        # ==================== 课程相关表 ====================
        'course': """
            CREATE TABLE IF NOT EXISTS `course` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `title` VARCHAR(200) NOT NULL,
                `description` TEXT,
                `cover_image` VARCHAR(500),
                `teacher_id` INT NOT NULL,
                `category` VARCHAR(100),
                `level` ENUM('beginner', 'intermediate', 'advanced') DEFAULT 'beginner',
                `status` SMALLINT NOT NULL DEFAULT 1,
                `student_count` INT DEFAULT 0,
                `view_count` INT DEFAULT 0,
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX `idx_teacher_id` (`teacher_id`),
                INDEX `idx_status` (`status`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='课程表'
        """,

        'chapter': """
            CREATE TABLE IF NOT EXISTS `chapter` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `course_id` INT NOT NULL,
                `parent_id` INT,
                `title` VARCHAR(200) NOT NULL,
                `content` TEXT,
                `video_url` VARCHAR(500),
                `attachment_urls` TEXT,
                `sort_order` INT DEFAULT 0,
                `duration` INT DEFAULT 0,
                `is_free` SMALLINT DEFAULT 0,
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX `idx_course_id` (`course_id`),
                INDEX `idx_parent_id` (`parent_id`),
                INDEX `idx_sort_order` (`sort_order`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='章节表'
        """,

        'question_bank': """
            CREATE TABLE IF NOT EXISTS `question_bank` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `course_id` INT,
                `chapter_id` INT,
                `question_type` ENUM('single_choice', 'multiple_choice', 'fill_blank', 'short_answer') NOT NULL,
                `question` TEXT NOT NULL,
                `options` TEXT,
                `answer` TEXT NOT NULL,
                `explanation` TEXT,
                `difficulty` ENUM('easy', 'medium', 'hard') DEFAULT 'medium',
                `score` INT DEFAULT 10,
                `creator_id` INT NOT NULL,
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX `idx_course_id` (`course_id`),
                INDEX `idx_chapter_id` (`chapter_id`),
                INDEX `idx_difficulty` (`difficulty`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='题库表'
        """,

        # ==================== 知识库相关表 ====================
        'kb_document': """
            CREATE TABLE IF NOT EXISTS `kb_document` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `title` VARCHAR(255) NOT NULL,
                `file_name` VARCHAR(255) NOT NULL,
                `file_url` VARCHAR(500) NOT NULL,
                `file_type` VARCHAR(50) NOT NULL,
                `file_size` BIGINT DEFAULT 0,
                `category` VARCHAR(100),
                `vector_index` VARCHAR(255),
                `chunk_count` INT DEFAULT 0,
                `upload_user_id` INT NOT NULL,
                `course_id` INT,
                `status` SMALLINT NOT NULL DEFAULT 1,
                `description` TEXT,
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX `idx_upload_user_id` (`upload_user_id`),
                INDEX `idx_course_id` (`course_id`),
                INDEX `idx_status` (`status`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='知识库文档表'
        """,

        'document_chunk': """
            CREATE TABLE IF NOT EXISTS `document_chunk` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `doc_id` INT NOT NULL COMMENT '关联kb_document',
                `course_id` INT,
                `chapter_id` INT,
                `chunk_id` INT NOT NULL COMMENT '切片序号',
                `content` TEXT NOT NULL,
                `text_hash` VARCHAR(64) COMMENT '内容hash用于去重',
                `page_start` INT COMMENT 'PDF起始页',
                `page_end` INT COMMENT 'PDF结束页',
                `section_title` VARCHAR(500) COMMENT '章节标题',
                `source_name` VARCHAR(255) NOT NULL COMMENT '文件名',
                `extra_metadata` JSON COMMENT '其他元数据',
                `vector_id` VARCHAR(100) COMMENT '向量数据库ID',
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX `idx_doc_id` (`doc_id`),
                INDEX `idx_course_chapter` (`course_id`, `chapter_id`),
                INDEX `idx_text_hash` (`text_hash`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='文档切片表(RAG检索)'
        """,

        # ==================== 对话历史表 ====================
        'chat_history': """
            CREATE TABLE IF NOT EXISTS `chat_history` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `user_id` INT NOT NULL,
                `session_id` VARCHAR(100),
                `conversation_id` VARCHAR(100) COMMENT '对话会话ID',
                `role` ENUM('user', 'assistant', 'system') DEFAULT 'user' COMMENT '消息角色',
                `question` TEXT NOT NULL,
                `answer` TEXT NOT NULL,
                `course_id` INT,
                `chapter_id` INT,
                `kb_references` TEXT,
                `citations_json` JSON COMMENT '引用来源JSON',
                `trace_id` VARCHAR(100) COMMENT '追踪ID',
                `tokens_used` INT DEFAULT 0,
                `response_time` INT DEFAULT 0,
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX `idx_user_id` (`user_id`),
                INDEX `idx_session_id` (`session_id`),
                INDEX `idx_conversation_id` (`conversation_id`),
                INDEX `idx_create_time` (`create_time`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='对话历史表'
        """,

        # ==================== 用户学习相关表 ====================
        'user_profile': """
            CREATE TABLE IF NOT EXISTS `user_profile` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `user_id` INT NOT NULL UNIQUE,
                `preferences` JSON COMMENT '学习偏好：节奏、语言、例子/公式等',
                `learning_style` VARCHAR(50) COMMENT '学习风格：visual/auditory/kinesthetic',
                `difficulty_preference` ENUM('easy', 'medium', 'hard') DEFAULT 'medium',
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX `idx_user_id` (`user_id`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户学习画像'
        """,

        'learning_progress': """
            CREATE TABLE IF NOT EXISTS `learning_progress` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `user_id` INT NOT NULL,
                `course_id` INT NOT NULL,
                `chapter_id` INT,
                `mastery_score` FLOAT DEFAULT 0.0 COMMENT '掌握度 0-1',
                `weak_concepts` JSON COMMENT '薄弱知识点列表',
                `last_practiced_at` DATETIME,
                `confidence` FLOAT DEFAULT 0.5 COMMENT '学习信心 0-1',
                `total_attempts` INT DEFAULT 0,
                `correct_attempts` INT DEFAULT 0,
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX `idx_user_course` (`user_id`, `course_id`),
                INDEX `idx_chapter` (`chapter_id`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='学习进度和掌握度'
        """,

        'quiz_attempt': """
            CREATE TABLE IF NOT EXISTS `quiz_attempt` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `user_id` INT NOT NULL,
                `question_id` INT COMMENT '题库题目ID',
                `generated_question` TEXT COMMENT 'AI生成的题目',
                `user_answer` TEXT NOT NULL,
                `correct_answer` TEXT,
                `is_correct` SMALLINT COMMENT '0=错误, 1=正确, 2=部分正确',
                `score` FLOAT DEFAULT 0.0,
                `feedback` TEXT COMMENT 'AI批改反馈',
                `time_spent` INT DEFAULT 0 COMMENT '答题用时(秒)',
                `course_id` INT,
                `chapter_id` INT,
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX `idx_user_id` (`user_id`),
                INDEX `idx_question_id` (`question_id`),
                INDEX `idx_course_chapter` (`course_id`, `chapter_id`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='答题记录'
        """,

        # ==================== 博客相关表 ====================
        'blog_post': """
            CREATE TABLE IF NOT EXISTS `blog_post` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `user_id` INT NOT NULL,
                `conversation_id` VARCHAR(100) COMMENT '关联对话ID',
                `source_type` ENUM('chat', 'quiz_attempt', 'study_session', 'custom') NOT NULL COMMENT '来源类型',
                `source_ref_id` INT COMMENT '来源记录ID',
                `blog_type` VARCHAR(50) NOT NULL COMMENT '博客类型',
                `title` VARCHAR(500) NOT NULL,
                `status` ENUM('draft', 'published') DEFAULT 'draft' NOT NULL,
                `content_md` TEXT NOT NULL COMMENT 'Markdown内容',
                `citations_json` JSON COMMENT '引用来源JSON数组',
                `trace_id` VARCHAR(100) COMMENT '生成追踪ID',
                `generation_params` JSON COMMENT '生成参数(length/style/language)',
                `published_at` DATETIME,
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX `idx_user_id` (`user_id`),
                INDEX `idx_conversation_id` (`conversation_id`),
                INDEX `idx_blog_type` (`blog_type`),
                INDEX `idx_status` (`status`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='博客文章'
        """,

        'blog_revision': """
            CREATE TABLE IF NOT EXISTS `blog_revision` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `blog_id` INT NOT NULL,
                `version` INT NOT NULL,
                `title` VARCHAR(500) NOT NULL,
                `content_md` TEXT NOT NULL,
                `citations_json` JSON,
                `revision_note` TEXT COMMENT '修订说明',
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX `idx_blog_id` (`blog_id`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='博客修订历史'
        """,

        # ==================== 播客相关表 ====================
        'podcast_episode': """
            CREATE TABLE IF NOT EXISTS `podcast_episode` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `user_id` INT NOT NULL,
                `source_type` ENUM('chat', 'attempt', 'blog', 'custom') NOT NULL COMMENT '来源类型',
                `source_ref_id` VARCHAR(100) COMMENT '来源记录ID',
                `title` VARCHAR(500) NOT NULL,
                `script_md` TEXT NOT NULL COMMENT '播客稿Markdown',
                `script_plain` TEXT NOT NULL COMMENT '播客稿纯文本用于朗读',
                `duration_est_sec` INT DEFAULT 0 COMMENT '估算时长秒',
                `voice` VARCHAR(50) COMMENT '语音选择',
                `status` ENUM('draft', 'ready') DEFAULT 'draft' NOT NULL,
                `meta_json` JSON COMMENT '元数据JSON(音色、音频URL等)',
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX `idx_user_id` (`user_id`),
                INDEX `idx_status` (`status`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='播客节目'
        """,

        # ==================== 角色扮演相关表 ====================
        'roleplay_session': """
            CREATE TABLE IF NOT EXISTS `roleplay_session` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `session_id` VARCHAR(100) NOT NULL UNIQUE COMMENT '会话ID',
                `user_id` INT NOT NULL COMMENT '用户ID',
                `mode` ENUM('teacher_followup', 'defense') NOT NULL COMMENT '模式',
                `topic` VARCHAR(500) COMMENT '主题',
                `course_id` INT COMMENT '课程ID',
                `chapter_id` INT COMMENT '章节ID',
                `state_json` JSON COMMENT '状态JSON',
                `round_index` INT DEFAULT 1 COMMENT '当前轮次',
                `max_rounds` INT DEFAULT 4 COMMENT '最大轮次',
                `is_done` SMALLINT DEFAULT 0 COMMENT '是否完成',
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX `idx_session_id` (`session_id`),
                INDEX `idx_user_id` (`user_id`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='角色扮演会话'
        """,

        'roleplay_turn': """
            CREATE TABLE IF NOT EXISTS `roleplay_turn` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `session_id` VARCHAR(100) NOT NULL COMMENT '会话ID',
                `role` ENUM('user', 'assistant') NOT NULL COMMENT '角色',
                `content` TEXT NOT NULL COMMENT '内容',
                `citations_json` JSON COMMENT '引用来源JSON',
                `rubric_json` JSON COMMENT '评分JSON',
                `trace_id` VARCHAR(100) COMMENT '追踪ID',
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX `idx_session_id` (`session_id`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='角色扮演对话轮次'
        """,

        # ==================== 知识图谱相关表 ====================
        'concept_node': """
            CREATE TABLE IF NOT EXISTS `concept_node` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `name` VARCHAR(200) NOT NULL COMMENT '概念名称',
                `course_id` INT COMMENT '课程ID',
                `chapter_id` INT COMMENT '章节ID',
                `definition` TEXT COMMENT '定义',
                `misconceptions_json` JSON COMMENT '常见误区JSON',
                `example_questions_json` JSON COMMENT '典型例题JSON',
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX `idx_name` (`name`),
                INDEX `idx_course_id` (`course_id`),
                INDEX `idx_chapter_id` (`chapter_id`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='概念节点'
        """,

        'concept_edge': """
            CREATE TABLE IF NOT EXISTS `concept_edge` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `source_id` INT NOT NULL COMMENT '源节点ID',
                `target_id` INT NOT NULL COMMENT '目标节点ID',
                `relation_type` ENUM('related_to', 'prerequisite', 'similar') NOT NULL COMMENT '关系类型',
                `weight` FLOAT DEFAULT 1.0 COMMENT '权重',
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX `idx_source_id` (`source_id`),
                INDEX `idx_target_id` (`target_id`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='概念关系边'
        """,

        # ==================== 用户课程关联表 ====================
        'user_course': """
            CREATE TABLE IF NOT EXISTS `user_course` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `user_id` INT NOT NULL,
                `course_id` INT NOT NULL,
                `progress` DECIMAL(5,2) DEFAULT 0.00 COMMENT '学习进度(%)',
                `last_learn_chapter_id` INT COMMENT '最后学习章节ID',
                `total_study_time` INT DEFAULT 0 COMMENT '总学习时长(秒)',
                `enroll_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                `last_study_time` DATETIME,
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX `idx_user_id` (`user_id`),
                INDEX `idx_course_id` (`course_id`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户课程关联表'
        """,

        'practice_record': """
            CREATE TABLE IF NOT EXISTS `practice_record` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `user_id` INT NOT NULL,
                `question_id` INT NOT NULL,
                `user_answer` TEXT,
                `is_correct` SMALLINT,
                `score` INT DEFAULT 0,
                `time_spent` INT DEFAULT 0,
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX `idx_user_id` (`user_id`),
                INDEX `idx_question_id` (`question_id`),
                INDEX `idx_create_time` (`create_time`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='练习记录表'
        """,

        # ==================== 新功能表 (new_features.py) ====================
        'learning_progress_detail': """
            CREATE TABLE IF NOT EXISTS `learning_progress_detail` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `user_id` INT NOT NULL,
                `course_id` INT NOT NULL,
                `chapter_id` INT,
                `duration` INT DEFAULT 0 COMMENT '学习时长(秒)',
                `progress` DECIMAL(5,2) DEFAULT 0.00 COMMENT '进度百分比',
                `is_completed` SMALLINT DEFAULT 0 COMMENT '是否完成',
                `last_position` INT DEFAULT 0 COMMENT '最后观看位置',
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX `idx_user_id` (`user_id`),
                INDEX `idx_course_id` (`course_id`),
                INDEX `idx_chapter_id` (`chapter_id`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='学习进度详细记录'
        """,

        'wrong_question_book': """
            CREATE TABLE IF NOT EXISTS `wrong_question_book` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `user_id` INT NOT NULL,
                `question_id` INT NOT NULL,
                `wrong_answer` TEXT COMMENT '错误答案',
                `is_mastered` SMALLINT DEFAULT 0 COMMENT '是否已掌握',
                `wrong_count` INT DEFAULT 1 COMMENT '错误次数',
                `last_practice_time` DATETIME COMMENT '最后练习时间',
                `note` TEXT COMMENT '笔记',
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX `idx_user_id` (`user_id`),
                INDEX `idx_question_id` (`question_id`),
                INDEX `idx_is_mastered` (`is_mastered`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='错题本'
        """,

        'study_notes': """
            CREATE TABLE IF NOT EXISTS `study_notes` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `user_id` INT NOT NULL,
                `course_id` INT,
                `chapter_id` INT,
                `title` VARCHAR(200) NOT NULL,
                `content` TEXT NOT NULL,
                `note_type` ENUM('text', 'mindmap', 'summary', 'question') DEFAULT 'text',
                `is_public` SMALLINT DEFAULT 0,
                `is_ai_generated` SMALLINT DEFAULT 0,
                `tags` VARCHAR(500),
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX `idx_user_id` (`user_id`),
                INDEX `idx_course_id` (`course_id`),
                INDEX `idx_is_public` (`is_public`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='学习笔记'
        """,

        'notifications': """
            CREATE TABLE IF NOT EXISTS `notifications` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `user_id` INT NOT NULL,
                `title` VARCHAR(200) NOT NULL,
                `content` TEXT NOT NULL,
                `type` ENUM('system', 'course', 'assignment', 'reminder', 'achievement') DEFAULT 'system',
                `priority` SMALLINT DEFAULT 0,
                `is_read` SMALLINT DEFAULT 0,
                `link_url` VARCHAR(500),
                `extra_data` JSON,
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX `idx_user_id` (`user_id`),
                INDEX `idx_type` (`type`),
                INDEX `idx_is_read` (`is_read`),
                INDEX `idx_create_time` (`create_time`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='通知表'
        """,

        'learning_statistics': """
            CREATE TABLE IF NOT EXISTS `learning_statistics` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `user_id` INT NOT NULL,
                `stat_date` DATE NOT NULL,
                `study_duration` INT DEFAULT 0 COMMENT '学习时长(秒)',
                `chat_count` INT DEFAULT 0,
                `practice_count` INT DEFAULT 0,
                `practice_correct_rate` DECIMAL(5,2) DEFAULT 0.00,
                `note_count` INT DEFAULT 0,
                `course_progress` JSON,
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX `idx_user_id` (`user_id`),
                INDEX `idx_stat_date` (`stat_date`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='学习统计'
        """,

        'study_checkin': """
            CREATE TABLE IF NOT EXISTS `study_checkin` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `user_id` INT NOT NULL,
                `checkin_date` DATE NOT NULL,
                `study_duration` INT DEFAULT 0,
                `note` VARCHAR(500),
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX `idx_user_id` (`user_id`),
                INDEX `idx_checkin_date` (`checkin_date`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='学习打卡'
        """,

        'achievements': """
            CREATE TABLE IF NOT EXISTS `achievements` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `code` VARCHAR(50) NOT NULL UNIQUE,
                `name` VARCHAR(100) NOT NULL,
                `description` TEXT,
                `icon` VARCHAR(200),
                `condition_type` ENUM('study_days', 'study_hours', 'course_count', 'practice_count', 'perfect_score'),
                `condition_value` INT DEFAULT 0,
                `reward_points` INT DEFAULT 0,
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='学习成就'
        """,

        'user_achievements': """
            CREATE TABLE IF NOT EXISTS `user_achievements` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `user_id` INT NOT NULL,
                `achievement_id` INT NOT NULL,
                `achieved_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                `progress` INT DEFAULT 0,
                INDEX `idx_user_id` (`user_id`),
                INDEX `idx_achievement_id` (`achievement_id`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户成就关联'
        """,

        # ==================== 漫画生成表 (comic.py) ====================
        'comic_generation': """
            CREATE TABLE IF NOT EXISTS `comic_generation` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `user_id` INT NOT NULL,
                `knowledge_point` VARCHAR(500) NOT NULL COMMENT '知识点',
                `style` ENUM('doraemon', 'ghibli', 'onepiece', 'cute', 'american', 'watercolor', 'pixel', 'ink') NOT NULL COMMENT '漫画风格',
                `panel_count` INT DEFAULT 4 COMMENT '格数',
                `target_audience` VARCHAR(50) DEFAULT '小学生' COMMENT '目标受众',
                `title` VARCHAR(500) COMMENT '漫画标题',
                `script_json` JSON COMMENT '分镜脚本JSON',
                `image_urls` JSON COMMENT '漫画图片URL列表',
                `final_image_url` VARCHAR(500) COMMENT '合成后的完整漫画URL',
                `status` ENUM('pending', 'generating', 'completed', 'failed') DEFAULT 'pending' COMMENT '生成状态',
                `error_message` TEXT COMMENT '错误信息',
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX `idx_user_id` (`user_id`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='漫画生成记录'
        """,

        'comic_template': """
            CREATE TABLE IF NOT EXISTS `comic_template` (
                `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                `name` VARCHAR(100) NOT NULL COMMENT '模板名称',
                `style` ENUM('doraemon', 'ghibli', 'onepiece', 'cute', 'american', 'watercolor', 'pixel', 'ink') NOT NULL UNIQUE,
                `description` TEXT COMMENT '风格描述',
                `system_prompt` TEXT COMMENT '系统提示词',
                `style_prompt` TEXT COMMENT '风格描述Prompt',
                `negative_prompt` TEXT COMMENT '负面Prompt',
                `example_image` VARCHAR(500) COMMENT '示例图片',
                `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='漫画模板'
        """
    }

def init_database():
    """初始化数据库 - 创建所有表"""
    db_config = parse_database_url(settings.DATABASE_URL)

    print("=" * 70)
    print("AI智能助教系统 - 数据库初始化")
    print("=" * 70)
    print(f"数据库: {db_config['host']}:{db_config['port']}/{db_config['database']}")
    print("=" * 70)

    # 首先尝试创建数据库（如果不存在）
    try:
        conn_no_db = pymysql.connect(
            host=db_config['host'],
            port=db_config['port'],
            user=db_config['user'],
            password=db_config['password'],
            charset='utf8mb4'
        )
        with conn_no_db.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{db_config['database']}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            print(f"\n[OK] 数据库 '{db_config['database']}' 已确认存在")
        conn_no_db.close()
    except Exception as e:
        print(f"[WARN] 创建数据库时出错: {e}")

    # 连接到目标数据库
    conn = pymysql.connect(
        host=db_config['host'],
        port=db_config['port'],
        user=db_config['user'],
        password=db_config['password'],
        database=db_config['database'],
        charset='utf8mb4'
    )

    tables = get_all_tables()
    created_count = 0
    skipped_count = 0
    error_count = 0

    try:
        cursor = conn.cursor()

        print(f"\n共 {len(tables)} 个表需要检查/创建\n")
        print("-" * 70)

        for table_name, create_sql in tables.items():
            # 检查表是否已存在
            cursor.execute("""
                SELECT COUNT(*) FROM information_schema.tables
                WHERE table_schema = %s AND table_name = %s
            """, (db_config['database'], table_name))

            exists = cursor.fetchone()[0] > 0

            if exists:
                print(f"[SKIP] {table_name:25} - 已存在")
                skipped_count += 1
            else:
                try:
                    cursor.execute(create_sql)
                    conn.commit()
                    print(f"[CREATE] {table_name:25} - 创建成功")
                    created_count += 1
                except Exception as e:
                    print(f"[ERROR] {table_name:25} - 创建失败: {e}")
                    error_count += 1
                    conn.rollback()

        # 验证所有表
        print("\n" + "=" * 70)
        print("验证表结构")
        print("=" * 70)

        cursor.execute("""
            SELECT table_name, table_comment
            FROM information_schema.tables
            WHERE table_schema = %s
            ORDER BY table_name
        """, (db_config['database'],))

        existing_tables = cursor.fetchall()
        print(f"\n数据库中共有 {len(existing_tables)} 个表:\n")

        for table_name, comment in existing_tables:
            cursor.execute(f"SELECT COUNT(*) FROM `{table_name}`")
            row_count = cursor.fetchone()[0]
            print(f"  - {table_name:25} ({row_count:5} 行) {comment or ''}")

        # 统计结果
        print("\n" + "=" * 70)
        print("初始化完成")
        print("=" * 70)
        print(f"  新建表: {created_count}")
        print(f"  已存在: {skipped_count}")
        print(f"  失败:   {error_count}")
        print("=" * 70)

        if error_count == 0:
            print("\n[SUCCESS] 数据库初始化成功!")
        else:
            print(f"\n[WARNING] 有 {error_count} 个表创建失败，请检查错误信息")

    except Exception as e:
        print(f"\n[ERROR] 数据库错误: {e}")
        raise
    finally:
        cursor.close()
        conn.close()

def reset_database():
    """重置数据库 - 删除所有表后重新创建（危险操作！）"""
    confirm = input("\n警告：此操作将删除所有数据！输入 'YES' 确认: ")
    if confirm != 'YES':
        print("操作已取消")
        return

    db_config = parse_database_url(settings.DATABASE_URL)

    conn = pymysql.connect(
        host=db_config['host'],
        port=db_config['port'],
        user=db_config['user'],
        password=db_config['password'],
        database=db_config['database'],
        charset='utf8mb4'
    )

    try:
        cursor = conn.cursor()

        # 禁用外键检查
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0")

        # 获取所有表
        cursor.execute("SHOW TABLES")
        tables = cursor.fetchall()

        print(f"\n删除 {len(tables)} 个表...")
        for (table_name,) in tables:
            cursor.execute(f"DROP TABLE IF EXISTS `{table_name}`")
            print(f"  [DROP] {table_name}")

        # 启用外键检查
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
        conn.commit()

        print("\n所有表已删除，开始重新创建...")

    finally:
        cursor.close()
        conn.close()

    # 重新创建所有表
    init_database()

if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == '--reset':
        reset_database()
    else:
        init_database()
        print("\n提示: 使用 'python init_database.py --reset' 可重置数据库（删除所有数据）")
