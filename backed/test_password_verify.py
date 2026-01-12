"""测试密码验证功能"""
from sqlalchemy import create_engine, text
from config import settings
from utils.auth import verify_password

def test_password_verification():
    try:
        engine = create_engine(settings.DATABASE_URL)
        with engine.connect() as connection:
            # 获取管理员用户的密码哈希
            result = connection.execute(
                text("SELECT email, password FROM user WHERE email = 'admin@aiteacher.com'")
            )
            user = result.fetchone()

            if not user:
                print("User not found!")
                return

            email, hashed_password = user
            print(f"Email: {email}")
            print(f"Hashed password: {hashed_password[:50]}...")

            # 测试不同的密码
            test_passwords = ["admin123", "teacher123", "student123", "123456", "password"]

            print("\nTesting passwords:")
            for pwd in test_passwords:
                try:
                    result = verify_password(pwd, hashed_password)
                    print(f"  {pwd}: {'SUCCESS' if result else 'FAILED'}")
                    if result:
                        print(f"\n*** CORRECT PASSWORD: {pwd} ***")
                        break
                except Exception as e:
                    print(f"  {pwd}: ERROR - {str(e)}")

    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_password_verification()
