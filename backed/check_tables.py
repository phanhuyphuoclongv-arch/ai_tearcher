"""检查数据库表是否存在"""
from sqlalchemy import create_engine, text, inspect
from config import settings

def check_tables():
    try:
        engine = create_engine(settings.DATABASE_URL)
        inspector = inspect(engine)

        # 获取所有表名
        tables = inspector.get_table_names()

        print(f"数据库: ai_teacher")
        print(f"找到 {len(tables)} 个表:")

        if tables:
            for table in tables:
                print(f"  - {table}")
        else:
            print("  警告: 数据库中没有表!")
            print("  需要运行数据库迁移或初始化脚本")

        return tables
    except Exception as e:
        print(f"检查表失败: {str(e)}")
        return []

if __name__ == "__main__":
    check_tables()
