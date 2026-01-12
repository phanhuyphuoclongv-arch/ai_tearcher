"""Execute database migration for Agentic RAG tables"""
import pymysql
from config import settings

def run_migration():
    """Run the SQL migration to create new tables"""

    # Read SQL file
    with open('migrations/add_agentic_rag_tables.sql', 'r', encoding='utf-8') as f:
        sql_content = f.read()

    # Split into individual statements
    statements = [s.strip() for s in sql_content.split(';') if s.strip() and not s.strip().startswith('--')]

    # Connect to database
    connection = pymysql.connect(
        host='localhost',
        user='root',
        password='123456',
        database='ai_teacher',
        charset='utf8mb4'
    )

    try:
        with connection.cursor() as cursor:
            for i, statement in enumerate(statements, 1):
                if statement:
                    print(f"Executing statement {i}/{len(statements)}...")
                    cursor.execute(statement)
                    print(f"  [OK] Success")

            connection.commit()
            print("\n" + "="*60)
            print("[OK] All Agentic RAG tables created successfully!")
            print("="*60)

    except Exception as e:
        connection.rollback()
        print(f"\n[ERROR] Error: {e}")
        raise
    finally:
        connection.close()

if __name__ == "__main__":
    run_migration()
