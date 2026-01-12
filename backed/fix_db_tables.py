"""
Fix concept map database tables - Add missing columns
自动修复概念地图数据库表结构
"""
import pymysql

def fix_tables():
    connection = pymysql.connect(
        host='localhost',
        user='root',
        password='123456',
        database='ai_teacher',
        charset='utf8mb4'
    )

    try:
        with connection.cursor() as cursor:
            # 检查并添加 concept_node.frequency
            cursor.execute("""
                SELECT COUNT(*) FROM information_schema.COLUMNS
                WHERE TABLE_SCHEMA = 'ai_teacher'
                AND TABLE_NAME = 'concept_node'
                AND COLUMN_NAME = 'frequency'
            """)
            if cursor.fetchone()[0] == 0:
                print("Adding concept_node.frequency...")
                cursor.execute("ALTER TABLE concept_node ADD COLUMN frequency INT DEFAULT 0 COMMENT '出现频率'")
                print("  Done!")
            else:
                print("concept_node.frequency already exists")

            # 检查并添加 concept_node.importance
            cursor.execute("""
                SELECT COUNT(*) FROM information_schema.COLUMNS
                WHERE TABLE_SCHEMA = 'ai_teacher'
                AND TABLE_NAME = 'concept_node'
                AND COLUMN_NAME = 'importance'
            """)
            if cursor.fetchone()[0] == 0:
                print("Adding concept_node.importance...")
                cursor.execute("ALTER TABLE concept_node ADD COLUMN importance FLOAT DEFAULT 0.0 COMMENT '重要性分数 0-1'")
                print("  Done!")
            else:
                print("concept_node.importance already exists")

            # 检查并添加 concept_edge.cooccur_count
            cursor.execute("""
                SELECT COUNT(*) FROM information_schema.COLUMNS
                WHERE TABLE_SCHEMA = 'ai_teacher'
                AND TABLE_NAME = 'concept_edge'
                AND COLUMN_NAME = 'cooccur_count'
            """)
            if cursor.fetchone()[0] == 0:
                print("Adding concept_edge.cooccur_count...")
                cursor.execute("ALTER TABLE concept_edge ADD COLUMN cooccur_count INT DEFAULT 0 COMMENT '共现次数'")
                print("  Done!")
            else:
                print("concept_edge.cooccur_count already exists")

            # 修改 relation_type 枚举
            print("Updating concept_edge.relation_type enum...")
            cursor.execute("""
                ALTER TABLE concept_edge
                MODIFY COLUMN relation_type ENUM('related_to','prerequisite','similar','cooccur')
                NOT NULL DEFAULT 'cooccur' COMMENT '关系类型'
            """)
            print("  Done!")

            connection.commit()
            print("\n=== All fixes applied successfully! ===")

            # 显示最终表结构
            print("\n--- concept_node columns ---")
            cursor.execute("SHOW COLUMNS FROM concept_node")
            for row in cursor.fetchall():
                print(f"  {row[0]}: {row[1]}")

            print("\n--- concept_edge columns ---")
            cursor.execute("SHOW COLUMNS FROM concept_edge")
            for row in cursor.fetchall():
                print(f"  {row[0]}: {row[1]}")

    except Exception as e:
        print(f"Error: {e}")
        connection.rollback()
    finally:
        connection.close()

if __name__ == "__main__":
    fix_tables()
