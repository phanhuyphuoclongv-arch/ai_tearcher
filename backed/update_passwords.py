"""生成正确的密码哈希并更新数据库"""
from sqlalchemy import create_engine, text
from config import settings
from utils.auth import get_password_hash

def update_user_passwords():
    try:
        engine = create_engine(settings.DATABASE_URL)

        # 生成正确的密码哈希
        admin_hash = get_password_hash("admin123")
        teacher_hash = get_password_hash("teacher123")
        student_hash = get_password_hash("student123")

        print("Generated password hashes:")
        print(f"admin123: {admin_hash[:50]}...")
        print(f"teacher123: {teacher_hash[:50]}...")
        print(f"student123: {student_hash[:50]}...")

        with engine.connect() as connection:
            # 更新管理员密码
            connection.execute(
                text("UPDATE user SET password = :password WHERE email = 'admin@aiteacher.com'"),
                {"password": admin_hash}
            )

            # 更新教师密码
            connection.execute(
                text("UPDATE user SET password = :password WHERE email = 'teacher@aiteacher.com'"),
                {"password": teacher_hash}
            )

            # 更新学生密码
            connection.execute(
                text("UPDATE user SET password = :password WHERE email = 'student@aiteacher.com'"),
                {"password": student_hash}
            )

            connection.commit()

        print("\nPasswords updated successfully!")
        print("\nTest accounts:")
        print("1. Admin: admin@aiteacher.com / admin123")
        print("2. Teacher: teacher@aiteacher.com / teacher123")
        print("3. Student: student@aiteacher.com / student123")

    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    update_user_passwords()
