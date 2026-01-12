"""
Check and fix database tables for Agentic RAG
"""
import pymysql

def check_tables():
    """Check which Agentic RAG tables exist"""
    connection = pymysql.connect(
        host='localhost',
        user='root',
        password='123456',
        database='ai_teacher',
        charset='utf8mb4'
    )

    try:
        with connection.cursor() as cursor:
            # Check for Agentic RAG tables
            tables_to_check = ['user_profile', 'learning_progress', 'quiz_attempt', 'document_chunk']

            print("="*60)
            print("Checking Agentic RAG Tables")
            print("="*60)

            existing_tables = []
            missing_tables = []

            for table in tables_to_check:
                cursor.execute(f"SHOW TABLES LIKE '{table}'")
                result = cursor.fetchone()
                if result:
                    print(f"[OK] Table '{table}' exists")
                    existing_tables.append(table)
                else:
                    print(f"[MISSING] Table '{table}' does not exist")
                    missing_tables.append(table)

            print("\n" + "="*60)
            print(f"Summary: {len(existing_tables)}/{len(tables_to_check)} tables exist")
            print("="*60)

            return missing_tables

    finally:
        connection.close()

def create_missing_tables(missing_tables):
    """Create missing tables"""
    if not missing_tables:
        print("\nAll tables exist. No action needed.")
        return

    print(f"\nCreating {len(missing_tables)} missing tables...")

    connection = pymysql.connect(
        host='localhost',
        user='root',
        password='123456',
        database='ai_teacher',
        charset='utf8mb4'
    )

    try:
        with connection.cursor() as cursor:
            # Read and execute SQL file
            with open('migrations/add_agentic_rag_tables.sql', 'r', encoding='utf-8') as f:
                sql_content = f.read()

            # Split into statements
            statements = [s.strip() for s in sql_content.split(';') if s.strip() and not s.strip().startswith('--')]

            for statement in statements:
                if any(table in statement.lower() for table in missing_tables):
                    try:
                        cursor.execute(statement)
                        print(f"[OK] Executed statement")
                    except Exception as e:
                        print(f"[ERROR] {e}")

            connection.commit()
            print("\n[OK] Missing tables created successfully!")

    except Exception as e:
        connection.rollback()
        print(f"\n[ERROR] Failed to create tables: {e}")
        raise
    finally:
        connection.close()

if __name__ == "__main__":
    missing = check_tables()
    if missing:
        create_missing_tables(missing)
        print("\nVerifying tables were created...")
        check_tables()
