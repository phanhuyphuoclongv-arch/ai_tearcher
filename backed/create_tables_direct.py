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
