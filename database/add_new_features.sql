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
