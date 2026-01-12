"""直接测试登录逻辑"""
import sys
import traceback
from sqlalchemy.orm import Session
from database import SessionLocal
from routers.auth import login
from schemas.user import UserLogin

def test_login_direct():
    db = SessionLocal()
    try:
        # 创建登录请求
        login_data = UserLogin(
            email="admin@aiteacher.com",
            password="admin123"
        )

        print("Testing login with:")
        print(f"  Email: {login_data.email}")
        print(f"  Password: {login_data.password}")
        print()

        # 直接调用登录函数
        import asyncio
        result = asyncio.run(login(login_data, db))

        print("Login successful!")
        print(f"Access token: {result.access_token[:50]}...")
        print(f"User: {result.user.username}")
        print(f"Role: {result.user.role}")

    except Exception as e:
        print(f"Login failed with error:")
        print(f"Error type: {type(e).__name__}")
        print(f"Error message: {str(e)}")
        print()
        print("Full traceback:")
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    test_login_direct()
