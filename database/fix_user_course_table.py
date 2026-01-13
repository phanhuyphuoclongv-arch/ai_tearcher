# -*- coding: utf-8 -*-
"""
修复 user_course 表，添加缺失的 create_time 和 update_time 字段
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
# 格式: mysql+pymysql://user:password@host:port/database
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
    with connection.cursor() as cursor:
        # 检查字段是否已存在
        cursor.execute("SHOW COLUMNS FROM user_course LIKE 'create_time'")
        create_exists = cursor.fetchone()

        cursor.execute("SHOW COLUMNS FROM user_course LIKE 'update_time'")
        update_exists = cursor.fetchone()

        if not create_exists:
            print("Adding create_time field...")
            cursor.execute("""
                ALTER TABLE user_course
                ADD COLUMN create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            """)
            print("create_time field added successfully")
        else:
            print("create_time field already exists")

        if not update_exists:
            print("Adding update_time field...")
            cursor.execute("""
                ALTER TABLE user_course
                ADD COLUMN update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            """)
            print("update_time field added successfully")
        else:
            print("update_time field already exists")

        connection.commit()
        print("\nuser_course table fixed successfully!")

        # 显示表结构
        print("\nCurrent user_course table structure:")
        cursor.execute("DESCRIBE user_course")
        for row in cursor.fetchall():
            print(f"  {row[0]:<25} {row[1]:<20} {row[2]:<10} {row[3]:<10} {row[4] or ''}")

except Exception as e:
    print(f"Error: {e}")
    connection.rollback()
finally:
    connection.close()
