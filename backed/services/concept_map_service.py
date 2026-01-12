"""
Concept Map Service
概念地图服务：基于共现策略构建概念图谱
"""
import uuid
import re
from typing import List, Dict, Any, Optional, Tuple
from collections import defaultdict, Counter
from sqlalchemy.orm import Session
from sqlalchemy import and_

from models import DocumentChunk, ConceptNode, ConceptEdge
from services.enhanced_rag_service import EnhancedRAGService
from services.ai_service import AIService


# 内置关键词列表（常见计算机科学概念）
BUILTIN_KEYWORDS = [
    "算法", "数据结构", "复杂度", "时间复杂度", "空间复杂度",
    "数组", "链表", "栈", "队列", "树", "二叉树", "图",
    "排序", "查找", "递归", "迭代", "动态规划",
    "贪心", "分治", "回溯", "深度优先", "广度优先",
    "哈希", "散列", "堆", "优先队列", "字典树",
    "面向对象", "封装", "继承", "多态", "抽象",
    "类", "对象", "方法", "属性", "接口",
    "数据库", "SQL", "索引", "事务", "并发",
    "网络", "协议", "HTTP", "TCP", "UDP",
    "机器学习", "深度学习", "神经网络", "模型", "训练",
    "RAG", "检索", "生成", "向量", "embedding",
    "LLM", "大模型", "提示词", "微调", "推理"
]


class ConceptMapService:
    """概念地图服务"""

    def __init__(self, db: Session):
        self.db = db
        self.ai_service = AIService()
        self.rag_service = EnhancedRAGService(db, self.ai_service)

    def rebuild_concept_map(
        self,
        course_id: Optional[int] = None,
        chapter_id: Optional[int] = None,
        max_nodes: int = 20,
        strategy: str = "cooccur"
    ) -> Tuple[int, int, str]:
        """
        重建概念地图

        Args:
            course_id: 课程ID
            chapter_id: 章节ID
            max_nodes: 最大节点数量
            strategy: 构建策略（目前仅支持cooccur）

        Returns:
            (nodes_count, edges_count, trace_id)
        """
        trace_id = str(uuid.uuid4())

        if strategy != "cooccur":
            raise ValueError(f"不支持的策略: {strategy}")

        # Step 1: 获取文档chunks
        chunks = self._get_chunks(course_id, chapter_id)
        if not chunks:
            raise ValueError("没有找到相关文档")

        # Step 2: 提取概念并统计频率
        concept_freq = self._extract_concepts_from_chunks(chunks)

        # Step 3: 选择top-k概念作为节点
        top_concepts = self._select_top_concepts(concept_freq, max_nodes)

        # Step 4: 构建共现矩阵
        cooccur_matrix = self._build_cooccur_matrix(chunks, top_concepts)

        # Step 5: 清空旧数据
        self._clear_old_concept_map(course_id, chapter_id)

        # Step 6: 保存节点
        node_map = self._save_concept_nodes(top_concepts, concept_freq, course_id, chapter_id)

        # Step 7: 保存边
        edges_count = self._save_concept_edges(cooccur_matrix, node_map)

        return len(node_map), edges_count, trace_id

    def get_concept_map_graph(
        self,
        course_id: Optional[int] = None,
        chapter_id: Optional[int] = None
    ) -> Tuple[List[Dict], List[Dict], str]:
        """
        获取概念地图图结构

        Returns:
            (nodes, edges, trace_id)
        """
        trace_id = str(uuid.uuid4())

        # 查询节点
        nodes_query = self.db.query(ConceptNode)
        if course_id:
            nodes_query = nodes_query.filter(ConceptNode.course_id == course_id)
        if chapter_id:
            nodes_query = nodes_query.filter(ConceptNode.chapter_id == chapter_id)

        nodes = nodes_query.all()
        if not nodes:
            return [], [], trace_id

        node_ids = [n.id for n in nodes]

        # 查询边
        edges = self.db.query(ConceptEdge).filter(
            and_(
                ConceptEdge.source_id.in_(node_ids),
                ConceptEdge.target_id.in_(node_ids)
            )
        ).all()

        # 转换为字典
        nodes_data = [
            {
                "id": n.id,
                "name": n.name,
                "frequency": n.frequency,
                "importance": n.importance
            }
            for n in nodes
        ]

        edges_data = [
            {
                "source_id": e.source_id,
                "target_id": e.target_id,
                "weight": e.weight,
                "cooccur_count": e.cooccur_count
            }
            for e in edges
        ]

        return nodes_data, edges_data, trace_id

    def get_node_detail(self, node_id: int) -> Tuple[Dict[str, Any], str]:
        """
        获取节点详情（使用LLM生成）

        Returns:
            (node_detail, trace_id)
        """
        trace_id = str(uuid.uuid4())

        # 查询节点
        node = self.db.query(ConceptNode).filter(ConceptNode.id == node_id).first()
        if not node:
            raise ValueError(f"节点不存在: {node_id}")

        # 使用RAG检索相关资料
        citations = self.rag_service.retrieve(
            query=node.name,
            course_id=node.course_id,
            chapter_id=node.chapter_id,
            top_k=5
        )

        # 使用LLM生成详细信息
        definition, misconceptions, example_questions = self._generate_node_detail_with_llm(
            node.name, citations
        )

        # 转换citations
        citations_data = [
            {
                "doc_id": c.doc_id,
                "source": c.source,
                "page": c.page,
                "snippet": c.snippet,
                "score": c.score
            }
            for c in citations
        ]

        node_detail = {
            "id": node.id,
            "name": node.name,
            "definition": definition,
            "misconceptions": misconceptions,
            "example_questions": example_questions,
            "citations": citations_data
        }

        return node_detail, trace_id

    def _get_chunks(
        self,
        course_id: Optional[int],
        chapter_id: Optional[int]
    ) -> List[DocumentChunk]:
        """获取文档chunks

        注意：course_id=None 表示查询所有课程的数据（不过滤）
        """
        query = self.db.query(DocumentChunk)
        # 只有明确指定了course_id才过滤，None表示查询所有
        if course_id is not None:
            query = query.filter(DocumentChunk.course_id == course_id)
        # 只有明确指定了chapter_id才过滤，None表示查询所有
        if chapter_id is not None:
            query = query.filter(DocumentChunk.chapter_id == chapter_id)
        return query.limit(500).all()

    def _extract_concepts_from_chunks(self, chunks: List[DocumentChunk]) -> Counter:
        """从chunks中提取概念并统计频率"""
        concept_freq = Counter()

        for chunk in chunks:
            content = chunk.content.lower()
            for keyword in BUILTIN_KEYWORDS:
                if keyword in content:
                    concept_freq[keyword] += content.count(keyword)

        return concept_freq

    def _select_top_concepts(self, concept_freq: Counter, max_nodes: int) -> List[str]:
        """选择top-k概念"""
        return [concept for concept, _ in concept_freq.most_common(max_nodes)]

    def _build_cooccur_matrix(
        self,
        chunks: List[DocumentChunk],
        concepts: List[str]
    ) -> Dict[Tuple[str, str], int]:
        """构建共现矩阵"""
        cooccur_matrix = defaultdict(int)

        for chunk in chunks:
            content = chunk.content.lower()
            # 找出在该chunk中出现的概念
            present_concepts = [c for c in concepts if c in content]

            # 统计共现
            for i, c1 in enumerate(present_concepts):
                for c2 in present_concepts[i + 1:]:
                    # 保证顺序一致
                    pair = tuple(sorted([c1, c2]))
                    cooccur_matrix[pair] += 1

        return cooccur_matrix

    def _clear_old_concept_map(
        self,
        course_id: Optional[int],
        chapter_id: Optional[int]
    ):
        """清空旧的概念地图数据"""
        nodes_query = self.db.query(ConceptNode)
        if course_id:
            nodes_query = nodes_query.filter(ConceptNode.course_id == course_id)
        if chapter_id:
            nodes_query = nodes_query.filter(ConceptNode.chapter_id == chapter_id)

        old_nodes = nodes_query.all()
        old_node_ids = [n.id for n in old_nodes]

        # 删除边
        if old_node_ids:
            self.db.query(ConceptEdge).filter(
                ConceptEdge.source_id.in_(old_node_ids)
            ).delete(synchronize_session=False)

        # 删除节点
        nodes_query.delete(synchronize_session=False)
        self.db.commit()

    def _save_concept_nodes(
        self,
        concepts: List[str],
        concept_freq: Counter,
        course_id: Optional[int],
        chapter_id: Optional[int]
    ) -> Dict[str, int]:
        """保存概念节点"""
        node_map = {}
        max_freq = max(concept_freq.values()) if concept_freq else 1

        for concept in concepts:
            freq = concept_freq[concept]
            importance = freq / max_freq  # 归一化

            node = ConceptNode(
                name=concept,
                frequency=freq,
                importance=importance,
                course_id=course_id,
                chapter_id=chapter_id
            )
            self.db.add(node)
            self.db.flush()
            node_map[concept] = node.id

        self.db.commit()
        return node_map

    def _save_concept_edges(
        self,
        cooccur_matrix: Dict[Tuple[str, str], int],
        node_map: Dict[str, int]
    ) -> int:
        """保存概念边"""
        edges_count = 0
        max_cooccur = max(cooccur_matrix.values()) if cooccur_matrix else 1

        for (c1, c2), count in cooccur_matrix.items():
            if count < 2:  # 过滤弱关联
                continue

            source_id = node_map.get(c1)
            target_id = node_map.get(c2)

            if source_id and target_id:
                weight = count / max_cooccur  # 归一化

                edge = ConceptEdge(
                    source_id=source_id,
                    target_id=target_id,
                    weight=weight,
                    cooccur_count=count
                )
                self.db.add(edge)
                edges_count += 1

        self.db.commit()
        return edges_count

    def _generate_node_detail_with_llm(
        self,
        concept_name: str,
        citations: List
    ) -> Tuple[str, List[str], List[str]]:
        """使用LLM生成节点详细信息"""
        # 构建上下文
        context = "\n\n".join([
            f"[来源: {c.source}, 页码: {c.page}]\n{c.snippet}"
            for c in citations[:3]
        ])

        prompt = f"""请基于以下资料，为概念"{concept_name}"生成详细信息：

{context}

请按以下格式输出（使用JSON格式）：
{{
  "definition": "概念的简洁定义（1-2句话）",
  "misconceptions": ["常见误区1", "常见误区2", "常见误区3"],
  "example_questions": ["示例问题1", "示例问题2", "示例问题3"]
}}

要求：
1. definition要准确、简洁
2. misconceptions要列出3个常见的理解误区
3. example_questions要列出3个有助于理解该概念的问题
"""

        try:
            response, _ = self.ai_service.chat(question=prompt)
            # 尝试解析JSON
            import json
            result = json.loads(response)
            return (
                result.get("definition", f"{concept_name}是一个重要的概念"),
                result.get("misconceptions", []),
                result.get("example_questions", [])
            )
        except Exception as e:
            # 兜底返回
            return (
                f"{concept_name}是一个重要的概念，需要深入理解",
                [f"误区：对{concept_name}的理解不够深入"],
                [f"什么是{concept_name}？", f"{concept_name}有哪些应用？"]
            )
