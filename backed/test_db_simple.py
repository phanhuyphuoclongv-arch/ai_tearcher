"""简单的数据库连接测试"""
from sqlalchemy import create_engine, text
from config import settings

def test_connection():
    try:
        engine = create_engine(settings.DATABASE_URL)
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            print("数据库连接成功!")

            result = connection.execute(text("SELECT DATABASE()"))
            db_name = result.fetchone()[0]
            print(f"当前数据库: {db_name}")

            result = connection.execute(text("SELECT VERSION()"))
            version = result.fetchone()[0]
            print(f"MySQL版本: {version}")

            return True
    except Exception as e:
        print(f"数据库连接失败!")
        print(f"错误: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_connection()
    if success:
        print("\n=== 连接测试通过 ===")
    else:
        print("\n=== 连接测试失败 ===")
