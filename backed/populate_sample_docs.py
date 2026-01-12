"""
Populate sample document chunks for RAG demonstration
"""
import pymysql
from datetime import datetime

def populate_sample_docs():
    """Add sample document chunks about RAG, AI, and related topics"""

    connection = pymysql.connect(
        host='localhost',
        user='root',
        password='123456',
        database='ai_teacher',
        charset='utf8mb4'
    )

    sample_chunks = [
        {
            "doc_id": 1,
            "course_id": 1,
            "chapter_id": 1,
            "chunk_id": 1,
            "content": "RAG（Retrieval-Augmented Generation，检索增强生成）是一种结合了信息检索和文本生成的AI技术。它通过从外部知识库检索相关信息，然后将这些信息作为上下文提供给大语言模型，从而生成更准确、更有依据的回答。",
            "source_name": "RAG技术介绍.pdf",
            "page_start": 1,
            "page_end": 1,
            "section_title": "什么是RAG"
        },
        {
            "doc_id": 1,
            "course_id": 1,
            "chapter_id": 1,
            "chunk_id": 2,
            "content": "RAG系统的核心优势在于：1) 可以访问最新的外部知识，不受模型训练数据的时间限制；2) 回答可追溯，每个答案都有明确的来源引用；3) 减少模型幻觉，因为答案基于实际检索到的文档内容。",
            "source_name": "RAG技术介绍.pdf",
            "page_start": 1,
            "page_end": 2,
            "section_title": "RAG的优势"
        },
        {
            "doc_id": 1,
            "course_id": 1,
            "chapter_id": 1,
            "chunk_id": 3,
            "content": "向量数据库是RAG系统的关键组件。它将文档转换为向量表示（embeddings），并支持高效的相似度搜索。常见的向量数据库包括Chroma、Pinecone、Weaviate等。",
            "source_name": "RAG技术介绍.pdf",
            "page_start": 2,
            "page_end": 2,
            "section_title": "向量数据库"
        },
        {
            "doc_id": 2,
            "course_id": 1,
            "chapter_id": 1,
            "chunk_id": 4,
            "content": "混合检索（Hybrid Retrieval）结合了向量检索和关键词检索（如BM25）的优势。向量检索擅长语义匹配，而BM25擅长精确关键词匹配。通过加权组合两种方法，可以获得更好的检索效果。",
            "source_name": "高级RAG技术.pdf",
            "page_start": 3,
            "page_end": 3,
            "section_title": "混合检索"
        },
        {
            "doc_id": 2,
            "course_id": 1,
            "chapter_id": 1,
            "chunk_id": 5,
            "content": "Rerank（重排序）是RAG系统中的重要优化技术。在初步检索后，使用更精确的模型对候选文档进行二次排序，将最相关的文档排在前面。这可以显著提高最终答案的质量。",
            "source_name": "高级RAG技术.pdf",
            "page_start": 4,
            "page_end": 4,
            "section_title": "Rerank重排序"
        },
        {
            "doc_id": 3,
            "course_id": 1,
            "chapter_id": 2,
            "chunk_id": 6,
            "content": "Agent（智能体）是能够感知环境、做出决策并采取行动的AI系统。与传统的单次问答不同，Agent可以使用工具、执行多步骤任务，并根据反馈调整策略。",
            "source_name": "AI Agent基础.pdf",
            "page_start": 1,
            "page_end": 1,
            "section_title": "什么是Agent"
        },
        {
            "doc_id": 3,
            "course_id": 1,
            "chapter_id": 2,
            "chunk_id": 7,
            "content": "LangChain是一个用于构建LLM应用的开源框架。它提供了链式调用、Agent工具、记忆管理等功能，简化了复杂AI应用的开发过程。",
            "source_name": "AI Agent基础.pdf",
            "page_start": 2,
            "page_end": 2,
            "section_title": "LangChain框架"
        },
        {
            "doc_id": 4,
            "course_id": 1,
            "chapter_id": 2,
            "chunk_id": 8,
            "content": "评估RAG系统的关键指标包括：Recall@K（检索召回率）、Precision（精确率）、Faithfulness（忠实度，答案是否基于检索内容）、Latency（响应时间）等。",
            "source_name": "RAG评测方法.pdf",
            "page_start": 5,
            "page_end": 5,
            "section_title": "评测指标"
        },
        {
            "doc_id": 4,
            "course_id": 1,
            "chapter_id": 2,
            "chunk_id": 9,
            "content": "提示注入（Prompt Injection）是RAG系统面临的安全威胁。攻击者可能在文档中嵌入恶意指令，试图操纵模型的行为。防护措施包括输入过滤、内容审查和权限控制。",
            "source_name": "RAG安全.pdf",
            "page_start": 6,
            "page_end": 6,
            "section_title": "安全防护"
        },
        {
            "doc_id": 5,
            "course_id": 1,
            "chapter_id": 3,
            "chunk_id": 10,
            "content": "Few-shot Learning（少样本学习）是一种通过在提示词中提供少量示例来引导模型行为的技术。这种方法不需要重新训练模型，就能让模型快速适应新任务。",
            "source_name": "Prompt工程.pdf",
            "page_start": 7,
            "page_end": 7,
            "section_title": "Few-shot Learning"
        }
    ]

    try:
        with connection.cursor() as cursor:
            print("="*60)
            print("Populating Sample Document Chunks")
            print("="*60)

            for i, chunk in enumerate(sample_chunks, 1):
                # Calculate text hash
                import hashlib
                text_hash = hashlib.md5(chunk["content"].encode()).hexdigest()

                sql = """
                    INSERT INTO document_chunk
                    (doc_id, course_id, chapter_id, chunk_id, content, text_hash,
                     page_start, page_end, section_title, source_name, create_time)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """

                cursor.execute(sql, (
                    chunk["doc_id"],
                    chunk["course_id"],
                    chunk["chapter_id"],
                    chunk["chunk_id"],
                    chunk["content"],
                    text_hash,
                    chunk["page_start"],
                    chunk["page_end"],
                    chunk["section_title"],
                    chunk["source_name"],
                    datetime.now()
                ))

                print(f"[{i}/10] Added: {chunk['section_title']} from {chunk['source_name']}")

            connection.commit()

            # Verify
            cursor.execute("SELECT COUNT(*) FROM document_chunk")
            count = cursor.fetchone()[0]

            print("\n" + "="*60)
            print(f"[OK] Successfully added {len(sample_chunks)} document chunks")
            print(f"[OK] Total chunks in database: {count}")
            print("="*60)

    except Exception as e:
        connection.rollback()
        print(f"\n[ERROR] Failed to populate documents: {e}")
        raise
    finally:
        connection.close()

if __name__ == "__main__":
    populate_sample_docs()
