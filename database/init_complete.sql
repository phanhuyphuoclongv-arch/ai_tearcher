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
-- ========================================
-- 新功能数据库表
-- ========================================

-- 1. 学习进度详细记录表
DROP TABLE IF EXISTS `learning_progress_detail`;
CREATE TABLE `learning_progress_detail` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NOT NULL COMMENT '用户ID',
    `course_id` INT NOT NULL COMMENT '课程ID',
    `chapter_id` INT DEFAULT NULL COMMENT '章节ID',
    `duration` INT DEFAULT 0 COMMENT '学习时长(秒)',
    `progress` DECIMAL(5,2) DEFAULT 0.00 COMMENT '进度百分比',
    `is_completed` TINYINT DEFAULT 0 COMMENT '是否完成: 0-否 1-是',
    `last_position` INT DEFAULT 0 COMMENT '最后观看位置(秒)',
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_course (`user_id`, `course_id`),
    INDEX idx_chapter (`chapter_id`),
    FOREIGN KEY (`user_id`) REFERENCES `user`(`id`) ON DELETE CASCADE,
    FOREIGN KEY (`course_id`) REFERENCES `course`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学习进度详细记录';

-- 2. 错题本表
DROP TABLE IF EXISTS `wrong_question_book`;
CREATE TABLE `wrong_question_book` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NOT NULL COMMENT '用户ID',
    `question_id` INT NOT NULL COMMENT '题目ID',
    `wrong_answer` TEXT COMMENT '错误答案',
    `is_mastered` TINYINT DEFAULT 0 COMMENT '是否已掌握: 0-否 1-是',
    `wrong_count` INT DEFAULT 1 COMMENT '错误次数',
    `last_practice_time` DATETIME DEFAULT NULL COMMENT '最后练习时间',
    `note` TEXT DEFAULT NULL COMMENT '笔记',
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_id (`user_id`),
    INDEX idx_question_id (`question_id`),
    INDEX idx_is_mastered (`is_mastered`),
    FOREIGN KEY (`user_id`) REFERENCES `user`(`id`) ON DELETE CASCADE,
    FOREIGN KEY (`question_id`) REFERENCES `question_bank`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='错题本';

-- 3. 学习笔记表
DROP TABLE IF EXISTS `study_notes`;
CREATE TABLE `study_notes` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NOT NULL COMMENT '用户ID',
    `course_id` INT DEFAULT NULL COMMENT '课程ID',
    `chapter_id` INT DEFAULT NULL COMMENT '章节ID',
    `title` VARCHAR(200) NOT NULL COMMENT '笔记标题',
    `content` TEXT NOT NULL COMMENT '笔记内容',
    `note_type` ENUM('text', 'mindmap', 'summary', 'question') DEFAULT 'text' COMMENT '笔记类型',
    `is_public` TINYINT DEFAULT 0 COMMENT '是否公开: 0-私有 1-公开',
    `is_ai_generated` TINYINT DEFAULT 0 COMMENT '是否AI生成: 0-否 1-是',
    `tags` VARCHAR(500) DEFAULT NULL COMMENT '标签(逗号分隔)',
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_id (`user_id`),
    INDEX idx_course_id (`course_id`),
    INDEX idx_is_public (`is_public`),
    FOREIGN KEY (`user_id`) REFERENCES `user`(`id`) ON DELETE CASCADE,
    FOREIGN KEY (`course_id`) REFERENCES `course`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学习笔记';

-- 4. 通知表
DROP TABLE IF EXISTS `notifications`;
CREATE TABLE `notifications` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NOT NULL COMMENT '用户ID',
    `title` VARCHAR(200) NOT NULL COMMENT '通知标题',
    `content` TEXT NOT NULL COMMENT '通知内容',
    `type` ENUM('system', 'course', 'assignment', 'reminder', 'achievement') DEFAULT 'system' COMMENT '通知类型',
    `priority` TINYINT DEFAULT 0 COMMENT '优先级: 0-普通 1-重要 2-紧急',
    `is_read` TINYINT DEFAULT 0 COMMENT '是否已读: 0-未读 1-已读',
    `link_url` VARCHAR(500) DEFAULT NULL COMMENT '跳转链接',
    `extra_data` JSON DEFAULT NULL COMMENT '额外数据',
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_id (`user_id`),
    INDEX idx_is_read (`is_read`),
    INDEX idx_type (`type`),
    INDEX idx_create_time (`create_time`),
    FOREIGN KEY (`user_id`) REFERENCES `user`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='通知表';

-- 5. 学习统计表
DROP TABLE IF EXISTS `learning_statistics`;
CREATE TABLE `learning_statistics` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NOT NULL COMMENT '用户ID',
    `stat_date` DATE NOT NULL COMMENT '统计日期',
    `study_duration` INT DEFAULT 0 COMMENT '学习时长(秒)',
    `chat_count` INT DEFAULT 0 COMMENT '对话次数',
    `practice_count` INT DEFAULT 0 COMMENT '练习次数',
    `practice_correct_rate` DECIMAL(5,2) DEFAULT 0.00 COMMENT '练习正确率',
    `note_count` INT DEFAULT 0 COMMENT '笔记数量',
    `course_progress` JSON DEFAULT NULL COMMENT '课程进度JSON',
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_user_date (`user_id`, `stat_date`),
    INDEX idx_stat_date (`stat_date`),
    FOREIGN KEY (`user_id`) REFERENCES `user`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学习统计';

-- 6. 学习打卡表
DROP TABLE IF EXISTS `study_checkin`;
CREATE TABLE `study_checkin` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NOT NULL COMMENT '用户ID',
    `checkin_date` DATE NOT NULL COMMENT '打卡日期',
    `study_duration` INT DEFAULT 0 COMMENT '学习时长(秒)',
    `note` VARCHAR(500) DEFAULT NULL COMMENT '打卡备注',
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_user_date (`user_id`, `checkin_date`),
    INDEX idx_checkin_date (`checkin_date`),
    FOREIGN KEY (`user_id`) REFERENCES `user`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学习打卡';

-- 7. 学习成就表
DROP TABLE IF EXISTS `achievements`;
CREATE TABLE `achievements` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `code` VARCHAR(50) NOT NULL UNIQUE COMMENT '成就代码',
    `name` VARCHAR(100) NOT NULL COMMENT '成就名称',
    `description` TEXT COMMENT '成就描述',
    `icon` VARCHAR(200) DEFAULT NULL COMMENT '图标',
    `condition_type` ENUM('study_days', 'study_hours', 'course_count', 'practice_count', 'perfect_score') COMMENT '达成条件类型',
    `condition_value` INT DEFAULT 0 COMMENT '条件值',
    `reward_points` INT DEFAULT 0 COMMENT '奖励积分',
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学习成就';

-- 8. 用户成就关联表
DROP TABLE IF EXISTS `user_achievements`;
CREATE TABLE `user_achievements` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NOT NULL COMMENT '用户ID',
    `achievement_id` INT NOT NULL COMMENT '成就ID',
    `achieved_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '达成时间',
    `progress` INT DEFAULT 0 COMMENT '进度',
    UNIQUE KEY uk_user_achievement (`user_id`, `achievement_id`),
    INDEX idx_user_id (`user_id`),
    FOREIGN KEY (`user_id`) REFERENCES `user`(`id`) ON DELETE CASCADE,
    FOREIGN KEY (`achievement_id`) REFERENCES `achievements`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户成就关联';

-- 初始化成就数据
INSERT INTO `achievements` (`code`, `name`, `description`, `condition_type`, `condition_value`, `reward_points`) VALUES
('first_login', '初来乍到', '首次登录系统', 'study_days', 1, 10),
('study_7_days', '坚持学习', '连续学习7天', 'study_days', 7, 50),
('study_30_days', '学习达人', '连续学习30天', 'study_days', 30, 200),
('study_10_hours', '勤奋学习', '累计学习10小时', 'study_hours', 36000, 100),
('study_100_hours', '学海无涯', '累计学习100小时', 'study_hours', 360000, 500),
('complete_1_course', '初露锋芒', '完成1门课程', 'course_count', 1, 50),
('complete_5_courses', '学有所成', '完成5门课程', 'course_count', 5, 200),
('practice_100', '勤学苦练', '完成100道练习题', 'practice_count', 100, 100),
('practice_1000', '题海战术', '完成1000道练习题', 'practice_count', 1000, 500),
('perfect_10', '完美表现', '连续10题全对', 'perfect_score', 10, 100);
-- 创建漫画生成功能相关表

-- 漫画生成记录表
CREATE TABLE IF NOT EXISTS `comic_generation` (
  `id` INT PRIMARY KEY AUTO_INCREMENT COMMENT '主键ID',
  `user_id` INT NOT NULL COMMENT '用户ID',
  `knowledge_point` VARCHAR(500) NOT NULL COMMENT '知识点',

  -- 生成参数
  `style` VARCHAR(50) NOT NULL COMMENT '漫画风格',
  `panel_count` INT DEFAULT 4 COMMENT '漫画格数',
  `target_audience` VARCHAR(50) DEFAULT '小学生' COMMENT '目标受众',

  -- 生成结果
  `title` VARCHAR(500) COMMENT '漫画标题',
  `script_json` JSON COMMENT '分镜脚本JSON',
  `image_urls` JSON COMMENT '漫画图片URL���表',
  `final_image_url` VARCHAR(500) COMMENT '合成后的完整漫画URL',

  -- 状态
  `status` VARCHAR(20) DEFAULT 'pending' COMMENT '生成状态: pending/generating/completed/failed',
  `error_message` TEXT COMMENT '错误信息',

  -- 时间
  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',

  INDEX `idx_user_id` (`user_id`),
  INDEX `idx_status` (`status`),
  INDEX `idx_create_time` (`create_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='漫画生成记录表';

-- 漫画模板表（预定义风格配置）
CREATE TABLE IF NOT EXISTS `comic_template` (
  `id` INT PRIMARY KEY AUTO_INCREMENT COMMENT '主键ID',
  `name` VARCHAR(100) NOT NULL COMMENT '模板名称',
  `style` VARCHAR(50) NOT NULL UNIQUE COMMENT '风格标识',
  `description` TEXT COMMENT '风格描述',

  -- Prompt模板
  `system_prompt` TEXT COMMENT '系统提示词',
  `style_prompt` TEXT COMMENT '风格描述Prompt',
  `negative_prompt` TEXT COMMENT '负面Prompt',

  -- 示例
  `example_image` VARCHAR(500) COMMENT '示例图片',

  `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',

  INDEX `idx_style` (`style`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='漫画模板表';

-- 插入预定义风格模板
INSERT INTO `comic_template` (`name`, `style`, `description`, `system_prompt`, `style_prompt`, `negative_prompt`) VALUES
('哆啦A梦风格', 'doraemon', '简单圆润的线条，明亮可爱的色彩，充满未来感的道具',
'你是一位专业的漫画编剧，擅长用哆啦A梦风格创作教育漫画。风格特点：简单可爱、充满想象力、科学与趣味故事结合。',
'Doraemon manga style, simple round lines, bright cute colors, futuristic gadgets, children's educational manga, Japanese anime style',
'realistic, dark, scary, violent, complex details'),

('吉卜力风格', 'ghibli', '水彩美学，梦幻氛围，温馨治愈的画面',
'你是一位专业的漫画编剧，擅长用吉卜力风格创作教育漫画。风格特点：水彩画风、温馨治愈、自然与科学的美妙结合。',
'Studio Ghibli anime style, watercolor aesthetic, dreamy atmosphere, soft colors, beautiful nature scenes, healing manga',
'dark, scary, violent, sharp lines, industrial, urban'),

('海贼王风格', 'onepiece', '动态姿势，夸张表情，热血冒险氛围',
'你是一位专业的漫画编剧，擅长用海贼王风格创作教育漫画。风格特点：热血冒险、夸张表现、友情与努力的价值观。',
'One Piece manga style, dynamic poses, exaggerated expressions, adventure atmosphere, action-packed, Japanese shonen manga',
'static, boring, realistic, dark horror'),

('Q版可爱风格', 'cute', '大头小身体，超级Q萌，适合儿童',
'你是一位专业的漫画编剧，擅长用Q版可爱风格创作教育漫画。风格特点：超级Q萌、简单易懂、适合小朋友。',
'Chibi cute style, big head small body, super adorable, kawaii, children's book illustration, simple and cute',
'realistic, scary, complex, detailed'),

('美漫风格', 'american', '粗线条，戏剧性阴影，漫画书风格',
'你是一位专业的漫画编剧，擅长用美漫风格创作教育漫画。风格特点：戏剧性强、视觉冲击力、美式超级英雄漫画。',
'American comic book style, bold lines, dramatic shadows, Marvel/DC comics style, vibrant colors, graphic novel',
'anime, manga, realistic photo'),

('水彩教育风格', 'watercolor', '柔和色彩，儿童绘本风格，温暖亲切',
'你是一位专业的漫画编剧，擅长用水彩教育风格创作教育漫画。风格特点：温暖亲切、儿童绘本感、柔和的色彩。',
'Watercolor illustration style, children's picture book, soft colors, warm and friendly, educational illustration, hand-painted',
'dark, scary, digital, sharp lines'),

('像素风格', 'pixel', '16位复古游戏风格，怀旧有趣',
'你是一位专业的漫画编剧，擅长用像素风格创作教育漫画。风格特点：复古游戏风、像素艺术、怀旧有趣。',
'Pixel art style, 16-bit retro video game, pixelated illustration, nostalgic, cute pixel characters',
'realistic, high definition, 3D'),

('中国水墨风格', 'ink', '传统笔触，简约艺术，中国风',
'你是一位专业的漫画编剧，擅长用中国水墨风格创作教育漫画。风格特点：中国传统美学、水墨笔触、简约艺术。',
'Chinese ink wash painting style, traditional brush strokes, minimalist art, ink painting aesthetic, oriental style',
'colorful, western style, realistic photo, digital');
