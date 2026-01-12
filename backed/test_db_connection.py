"""测试数据库连接"""
from sqlalchemy import create_engine, text
from config import settings

def test_connection():
    try:
        # 创建数据库引擎
        engine = create_engine(settings.DATABASE_URL, echo=True)

        # 尝试连接
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            print("✓ 数据库连接成功！")
            print(f"✓ 数据库URL: {settings.DATABASE_URL.replace('123456', '******')}")

            # 检查数据库是否存在
            result = connection.execute(text("SELECT DATABASE()"))
            db_name = result.fetchone()[0]
            print(f"✓ 当前数据库: {db_name}")

            return True
    except Exception as e:
        print(f"✗ 数据库连接失败！")
        print(f"✗ 错误信息: {str(e)}")
        return False

if __name__ == "__main__":
    test_connection()
