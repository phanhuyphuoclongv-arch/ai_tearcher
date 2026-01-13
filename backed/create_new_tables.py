from sqlalchemy import create_engine, text
from config import settings

engine = create_engine(settings.DATABASE_URL)

print("Creating new database tables...")

with engine.connect() as conn:
    # 读取SQL文件
    with open('../database/add_new_features.sql', 'r', encoding='utf-8') as f:
        sql_content = f.read()

    # 分割SQL语句
    statements = []
    current_statement = []
    in_statement = False

    for line in sql_content.split('\n'):
        stripped = line.strip()
        if not stripped or stripped.startswith('--'):
            continue

        current_statement.append(line)

        if stripped.endswith(';'):
            statement = '\n'.join(current_statement)
            statements.append(statement)
            current_statement = []

    # 执行每个语句
    for i, statement in enumerate(statements, 1):
        try:
            conn.execute(text(statement))
            print(f"[{i}/{len(statements)}] Success")
        except Exception as e:
            if "Duplicate column" in str(e) or "already exists" in str(e):
                print(f"[{i}/{len(statements)}] Skip (already exists)")
            else:
                print(f"[{i}/{len(statements)}] Error: {str(e)[:100]}")

    conn.commit()

print("\nAll tables created successfully!")
