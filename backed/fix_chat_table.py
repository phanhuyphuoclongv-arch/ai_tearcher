from sqlalchemy import create_engine, text
from config import settings

# 连接数据库
engine = create_engine(settings.DATABASE_URL)

print("Fixing chat_history table structure...")

with engine.connect() as conn:
    # 添加缺失的列
    columns_to_add = {
        'conversation_id': 'VARCHAR(100) DEFAULT NULL COMMENT \'conversation_id\'',
        'role': 'VARCHAR(20) DEFAULT \'user\' COMMENT \'role\'',
        'chapter_id': 'INT DEFAULT NULL COMMENT \'chapter_id\'',
        'citations_json': 'TEXT DEFAULT NULL COMMENT \'citations_json\'',
        'trace_id': 'VARCHAR(100) DEFAULT NULL COMMENT \'trace_id\''
    }

    for column, definition in columns_to_add.items():
        try:
            conn.execute(text(f"ALTER TABLE chat_history ADD COLUMN {column} {definition}"))
            print(f"[OK] Added column: {column}")
        except Exception as e:
            if "Duplicate column" in str(e):
                print(f"[SKIP] Column exists: {column}")
            else:
                print(f"[ERROR] Failed to add {column}: {e}")

    conn.commit()

print("\nDone! Please restart backend server.")
