"""检查数据库中的document_chunk数据"""
from sqlalchemy import create_engine, text
from config import settings

engine = create_engine(settings.DATABASE_URL)

with engine.connect() as conn:
    # 检查总数
    result = conn.execute(text("SELECT COUNT(*) as total FROM document_chunk"))
    total = result.scalar()
    print(f"数据库中共有 {total} 条document_chunk记录")

    # 检查course_id和chapter_id的情况
    result = conn.execute(text("""
        SELECT
            COUNT(*) as total,
            COUNT(course_id) as with_course,
            COUNT(chapter_id) as with_chapter,
            COUNT(CASE WHEN course_id IS NULL AND chapter_id IS NULL THEN 1 END) as both_null
        FROM document_chunk
    """))
    row = result.fetchone()
    print(f"\n统计信息:")
    print(f"  - 总记录数: {row[0]}")
    print(f"  - 有course_id的: {row[1]}")
    print(f"  - 有chapter_id的: {row[2]}")
    print(f"  - course_id和chapter_id都为NULL的: {row[3]}")

    # 显示前5条记录
    result = conn.execute(text("""
        SELECT id, course_id, chapter_id,
               LEFT(content, 50) as content_preview
        FROM document_chunk
        LIMIT 5
    """))
    print(f"\n前5条记录:")
    for row in result:
        print(f"  ID={row[0]}, course_id={row[1]}, chapter_id={row[2]}")
        print(f"    内容: {row[3]}...")
