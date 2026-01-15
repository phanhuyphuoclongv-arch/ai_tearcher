# -*- coding: utf-8 -*-
"""
数据库迁移脚本 - 添加AI增强字段
"""
import pymysql
import sys

# 数据库连接配置
DB_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': '817988wxt',
    'database': 'ai_teacher',
    'charset': 'utf8mb4'
}

# SQL迁移语句
MIGRATION_SQL = """
ALTER TABLE study_notes ADD COLUMN summary TEXT COMMENT 'AI摘要';
ALTER TABLE study_notes ADD COLUMN ai_tags JSON COMMENT 'AI生成的标签';
ALTER TABLE study_notes ADD COLUMN mindmap_id INT COMMENT '关联思维导图ID';
ALTER TABLE study_notes ADD COLUMN optimized_content TEXT COMMENT '优化后内容';
ALTER TABLE wrong_question_book ADD COLUMN weakness_analysis JSON COMMENT '薄弱点分析';
ALTER TABLE wrong_question_book ADD COLUMN socratic_session_id VARCHAR(50) COMMENT '引导会话ID';
ALTER TABLE wrong_question_book ADD COLUMN review_plan_id VARCHAR(50) COMMENT '复习计划ID';
ALTER TABLE wrong_question_book ADD COLUMN similar_questions JSON COMMENT '相似题目ID列表';
"""

def run_migration():
    """执行数据库迁移"""
    connection = None
    try:
        print("Connecting to database...")
        connection = pymysql.connect(**DB_CONFIG)
        cursor = connection.cursor()

        sql_statements = [s.strip() for s in MIGRATION_SQL.split(';') if s.strip()]
        print(f"Executing {len(sql_statements)} SQL statements...")

        for i, sql in enumerate(sql_statements, 1):
            try:
                print(f"[{i}/{len(sql_statements)}] {sql[:60]}...")
                cursor.execute(sql)
                connection.commit()
                print(f"[OK] Statement {i} executed successfully")
            except pymysql.err.OperationalError as e:
                if e.args[0] == 1060:
                    print(f"[SKIP] Statement {i}: Column already exists")
                else:
                    raise

        print("\n[SUCCESS] Database migration completed!")
        return True

    except Exception as e:
        print(f"\n[ERROR] Migration failed: {e}")
        if connection:
            connection.rollback()
        return False

    finally:
        if connection:
            connection.close()
            print("Database connection closed")

if __name__ == "__main__":
    success = run_migration()
    sys.exit(0 if success else 1)
