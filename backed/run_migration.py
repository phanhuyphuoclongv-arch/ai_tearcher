"""
数据库迁移脚本 - 修复 wrong_question_book 和 study_notes 表结构
"""
import pymysql
from config import settings

def run_migration():
    """执行数据库迁移"""
    # 从DATABASE_URL解析连接信息
    # 格式: mysql+pymysql://root:123456@localhost:3306/ai_teacher
    db_url = settings.DATABASE_URL
    parts = db_url.replace('mysql+pymysql://', '').split('@')
    user_pass = parts[0].split(':')
    host_db = parts[1].split('/')
    host_port = host_db[0].split(':')

    user = user_pass[0]
    password = user_pass[1]
    host = host_port[0]
    port = int(host_port[1]) if len(host_port) > 1 else 3306
    database = host_db[1]

    print(f"连接数据库: {host}:{port}/{database}")

    # 连接数据库
    connection = pymysql.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        database=database,
        charset='utf8mb4'
    )

    try:
        with connection.cursor() as cursor:
            print("\n开始迁移 wrong_question_book 表...")

            # 检查字段是否已存在
            cursor.execute("SHOW COLUMNS FROM wrong_question_book LIKE 'question_text'")
            if cursor.fetchone():
                print("  [OK] question_text field already exists, skipping")
            else:
                # 添加 wrong_question_book 表的字段
                migrations = [
                    "ALTER TABLE `wrong_question_book` ADD COLUMN `question_text` TEXT COMMENT 'Question text' AFTER `note`",
                    "ALTER TABLE `wrong_question_book` ADD COLUMN `question_type` VARCHAR(50) COMMENT 'Question type' AFTER `question_text`",
                    "ALTER TABLE `wrong_question_book` ADD COLUMN `options` JSON COMMENT 'Options' AFTER `question_type`",
                    "ALTER TABLE `wrong_question_book` ADD COLUMN `correct_answer` TEXT COMMENT 'Correct answer' AFTER `options`",
                    "ALTER TABLE `wrong_question_book` ADD COLUMN `explanation` TEXT COMMENT 'Explanation' AFTER `correct_answer`",
                    "ALTER TABLE `wrong_question_book` ADD COLUMN `course_id` INT COMMENT 'Course ID' AFTER `explanation`",
                    "ALTER TABLE `wrong_question_book` ADD COLUMN `chapter_id` INT COMMENT 'Chapter ID' AFTER `course_id`",
                    "ALTER TABLE `wrong_question_book` ADD COLUMN `weakness_analysis` JSON COMMENT 'Weakness analysis' AFTER `chapter_id`",
                    "ALTER TABLE `wrong_question_book` ADD COLUMN `socratic_session_id` VARCHAR(50) COMMENT 'Socratic session ID' AFTER `weakness_analysis`",
                    "ALTER TABLE `wrong_question_book` ADD COLUMN `review_plan_id` VARCHAR(50) COMMENT 'Review plan ID' AFTER `socratic_session_id`",
                    "ALTER TABLE `wrong_question_book` ADD COLUMN `similar_questions` JSON COMMENT 'Similar questions' AFTER `review_plan_id`",
                ]

                for sql in migrations:
                    try:
                        cursor.execute(sql)
                        print(f"  [OK] Executed: {sql[:60]}...")
                    except Exception as e:
                        print(f"  [ERROR] Failed: {sql[:60]}...")
                        print(f"    Error: {e}")

                # 添加索引
                try:
                    cursor.execute("ALTER TABLE `wrong_question_book` ADD INDEX `idx_course_id` (`course_id`)")
                    print("  [OK] Added index idx_course_id")
                except Exception as e:
                    if "Duplicate key name" in str(e):
                        print("  [OK] Index idx_course_id already exists")
                    else:
                        print(f"  [ERROR] Failed to add index: {e}")

            print("\nMigrating study_notes table...")

            # 检查字段是否已存在
            cursor.execute("SHOW COLUMNS FROM study_notes LIKE 'summary'")
            if cursor.fetchone():
                print("  [OK] summary field already exists, skipping")
            else:
                # 添加 study_notes 表的字段
                migrations = [
                    "ALTER TABLE `study_notes` ADD COLUMN `summary` TEXT COMMENT 'AI summary' AFTER `tags`",
                    "ALTER TABLE `study_notes` ADD COLUMN `ai_tags` JSON COMMENT 'AI tags' AFTER `summary`",
                    "ALTER TABLE `study_notes` ADD COLUMN `mindmap_id` INT COMMENT 'Mindmap ID' AFTER `ai_tags`",
                    "ALTER TABLE `study_notes` ADD COLUMN `optimized_content` TEXT COMMENT 'Optimized content' AFTER `mindmap_id`",
                ]

                for sql in migrations:
                    try:
                        cursor.execute(sql)
                        print(f"  [OK] Executed: {sql[:60]}...")
                    except Exception as e:
                        print(f"  [ERROR] Failed: {sql[:60]}...")
                        print(f"    Error: {e}")

            # 提交事务
            connection.commit()
            print("\n[SUCCESS] Database migration completed!")

    except Exception as e:
        connection.rollback()
        print(f"\n[ERROR] Migration failed: {e}")
        raise
    finally:
        connection.close()

if __name__ == "__main__":
    run_migration()
