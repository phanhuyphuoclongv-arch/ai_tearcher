-- 为 study_notes 表添加 AI 增强字段
ALTER TABLE study_notes ADD COLUMN summary TEXT COMMENT 'AI摘要';
ALTER TABLE study_notes ADD COLUMN ai_tags JSON COMMENT 'AI生成的标签';
ALTER TABLE study_notes ADD COLUMN mindmap_id INT COMMENT '关联思维导图ID';
ALTER TABLE study_notes ADD COLUMN optimized_content TEXT COMMENT '优化后内容';

-- 为 wrong_question_book 表添加 AI 增强字段
ALTER TABLE wrong_question_book ADD COLUMN weakness_analysis JSON COMMENT '薄弱点分析';
ALTER TABLE wrong_question_book ADD COLUMN socratic_session_id VARCHAR(50) COMMENT '引导会话ID';
ALTER TABLE wrong_question_book ADD COLUMN review_plan_id VARCHAR(50) COMMENT '复习计划ID';
ALTER TABLE wrong_question_book ADD COLUMN similar_questions JSON COMMENT '相似题目ID列表';
