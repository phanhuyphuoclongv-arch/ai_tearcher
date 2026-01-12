"""
Knowledge Graph Module - 知识图谱模块
对应课程第8章：自然语言处理（NER、关系抽取）

功能:
1. 实体抽取 (NER) - 从文本中识别概念、术语、公式等
2. 关系抽取 - 识别实体间的关系
3. 图谱存储 - 存储和查询知识图谱
4. GraphRAG - 图谱增强的检索
"""

from .kg_builder import KnowledgeGraphBuilder, Entity, Relation
from .kg_store import KnowledgeGraphStore
from .graph_rag import GraphRAG

__all__ = [
    "KnowledgeGraphBuilder",
    "Entity",
    "Relation",
    "KnowledgeGraphStore",
    "GraphRAG",
]
