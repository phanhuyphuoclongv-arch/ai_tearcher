"""创建测试用户（如果密码不是123456的话）"""
from sqlalchemy import create_engine, text
from config import settings
from utils.auth import get_password_hash

def reset_passwords():
    try:
        engine = create_engine(settings.DATABASE_URL)
        with engine.connect() as connection:
            # 为所有用户设置密码为 123456
            hashed_password = get_password_hash("123456")

            connection.execute(
                text("UPDATE user SET password = :password WHERE email IN ('admin@aiteacher.com', 'teacher@aiteacher.com', 'student@aiteacher.com')"),
                {"password": hashed_password}
            )
            connection.commit()

            print("已将所有测试用户的密码重置为: 123456")
            print("\n可用的测试账号:")
            print("1. 管理员: admin@aiteacher.com / 123456")
            print("2. 教师: teacher@aiteacher.com / 123456")
            print("3. 学生: student@aiteacher.com / 123456")

    except Exception as e:
        print(f"重置密码失败: {str(e)}")

if __name__ == "__main__":
    reset_passwords()
