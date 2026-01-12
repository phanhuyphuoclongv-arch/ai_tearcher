"""
Create test data for Study Agent testing
"""
from database import SessionLocal
from models import Course, Chapter, KBDocument, DocumentChunk
from datetime import datetime

def create_test_data():
    db = SessionLocal()

    try:
        # 1. Create a test course
        course = Course(
            title="数据结构与算法",
            description="计算机科学基础课程",
            teacher_id=1,
            status=1
        )
        db.add(course)
        db.flush()
        print(f"[OK] Created course: {course.title} (ID={course.id})")

        # 2. Create a test chapter
        chapter = Chapter(
            course_id=course.id,
            title="树与二叉树",
            content="本章介绍树的基本概念、二叉树的性质、遍历算法等内容。",
            sort_order=1
        )
        db.add(chapter)
        db.flush()
        print(f"[OK] Created chapter: {chapter.title} (ID={chapter.id})")

        # 3. Create a test document
        doc = KBDocument(
            course_id=course.id,
            title="树与二叉树讲义",
            file_name="tree_lecture.pdf",
            file_url="/uploads/tree_lecture.pdf",
            file_type="pdf",
            file_size=1024000,
            upload_user_id=1,
            status=1
        )
        db.add(doc)
        db.flush()
        print(f"[OK] Created document: {doc.title} (ID={doc.id})")

        # 4. Create document chunks with knowledge content
        chunks_data = [
            {
                "content": "树是一种非线性数据结构，由n个节点组成的有限集合。树具有以下特点：1) 有且仅有一个根节点；2) 除根节点外，每个节点有且仅有一个父节点；3) 从根到每个节点有唯一路径。",
                "section_title": "树的定义",
                "page_start": 1
            },
            {
                "content": "二叉树是每个节点最多有两个子节点的树结构。二叉树的性质包括：1) 第i层最多有2^(i-1)个节点；2) 深度为k的二叉树最多有2^k-1个节点；3) 叶子节点数等于度为2的节点数加1。",
                "section_title": "二叉树的性质",
                "page_start": 2
            },
            {
                "content": "二叉树的遍历方式有三种：前序遍历（根-左-右）、中序遍历（左-根-右）、后序遍历（左-右-根）。前序遍历常用于复制树结构，中序遍历可得到有序序列，后序遍历常用于释放内存。",
                "section_title": "二叉树遍历",
                "page_start": 3
            },
            {
                "content": "完全二叉树是除最后一层外，每层节点数都达到最大，且最后一层节点都集中在左侧。满二叉树是所有层的节点数都达到最大的二叉树。完全二叉树适合用数组存储。",
                "section_title": "特殊二叉树",
                "page_start": 4
            },
            {
                "content": "二叉搜索树（BST）是一种特殊的二叉树，满足：左子树所有节点值小于根节点，右子树所有节点值大于根节点。BST的查找、插入、删除操作平均时间复杂度为O(log n)。",
                "section_title": "二叉搜索树",
                "page_start": 5
            }
        ]

        for i, chunk_data in enumerate(chunks_data):
            chunk = DocumentChunk(
                doc_id=doc.id,
                course_id=course.id,
                chunk_id=i,
                content=chunk_data["content"],
                section_title=chunk_data["section_title"],
                page_start=chunk_data["page_start"],
                page_end=chunk_data["page_start"],
                source_name=doc.title
            )
            db.add(chunk)

        db.commit()
        print(f"[OK] Created {len(chunks_data)} document chunks")

        print("\n" + "="*60)
        print("Test data created successfully!")
        print("="*60)
        print(f"Course ID: {course.id}")
        print(f"Chapter ID: {chapter.id}")
        print(f"Document ID: {doc.id}")
        print(f"Document Chunks: {len(chunks_data)}")

        return course.id, chapter.id

    except Exception as e:
        db.rollback()
        print(f"Error creating test data: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    create_test_data()
