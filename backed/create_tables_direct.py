"""
Direct table creation for Agentic RAG - Execute each CREATE TABLE statement individually
"""
import pymysql

def create_tables():
    """Create Agentic RAG tables one by one"""
    connection = pymysql.connect(
        host='localhost',
        user='root',
        password='123456',
        database='ai_teacher',
        charset='utf8mb4'
    )

    tables = {
        'user_profile': """
            CREATE TABLE IF NOT EXISTS user_profile (
                id INT PRIMARY KEY AUTO_INCREMENT,
                user_id INT NOT NULL UNIQUE,
                preferences JSON COMMENT '学习偏好：节奏、语言、例子/公式等',
                learning_style VARCHAR(50) COMMENT '学习风格：visual/auditory/kinesthetic',
                difficulty_preference ENUM('easy', 'medium', 'hard') DEFAULT 'medium',
                create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_user_id (user_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户学习画像'
        """,
        'learning_progress': """
            CREATE TABLE IF NOT EXISTS learning_progress (
                id INT PRIMARY KEY AUTO_INCREMENT,
                user_id INT NOT NULL,
                course_id INT NOT NULL,
                chapter_id INT,
                mastery_score FLOAT DEFAULT 0.0 COMMENT '掌握度 0-1',
                weak_concepts JSON COMMENT '薄弱知识点列表',
                last_practiced_at DATETIME,
                confidence FLOAT DEFAULT 0.5 COMMENT '学习信心 0-1',
                total_attempts INT DEFAULT 0,
                correct_attempts INT DEFAULT 0,
                create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_user_course (user_id, course_id),
                INDEX idx_chapter (chapter_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='学习进度和掌握度'
        """,
        'quiz_attempt': """
            CREATE TABLE IF NOT EXISTS quiz_attempt (
                id INT PRIMARY KEY AUTO_INCREMENT,
                user_id INT NOT NULL,
                question_id INT COMMENT '题库题目ID',
                generated_question TEXT COMMENT 'AI生成的题目',
                user_answer TEXT NOT NULL,
                correct_answer TEXT,
                is_correct TINYINT COMMENT '0=错误, 1=正确, 2=部分正确',
                score FLOAT DEFAULT 0.0,
                feedback TEXT COMMENT 'AI批改反馈',
                time_spent INT DEFAULT 0 COMMENT '答题用时(秒)',
                course_id INT,
                chapter_id INT,
                create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_user_id (user_id),
                INDEX idx_question_id (question_id),
                INDEX idx_course_chapter (course_id, chapter_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='答题记录'
        """,
        'document_chunk': """
            CREATE TABLE IF NOT EXISTS document_chunk (
                id INT PRIMARY KEY AUTO_INCREMENT,
                doc_id INT NOT NULL COMMENT '关联kb_document',
                course_id INT,
                chapter_id INT,
                chunk_id INT NOT NULL COMMENT '切片序号',
                content TEXT NOT NULL,
                text_hash VARCHAR(64) COMMENT '内容hash用于去重',
                page_start INT COMMENT 'PDF起始页',
                page_end INT COMMENT 'PDF结束页',
                section_title VARCHAR(500) COMMENT '章节标题',
                source_name VARCHAR(255) NOT NULL COMMENT '文件名',
                extra_metadata JSON COMMENT '其他元数据',
                vector_id VARCHAR(100) COMMENT '向量数据库ID',
                create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_doc_id (doc_id),
                INDEX idx_course_chapter (course_id, chapter_id),
                INDEX idx_text_hash (text_hash)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='文档切片（RAG检索）'
        """,
        'blog_post': """
            CREATE TABLE IF NOT EXISTS blog_post (
                id INT PRIMARY KEY AUTO_INCREMENT,
                user_id INT NOT NULL,
                conversation_id VARCHAR(100) COMMENT '关联对话ID',
                source_type ENUM('chat', 'quiz_attempt', 'study_session', 'custom') NOT NULL COMMENT '来源类型',
                source_ref_id INT COMMENT '来源记录ID',
                blog_type VARCHAR(50) NOT NULL COMMENT '博客类型',
                title VARCHAR(500) NOT NULL,
                status ENUM('draft', 'published') DEFAULT 'draft' NOT NULL,
                content_md TEXT NOT NULL COMMENT 'Markdown内容',
                citations_json JSON COMMENT '引用来源JSON数组',
                trace_id VARCHAR(100) COMMENT '生成追踪ID',
                generation_params JSON COMMENT '生成参数(length/style/language)',
                published_at DATETIME,
                create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_user_id (user_id),
                INDEX idx_conversation_id (conversation_id),
                INDEX idx_blog_type (blog_type),
                INDEX idx_status (status)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='博客文章'
        """,
        'blog_revision': """
            CREATE TABLE IF NOT EXISTS blog_revision (
                id INT PRIMARY KEY AUTO_INCREMENT,
                blog_id INT NOT NULL,
                version INT NOT NULL,
                title VARCHAR(500) NOT NULL,
                content_md TEXT NOT NULL,
                citations_json JSON,
                revision_note TEXT COMMENT '修订说明',
                create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_blog_id (blog_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='博客修订历史'
        """,
        'podcast_episode': """
            CREATE TABLE IF NOT EXISTS podcast_episode (
                id INT PRIMARY KEY AUTO_INCREMENT,
                user_id INT NOT NULL,
                source_type ENUM('chat', 'attempt', 'blog', 'custom') NOT NULL COMMENT '来源类型',
                source_ref_id VARCHAR(100) COMMENT '来源记录ID',
                title VARCHAR(500) NOT NULL,
                script_md TEXT NOT NULL COMMENT '播客稿Markdown',
                script_plain TEXT NOT NULL COMMENT '播客稿纯文本用于朗读',
                duration_est_sec INT DEFAULT 0 COMMENT '估算时长秒',
                voice VARCHAR(50) COMMENT '语音选择',
                status ENUM('draft', 'ready') DEFAULT 'draft' NOT NULL,
                create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_user_id (user_id),
                INDEX idx_status (status)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='播客节目'
        """,
        'roleplay_session': """
            CREATE TABLE IF NOT EXISTS roleplay_session (
                id INT PRIMARY KEY AUTO_INCREMENT,
                session_id VARCHAR(100) UNIQUE NOT NULL,
                user_id INT NOT NULL,
                mode ENUM('teacher_followup', 'defense') NOT NULL COMMENT '模式',
                topic VARCHAR(500) COMMENT '主题',
                course_id INT COMMENT '课程ID',
                chapter_id INT COMMENT '章节ID',
                state_json JSON COMMENT '状态JSON',
                round_index INT DEFAULT 1 COMMENT '当前轮次',
                max_rounds INT DEFAULT 4 COMMENT '最大轮次',
                is_done TINYINT DEFAULT 0 COMMENT '是否完成',
                create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_session_id (session_id),
                INDEX idx_user_id (user_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='角色扮演会话'
        """,
        'roleplay_turn': """
            CREATE TABLE IF NOT EXISTS roleplay_turn (
                id INT PRIMARY KEY AUTO_INCREMENT,
                session_id VARCHAR(100) NOT NULL,
                role ENUM('user', 'assistant') NOT NULL COMMENT '角色',
                content TEXT NOT NULL COMMENT '内容',
                citations_json JSON COMMENT '引用来源JSON',
                rubric_json JSON COMMENT '评分JSON',
                trace_id VARCHAR(100) COMMENT '追踪ID',
                create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_session_id (session_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='角色扮演对话轮次'
        """,
        'concept_node': """
            CREATE TABLE IF NOT EXISTS concept_node (
                id INT PRIMARY KEY AUTO_INCREMENT,
                name VARCHAR(200) NOT NULL,
                course_id INT,
                chapter_id INT,
                definition TEXT COMMENT '定义',
                misconceptions_json JSON COMMENT '常见误区JSON',
                example_questions_json JSON COMMENT '典型例题JSON',
                create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_name (name),
                INDEX idx_course_id (course_id),
                INDEX idx_chapter_id (chapter_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='概念节点'
        """,
        'concept_edge': """
            CREATE TABLE IF NOT EXISTS concept_edge (
                id INT PRIMARY KEY AUTO_INCREMENT,
                source_id INT NOT NULL,
                target_id INT NOT NULL,
                relation_type ENUM('related_to', 'prerequisite', 'similar') NOT NULL COMMENT '关系类型',
                weight FLOAT DEFAULT 1.0 COMMENT '权重',
                create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_source_id (source_id),
                INDEX idx_target_id (target_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='概念关系边'
        """
    }

    try:
        with connection.cursor() as cursor:
            print("="*60)
            print("Creating Agentic RAG Tables")
            print("="*60)

            for table_name, create_sql in tables.items():
                try:
                    print(f"\nCreating table: {table_name}")
                    cursor.execute(create_sql)
                    connection.commit()
                    print(f"  [OK] Table '{table_name}' created successfully")
                except Exception as e:
                    print(f"  [ERROR] Failed to create '{table_name}': {e}")
                    connection.rollback()

            print("\n" + "="*60)
            print("Verifying tables...")
            print("="*60)

            for table_name in tables.keys():
                cursor.execute(f"SHOW TABLES LIKE '{table_name}'")
                result = cursor.fetchone()
                if result:
                    print(f"  [OK] Table '{table_name}' exists")
                else:
                    print(f"  [ERROR] Table '{table_name}' NOT found")

            print("\n" + "="*60)
            print("[DONE] Table creation complete")
            print("="*60)

    except Exception as e:
        print(f"\n[ERROR] Database error: {e}")
        raise
    finally:
        connection.close()

if __name__ == "__main__":
    create_tables()
