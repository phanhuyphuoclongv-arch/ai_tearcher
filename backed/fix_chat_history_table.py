"""
修复 chat_history 表 - 添加缺失的列
"""
import pymysql

def fix_chat_history():
    """添加缺失的 conversation_id 和 role 列"""
    connection = pymysql.connect(
        host='localhost',
        user='root',
        password='123456',
        database='ai_teacher',
        charset='utf8mb4'
    )

    alter_statements = [
        # 添加 conversation_id 列
        """
        ALTER TABLE chat_history
        ADD COLUMN IF NOT EXISTS conversation_id VARCHAR(100)
        AFTER session_id
        """,
        # 添加 role 列
        """
        ALTER TABLE chat_history
        ADD COLUMN IF NOT EXISTS role VARCHAR(20) DEFAULT 'user'
        AFTER conversation_id
        """,
        # 添加 citations_json 列
        """
        ALTER TABLE chat_history
        ADD COLUMN IF NOT EXISTS citations_json JSON
        AFTER kb_references
        """,
        # 添加 trace_id 列
        """
        ALTER TABLE chat_history
        ADD COLUMN IF NOT EXISTS trace_id VARCHAR(100)
        AFTER citations_json
        """
    ]

    try:
        with connection.cursor() as cursor:
            print("=" * 60)
            print("修复 chat_history 表")
            print("=" * 60)

            # 先检查表结构
            cursor.execute("DESCRIBE chat_history")
            columns = [row[0] for row in cursor.fetchall()]
            print(f"\n当前列: {columns}")

            # 逐个添加缺失的列
            columns_to_add = {
                'conversation_id': "ALTER TABLE chat_history ADD COLUMN conversation_id VARCHAR(100) AFTER session_id",
                'role': "ALTER TABLE chat_history ADD COLUMN role VARCHAR(20) DEFAULT 'user' AFTER conversation_id",
                'citations_json': "ALTER TABLE chat_history ADD COLUMN citations_json JSON AFTER kb_references",
                'trace_id': "ALTER TABLE chat_history ADD COLUMN trace_id VARCHAR(100) AFTER citations_json"
            }

            for col_name, sql in columns_to_add.items():
                if col_name not in columns:
                    try:
                        print(f"\n添加列: {col_name}")
                        cursor.execute(sql)
                        connection.commit()
                        print(f"  [OK] 列 '{col_name}' 添加成功")
                    except Exception as e:
                        if "Duplicate column" in str(e):
                            print(f"  [SKIP] 列 '{col_name}' 已存在")
                        else:
                            print(f"  [ERROR] 添加 '{col_name}' 失败: {e}")
                else:
                    print(f"\n  [SKIP] 列 '{col_name}' 已存在")

            # 添加索引
            print("\n添加索引...")
            try:
                cursor.execute("CREATE INDEX idx_conversation_id ON chat_history(conversation_id)")
                connection.commit()
                print("  [OK] 索引 idx_conversation_id 创建成功")
            except Exception as e:
                if "Duplicate" in str(e):
                    print("  [SKIP] 索引已存在")
                else:
                    print(f"  [INFO] 索引: {e}")

            # 验证修复结果
            print("\n" + "=" * 60)
            print("验证修复结果")
            print("=" * 60)
            cursor.execute("DESCRIBE chat_history")
            for row in cursor.fetchall():
                print(f"  {row[0]}: {row[1]}")

            print("\n[DONE] chat_history 表修复完成!")

    except Exception as e:
        print(f"\n[ERROR] 数据库错误: {e}")
        raise
    finally:
        connection.close()

if __name__ == "__main__":
    fix_chat_history()
