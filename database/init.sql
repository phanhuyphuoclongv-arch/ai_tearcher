-- ========================================
-- 智能助教系统数据库初始化脚本
-- AI Teacher System Database Initialization
-- ========================================

-- 创建数据库
CREATE DATABASE IF NOT EXISTS ai_teacher DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE ai_teacher;

-- ========================================
-- 用户表 user
-- ========================================
DROP TABLE IF EXISTS `user`;
CREATE TABLE `user` (
  `id` INT AUTO_INCREMENT PRIMARY KEY COMMENT '用户ID',
  `email` VARCHAR(100) NOT NULL UNIQUE COMMENT '邮箱',
  `password` VARCHAR(255) NOT NULL COMMENT '密码(hash)',
  `username` VARCHAR(50) NOT NULL COMMENT '用户名',
  `role` ENUM('student', 'teacher', 'admin') NOT NULL DEFAULT 'student' COMMENT '角色',
  `avatar` VARCHAR(255) DEFAULT NULL COMMENT '头像URL',
  `phone` VARCHAR(20) DEFAULT NULL COMMENT '手机号',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态: 0-禁用 1-启用',
  `last_login_time` DATETIME DEFAULT NULL COMMENT '最后登录时间',
  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  INDEX idx_email (`email`),
  INDEX idx_role (`role`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

-- ========================================
-- 对话记录表 chat_history
-- ========================================
DROP TABLE IF EXISTS `chat_history`;
CREATE TABLE `chat_history` (
  `id` INT AUTO_INCREMENT PRIMARY KEY COMMENT '记录ID',
  `user_id` INT NOT NULL COMMENT '用户ID',
  `session_id` VARCHAR(100) DEFAULT NULL COMMENT '会话ID',
  `question` TEXT NOT NULL COMMENT '用户问题',
  `answer` TEXT NOT NULL COMMENT 'AI回答',
  `course_id` INT DEFAULT NULL COMMENT '关联课程ID',
  `kb_references` TEXT DEFAULT NULL COMMENT '引用的知识库文档(JSON)',
  `tokens_used` INT DEFAULT 0 COMMENT '使用的token数',
  `response_time` INT DEFAULT 0 COMMENT '响应时间(ms)',
  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  INDEX idx_user_id (`user_id`),
  INDEX idx_session_id (`session_id`),
  INDEX idx_create_time (`create_time`),
  FOREIGN KEY (`user_id`) REFERENCES `user`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='对话记录表';

-- ========================================
-- 知识库文档表 kb_document
-- ========================================
DROP TABLE IF EXISTS `kb_document`;
CREATE TABLE `kb_document` (
  `id` INT AUTO_INCREMENT PRIMARY KEY COMMENT '文档ID',
  `title` VARCHAR(255) NOT NULL COMMENT '文档标题',
  `file_name` VARCHAR(255) NOT NULL COMMENT '文件名',
  `file_url` VARCHAR(500) NOT NULL COMMENT '文件URL',
  `file_type` VARCHAR(50) NOT NULL COMMENT '文件类型(pdf/docx/md/txt)',
  `file_size` BIGINT DEFAULT 0 COMMENT '文件大小(bytes)',
  `category` VARCHAR(100) DEFAULT NULL COMMENT '分类',
  `vector_index` VARCHAR(255) DEFAULT NULL COMMENT '向量索引ID',
  `chunk_count` INT DEFAULT 0 COMMENT '切片数量',
  `upload_user_id` INT NOT NULL COMMENT '上传用户ID',
  `course_id` INT DEFAULT NULL COMMENT '关联课程ID',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态: 0-禁用 1-启用 2-处理中',
  `description` TEXT DEFAULT NULL COMMENT '描述',
  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  INDEX idx_upload_user (`upload_user_id`),
  INDEX idx_course_id (`course_id`),
  INDEX idx_status (`status`),
  FOREIGN KEY (`upload_user_id`) REFERENCES `user`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='知识库文档表';

-- ========================================
-- 课程表 course
-- ========================================
DROP TABLE IF EXISTS `course`;
CREATE TABLE `course` (
  `id` INT AUTO_INCREMENT PRIMARY KEY COMMENT '课程ID',
  `title` VARCHAR(200) NOT NULL COMMENT '课程标题',
  `description` TEXT DEFAULT NULL COMMENT '课程描述',
  `cover_image` VARCHAR(500) DEFAULT NULL COMMENT '封面图',
  `teacher_id` INT NOT NULL COMMENT '教师ID',
  `category` VARCHAR(100) DEFAULT NULL COMMENT '课程分类',
  `level` ENUM('beginner', 'intermediate', 'advanced') DEFAULT 'beginner' COMMENT '难度等级',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态: 0-下架 1-上架 2-草稿',
  `student_count` INT DEFAULT 0 COMMENT '学生数量',
  `view_count` INT DEFAULT 0 COMMENT '浏览次数',
  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  INDEX idx_teacher_id (`teacher_id`),
  INDEX idx_status (`status`),
  FOREIGN KEY (`teacher_id`) REFERENCES `user`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='课程表';

-- ========================================
-- 章节表 chapter
-- ========================================
DROP TABLE IF EXISTS `chapter`;
CREATE TABLE `chapter` (
  `id` INT AUTO_INCREMENT PRIMARY KEY COMMENT '章节ID',
  `course_id` INT NOT NULL COMMENT '课程ID',
  `parent_id` INT DEFAULT NULL COMMENT '父章节ID',
  `title` VARCHAR(200) NOT NULL COMMENT '章节标题',
  `content` TEXT DEFAULT NULL COMMENT '章节内容',
  `video_url` VARCHAR(500) DEFAULT NULL COMMENT '视频URL',
  `attachment_urls` TEXT DEFAULT NULL COMMENT '附件URLs(JSON)',
  `sort_order` INT DEFAULT 0 COMMENT '排序',
  `duration` INT DEFAULT 0 COMMENT '时长(秒)',
  `is_free` TINYINT DEFAULT 0 COMMENT '是否免费: 0-否 1-是',
  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  INDEX idx_course_id (`course_id`),
  INDEX idx_parent_id (`parent_id`),
  INDEX idx_sort_order (`sort_order`),
  FOREIGN KEY (`course_id`) REFERENCES `course`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='章节表';

-- ========================================
-- 用户选课表 user_course
-- ========================================
DROP TABLE IF EXISTS `user_course`;
CREATE TABLE `user_course` (
  `id` INT AUTO_INCREMENT PRIMARY KEY COMMENT 'ID',
  `user_id` INT NOT NULL COMMENT '学生ID',
  `course_id` INT NOT NULL COMMENT '课程ID',
  `progress` DECIMAL(5,2) DEFAULT 0.00 COMMENT '学习进度(%)',
  `last_learn_chapter_id` INT DEFAULT NULL COMMENT '最后学习章节ID',
  `total_study_time` INT DEFAULT 0 COMMENT '总学习时长(秒)',
  `enroll_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '选课时间',
  `last_study_time` DATETIME DEFAULT NULL COMMENT '最后学习时间',
  UNIQUE KEY uk_user_course (`user_id`, `course_id`),
  INDEX idx_user_id (`user_id`),
  INDEX idx_course_id (`course_id`),
  FOREIGN KEY (`user_id`) REFERENCES `user`(`id`) ON DELETE CASCADE,
  FOREIGN KEY (`course_id`) REFERENCES `course`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户选课表';

-- ========================================
-- 题库表 question_bank
-- ========================================
DROP TABLE IF EXISTS `question_bank`;
CREATE TABLE `question_bank` (
  `id` INT AUTO_INCREMENT PRIMARY KEY COMMENT '题目ID',
  `course_id` INT DEFAULT NULL COMMENT '课程ID',
  `chapter_id` INT DEFAULT NULL COMMENT '章节ID',
  `question_type` ENUM('single_choice', 'multiple_choice', 'fill_blank', 'short_answer') NOT NULL COMMENT '题型',
  `question` TEXT NOT NULL COMMENT '题目',
  `options` TEXT DEFAULT NULL COMMENT '选项(JSON)',
  `answer` TEXT NOT NULL COMMENT '答案',
  `explanation` TEXT DEFAULT NULL COMMENT 'AI解析',
  `difficulty` ENUM('easy', 'medium', 'hard') DEFAULT 'medium' COMMENT '难度',
  `score` INT DEFAULT 10 COMMENT '分值',
  `creator_id` INT NOT NULL COMMENT '创建人ID',
  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  INDEX idx_course_id (`course_id`),
  INDEX idx_chapter_id (`chapter_id`),
  INDEX idx_difficulty (`difficulty`),
  FOREIGN KEY (`course_id`) REFERENCES `course`(`id`) ON DELETE CASCADE,
  FOREIGN KEY (`creator_id`) REFERENCES `user`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='题库表';

-- ========================================
-- 练习记录表 practice_record
-- ========================================
DROP TABLE IF EXISTS `practice_record`;
CREATE TABLE `practice_record` (
  `id` INT AUTO_INCREMENT PRIMARY KEY COMMENT '记录ID',
  `user_id` INT NOT NULL COMMENT '用户ID',
  `question_id` INT NOT NULL COMMENT '题目ID',
  `user_answer` TEXT DEFAULT NULL COMMENT '用户答案',
  `is_correct` TINYINT DEFAULT NULL COMMENT '是否正确: 0-错误 1-正确',
  `score` INT DEFAULT 0 COMMENT '得分',
  `time_spent` INT DEFAULT 0 COMMENT '答题时间(秒)',
  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  INDEX idx_user_id (`user_id`),
  INDEX idx_question_id (`question_id`),
  INDEX idx_create_time (`create_time`),
  FOREIGN KEY (`user_id`) REFERENCES `user`(`id`) ON DELETE CASCADE,
  FOREIGN KEY (`question_id`) REFERENCES `question_bank`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='练习记录表';

-- ========================================
-- 学习报告表 learning_report
-- ========================================
DROP TABLE IF EXISTS `learning_report`;
CREATE TABLE `learning_report` (
  `id` INT AUTO_INCREMENT PRIMARY KEY COMMENT '报告ID',
  `user_id` INT NOT NULL COMMENT '用户ID',
  `report_type` ENUM('weekly', 'monthly', 'custom') NOT NULL COMMENT '报告类型',
  `start_date` DATE NOT NULL COMMENT '开始日期',
  `end_date` DATE NOT NULL COMMENT '结束日期',
  `study_duration` INT DEFAULT 0 COMMENT '学习时长(秒)',
  `chat_count` INT DEFAULT 0 COMMENT '对话次数',
  `practice_count` INT DEFAULT 0 COMMENT '练习次数',
  `accuracy_rate` DECIMAL(5,2) DEFAULT 0.00 COMMENT '正确率(%)',
  `course_progress` TEXT DEFAULT NULL COMMENT '各课程进度(JSON)',
  `ai_suggestion` TEXT DEFAULT NULL COMMENT 'AI学习建议',
  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  INDEX idx_user_id (`user_id`),
  INDEX idx_report_type (`report_type`),
  FOREIGN KEY (`user_id`) REFERENCES `user`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学习报告表';

-- ========================================
-- 系统公告表 announcement
-- ========================================
DROP TABLE IF EXISTS `announcement`;
CREATE TABLE `announcement` (
  `id` INT AUTO_INCREMENT PRIMARY KEY COMMENT '公告ID',
  `title` VARCHAR(200) NOT NULL COMMENT '公告标题',
  `content` TEXT NOT NULL COMMENT '公告内容',
  `type` ENUM('system', 'course', 'event') DEFAULT 'system' COMMENT '公告类型',
  `priority` TINYINT DEFAULT 0 COMMENT '优先级: 0-普通 1-重要 2-紧急',
  `publisher_id` INT NOT NULL COMMENT '发布人ID',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态: 0-下架 1-发布',
  `publish_time` DATETIME DEFAULT NULL COMMENT '发布时间',
  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  INDEX idx_status (`status`),
  INDEX idx_type (`type`),
  FOREIGN KEY (`publisher_id`) REFERENCES `user`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='系统公告表';

-- ========================================
-- 模型训练任务表 training_task
-- ========================================
DROP TABLE IF EXISTS `training_task`;
CREATE TABLE `training_task` (
  `id` INT AUTO_INCREMENT PRIMARY KEY COMMENT '任务ID',
  `task_name` VARCHAR(200) NOT NULL COMMENT '任务名称',
  `model_type` VARCHAR(100) NOT NULL COMMENT '模型类型',
  `dataset_source` VARCHAR(200) DEFAULT NULL COMMENT '数据集来源',
  `training_config` TEXT DEFAULT NULL COMMENT '训练配置(JSON)',
  `status` ENUM('pending', 'running', 'completed', 'failed', 'cancelled') DEFAULT 'pending' COMMENT '状态',
  `progress` DECIMAL(5,2) DEFAULT 0.00 COMMENT '进度(%)',
  `log_file` VARCHAR(500) DEFAULT NULL COMMENT '日志文件路径',
  `model_output_path` VARCHAR(500) DEFAULT NULL COMMENT '模型输出路径',
  `start_time` DATETIME DEFAULT NULL COMMENT '开始时间',
  `end_time` DATETIME DEFAULT NULL COMMENT '结束时间',
  `creator_id` INT NOT NULL COMMENT '创建人ID',
  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  INDEX idx_status (`status`),
  INDEX idx_creator_id (`creator_id`),
  FOREIGN KEY (`creator_id`) REFERENCES `user`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='模型训练任务表';

-- ========================================
-- 验证码表 verification_code
-- ========================================
DROP TABLE IF EXISTS `verification_code`;
CREATE TABLE `verification_code` (
  `id` INT AUTO_INCREMENT PRIMARY KEY COMMENT 'ID',
  `email` VARCHAR(100) NOT NULL COMMENT '邮箱',
  `code` VARCHAR(10) NOT NULL COMMENT '验证码',
  `type` ENUM('register', 'reset_password', 'login') NOT NULL COMMENT '类型',
  `used` TINYINT DEFAULT 0 COMMENT '是否已使用: 0-未使用 1-已使用',
  `expire_time` DATETIME NOT NULL COMMENT '过期时间',
  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  INDEX idx_email (`email`),
  INDEX idx_code (`code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='验证码表';

-- ========================================
-- 初始化数据
-- ========================================

-- 插入管理员账号 (密码: admin123, 需要在应用中hash)
INSERT INTO `user` (`email`, `password`, `username`, `role`, `status`) VALUES
('admin@aiteacher.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYzS8sMBG7W', '系统管理员', 'admin', 1);

-- 插入示例教师账号 (密码: teacher123)
INSERT INTO `user` (`email`, `password`, `username`, `role`, `status`) VALUES
('teacher@aiteacher.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYzS8sMBG7W', '张老师', 'teacher', 1);

-- 插入示例学生账号 (密码: student123)
INSERT INTO `user` (`email`, `password`, `username`, `role`, `status`) VALUES
('student@aiteacher.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYzS8sMBG7W', '李同学', 'student', 1);

-- 插入示例公告
INSERT INTO `announcement` (`title`, `content`, `type`, `priority`, `publisher_id`, `status`, `publish_time`) VALUES
('欢迎使用AI智能助教系统', '本系统基于大模型技术，为您提供智能化的学习辅导服务。', 'system', 1, 1, 1, NOW());

-- ========================================
-- Agentic RAG 系统表
-- ========================================

-- 用户学习画像表
DROP TABLE IF EXISTS `user_profile`;
CREATE TABLE `user_profile` (
    `id` INT PRIMARY KEY AUTO_INCREMENT,
    `user_id` INT NOT NULL UNIQUE,
    `preferences` JSON COMMENT '学习偏好：节奏、语言、例子/公式等',
    `learning_style` VARCHAR(50) COMMENT '学习风格：visual/auditory/kinesthetic',
    `difficulty_preference` ENUM('easy', 'medium', 'hard') DEFAULT 'medium',
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_id (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户学习画像';

-- 学习进度和掌握度表
DROP TABLE IF EXISTS `learning_progress`;
CREATE TABLE `learning_progress` (
    `id` INT PRIMARY KEY AUTO_INCREMENT,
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
    INDEX idx_user_course (`user_id`, `course_id`),
    INDEX idx_chapter (`chapter_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='学习进度和掌握度';

-- 答题记录表
DROP TABLE IF EXISTS `quiz_attempt`;
CREATE TABLE `quiz_attempt` (
    `id` INT PRIMARY KEY AUTO_INCREMENT,
    `user_id` INT NOT NULL,
    `question_id` INT COMMENT '题库题目ID',
    `generated_question` TEXT COMMENT 'AI生成的题目',
    `user_answer` TEXT NOT NULL,
    `correct_answer` TEXT,
    `is_correct` TINYINT COMMENT '0=错误, 1=正确, 2=部分正确',
    `score` FLOAT DEFAULT 0.0,
    `feedback` TEXT COMMENT 'AI批改反馈',
    `time_spent` INT DEFAULT 0 COMMENT '答题用时(秒)',
    `course_id` INT,
    `chapter_id` INT,
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_id (`user_id`),
    INDEX idx_question_id (`question_id`),
    INDEX idx_course_chapter (`course_id`, `chapter_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='答题记录';

-- 文档切片表（用于RAG检索）
DROP TABLE IF EXISTS `document_chunk`;
CREATE TABLE `document_chunk` (
    `id` INT PRIMARY KEY AUTO_INCREMENT,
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
    INDEX idx_doc_id (`doc_id`),
    INDEX idx_course_chapter (`course_id`, `chapter_id`),
    INDEX idx_text_hash (`text_hash`),
    FULLTEXT INDEX ft_content (`content`) WITH PARSER ngram
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='文档切片（RAG检索）';

-- ========================================
-- 概念地图表
-- ========================================

-- 概念节点表
DROP TABLE IF EXISTS `concept_node`;
CREATE TABLE `concept_node` (
    `id` INT NOT NULL AUTO_INCREMENT,
    `name` VARCHAR(200) NOT NULL COMMENT '概念名称',
    `frequency` INT DEFAULT 0 COMMENT '出现频率',
    `importance` FLOAT DEFAULT 0.0 COMMENT '重要性分数 0-1',
    `course_id` INT DEFAULT NULL COMMENT '课程ID',
    `chapter_id` INT DEFAULT NULL COMMENT '章节ID',
    `definition` TEXT COMMENT '定义',
    `misconceptions_json` JSON DEFAULT NULL COMMENT '常见误区JSON',
    `example_questions_json` JSON DEFAULT NULL COMMENT '示例问题JSON',
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    KEY idx_name (`name`),
    KEY idx_course_id (`course_id`),
    KEY idx_chapter_id (`chapter_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='概念节点';

-- 概念关系边表
DROP TABLE IF EXISTS `concept_edge`;
CREATE TABLE `concept_edge` (
    `id` INT NOT NULL AUTO_INCREMENT,
    `source_id` INT NOT NULL COMMENT '源节点ID',
    `target_id` INT NOT NULL COMMENT '目标节点ID',
    `relation_type` ENUM('related_to','prerequisite','similar','cooccur') NOT NULL DEFAULT 'cooccur' COMMENT '关系类型',
    `weight` FLOAT DEFAULT 1.0 COMMENT '权重',
    `cooccur_count` INT DEFAULT 0 COMMENT '共现次数',
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    KEY idx_source_id (`source_id`),
    KEY idx_target_id (`target_id`),
    KEY idx_relation_type (`relation_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='概念关系边';
