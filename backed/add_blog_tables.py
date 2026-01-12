"""
Blog Generation Feature - Database Migration
Adds blog_post and blog_revision tables, extends chat_history table
"""
import pymysql

def migrate_blog_tables():
    """Add blog generation tables and extend chat_history"""
    connection = pymysql.connect(
        host='localhost',
        user='root',
        password='123456',
        database='ai_teacher',
        charset='utf8mb4'
    )

    # Step 1: Extend chat_history table
    chat_history_alterations = {
        'conversation_id': "ALTER TABLE chat_history ADD COLUMN conversation_id VARCHAR(100) COMMENT '对话会话ID'",
        'conversation_id_index': "ALTER TABLE chat_history ADD INDEX idx_conversation_id (conversation_id)",
        'role': "ALTER TABLE chat_history ADD COLUMN role ENUM('user', 'assistant', 'system') DEFAULT 'user' COMMENT '消息角色'",
        'chapter_id': "ALTER TABLE chat_history ADD COLUMN chapter_id INT COMMENT '章节ID'",
        'citations_json': "ALTER TABLE chat_history ADD COLUMN citations_json JSON COMMENT '引用来源JSON'",
        'trace_id': "ALTER TABLE chat_history ADD COLUMN trace_id VARCHAR(100) COMMENT '追踪ID'"
    }

    # Step 2: Create new tables
    new_tables = {
        'blog_post': """
            CREATE TABLE IF NOT EXISTS blog_post (
                id INT PRIMARY KEY AUTO_INCREMENT,
                user_id INT NOT NULL,
                conversation_id VARCHAR(100) COMMENT '关联对话ID',
                source_type ENUM('chat', 'quiz_attempt', 'study_session') NOT NULL COMMENT '来源类型',
                source_ref_id INT COMMENT '来源记录ID',
                blog_type ENUM('study_notes', 'wrong_answer_review') NOT NULL COMMENT '博客类型',
                title VARCHAR(500) NOT NULL,
                status ENUM('draft', 'published') DEFAULT 'draft' NOT NULL COMMENT '状态',
                content_md TEXT NOT NULL COMMENT 'Markdown内容',
                citations_json JSON COMMENT '引用来源JSON数组',
                trace_id VARCHAR(100) COMMENT '生成追踪ID',
                generation_params JSON COMMENT '生成参数(length/style/language)',
                published_at DATETIME COMMENT '发布时间',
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
                citations_json JSON COMMENT '引用来源JSON',
                revision_note TEXT COMMENT '修订说明',
                create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_blog_id (blog_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='博客修订历史'
        """
    }

    try:
        with connection.cursor() as cursor:
            print("="*60)
            print("Blog Generation Feature - Database Migration")
            print("="*60)

            # Step 1: Extend chat_history table
            print("\n[STEP 1] Extending chat_history table...")
            print("-"*60)

            for column_name, alter_sql in chat_history_alterations.items():
                try:
                    # Check if column/index already exists
                    if 'ADD COLUMN' in alter_sql:
                        col_name = column_name
                        cursor.execute(f"""
                            SELECT COUNT(*)
                            FROM information_schema.COLUMNS
                            WHERE TABLE_SCHEMA = 'ai_teacher'
                            AND TABLE_NAME = 'chat_history'
                            AND COLUMN_NAME = '{col_name}'
                        """)
                        exists = cursor.fetchone()[0] > 0
                        if exists:
                            print(f"  [SKIP] Column '{col_name}' already exists")
                            continue

                    print(f"  Adding: {column_name}")
                    cursor.execute(alter_sql)
                    connection.commit()
                    print(f"  [OK] Successfully added '{column_name}'")
                except pymysql.err.OperationalError as e:
                    if "Duplicate column name" in str(e) or "Duplicate key name" in str(e):
                        print(f"  [SKIP] '{column_name}' already exists")
                    else:
                        print(f"  [ERROR] Failed to add '{column_name}': {e}")
                        connection.rollback()
                except Exception as e:
                    print(f"  [ERROR] Failed to add '{column_name}': {e}")
                    connection.rollback()

            # Step 2: Create new tables
            print("\n[STEP 2] Creating new blog tables...")
            print("-"*60)

            for table_name, create_sql in new_tables.items():
                try:
                    print(f"  Creating table: {table_name}")
                    cursor.execute(create_sql)
                    connection.commit()
                    print(f"  [OK] Table '{table_name}' created successfully")
                except Exception as e:
                    print(f"  [ERROR] Failed to create '{table_name}': {e}")
                    connection.rollback()

            # Step 3: Verify changes
            print("\n[STEP 3] Verifying migration...")
            print("-"*60)

            # Verify chat_history columns
            cursor.execute("""
                SELECT COLUMN_NAME
                FROM information_schema.COLUMNS
                WHERE TABLE_SCHEMA = 'ai_teacher'
                AND TABLE_NAME = 'chat_history'
                AND COLUMN_NAME IN ('conversation_id', 'role', 'chapter_id', 'citations_json', 'trace_id')
            """)
            chat_columns = [row[0] for row in cursor.fetchall()]
            print(f"  chat_history new columns: {', '.join(chat_columns)}")

            # Verify new tables
            for table_name in new_tables.keys():
                cursor.execute(f"SHOW TABLES LIKE '{table_name}'")
                result = cursor.fetchone()
                if result:
                    print(f"  [OK] Table '{table_name}' exists")
                else:
                    print(f"  [ERROR] Table '{table_name}' NOT found")

            print("\n" + "="*60)
            print("[DONE] Blog migration complete!")
            print("="*60)
            print("\nNext steps:")
            print("  1. Implement blog_service.py")
            print("  2. Create blog API router")
            print("  3. Add feature flag to config")

    except Exception as e:
        print(f"\n[ERROR] Migration failed: {e}")
        raise
    finally:
        connection.close()

if __name__ == "__main__":
    migrate_blog_tables()
