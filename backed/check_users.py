"""检查数据库中的用户"""
from sqlalchemy import create_engine, text
from config import settings

def check_users():
    try:
        engine = create_engine(settings.DATABASE_URL)
        with engine.connect() as connection:
            result = connection.execute(text("SELECT id, email, username, role FROM user"))
            users = result.fetchall()

            print(f"数据库中共有 {len(users)} 个用户:")
            if users:
                for user in users:
                    print(f"  ID: {user[0]}, Email: {user[1]}, Username: {user[2]}, Role: {user[3]}")
            else:
                print("  数据库中没有用户!")
                print("  需要先注册一个用户或创建测试用户")

            return users
    except Exception as e:
        print(f"查询失败: {str(e)}")
        return []

if __name__ == "__main__":
    check_users()
