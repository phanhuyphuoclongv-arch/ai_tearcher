-- 添加动态题目支持到错题本
-- 允许错题本存储AI动态生成的题目（无question_id）

-- 1. 修改question_id为可空
ALTER TABLE wrong_question_book MODIFY COLUMN question_id INT NULL COMMENT '题目ID，动态生成的题目为NULL';

-- 2. 添加动态题目字段
ALTER TABLE wrong_question_book ADD COLUMN question_text TEXT COMMENT '题目内容（动态生成）';
ALTER TABLE wrong_question_book ADD COLUMN question_type VARCHAR(50) COMMENT '题型（动态生成）';
ALTER TABLE wrong_question_book ADD COLUMN options JSON COMMENT '选项（动态生成）';
ALTER TABLE wrong_question_book ADD COLUMN correct_answer TEXT COMMENT '正确答案（动态生成）';
ALTER TABLE wrong_question_book ADD COLUMN explanation TEXT COMMENT '解析（动态生成）';
ALTER TABLE wrong_question_book ADD COLUMN course_id INT COMMENT '课程ID';
ALTER TABLE wrong_question_book ADD COLUMN chapter_id INT COMMENT '章节ID';

-- 3. 添加索引
ALTER TABLE wrong_question_book ADD INDEX idx_course_id (course_id);
