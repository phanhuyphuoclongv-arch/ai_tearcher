# -*- coding: utf-8 -*-
"""
执行SQL脚本创建漫画表
"""
import pymysql
import re

# 读取.env文件
env_file = 'E:/AI_class_project/ai/backed/.env'
env_vars = {}
with open(env_file, 'r', encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            key, value = line.split('=', 1)
            env_vars[key.strip()] = value.strip()

# 解析数据库URL
database_url = env_vars.get('DATABASE_URL', '')
match = re.match(r'mysql\+pymysql://(\w+):([^@]+)@([^:]+):(\d+)/(\w+)', database_url)
if match:
    user, password, host, port, database = match.groups()
else:
    print("无法解析数据库URL")
    exit(1)

# 连接数据库
connection = pymysql.connect(
    host=host,
    port=int(port),
    user=user,
    password=password,
    database=database
)

try:
    # 读取SQL文件
    with open('E:/AI_class_project/ai/database/create_comic_tables.sql', 'r', encoding='utf-8') as f:
        sql_content = f.read()

    with connection.cursor() as cursor:
        # 分割SQL语句
        statements = []
        current_statement = []
        in_insert = False

        for line in sql_content.split('\n'):
            line = line.strip()

            # 跳过注释和空行
            if not line or line.startswith('--'):
                continue

            # 检测INSERT语句
            if line.upper().startswith('INSERT'):
                in_insert = True

            if in_insert:
                current_statement.append(line)
                # 检查是否是INSERT语句的结尾
                if line.endswith(');'):
                    in_insert = False
                    statements.append(' '.join(current_statement))
                    current_statement = []
            else:
                current_statement.append(line)
                # 检查是否是CREATE语句的结尾
                if line.endswith(';'):
                    statements.append(' '.join(current_statement))
                    current_statement = []

        # 执行每条SQL语句
        for i, statement in enumerate(statements, 1):
            try:
                print(f"执行第 {i} 条SQL语句...")
                cursor.execute(statement)
                print(f"[OK] 第 {i} 条SQL执行成功")
            except Exception as e:
                if "Duplicate column" in str(e) or "already exists" in str(e):
                    print(f"[SKIP] 第 {i} 条SQL跳过（表或字段已存在）")
                else:
                    print(f"[ERROR] 第 {i} 条SQL执行失败: {e}")

        connection.commit()
        print("\n[OK] 所有SQL执行完成！")

        # 显示创建的表
        print("\n当前数据库中的漫画相关表:")
        cursor.execute("SHOW TABLES LIKE 'comic%'")
        tables = cursor.fetchall()
        for table in tables:
            print(f"  - {table[0]}")

except Exception as e:
    print(f"错误: {e}")
    connection.rollback()
finally:
    connection.close()
