"""
GraphRAG - 图谱增强检索
结合知识图谱和向量检索，提升检索质量
对应课程第8章：自然语言处理
"""
import logging
import uuid
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


@dataclass
class GraphRAGResult:
    """GraphRAG检索结果"""
    answer: str = ""
    citations: List[Dict[str, Any]] = field(default_factory=list)
    graph_context: List[Dict[str, Any]] = field(default_factory=list)
    expanded_concepts: List[str] = field(default_factory=list)
    trace: Dict[str, Any] = field(default_factory=dict)


class GraphRAG:
    """
    图谱增强RAG

    检索流程:
    1. 从query中识别关键概念
    2. 在图谱中查找相关节点
    3. 扩展查询（加入关联概念）
    4. 向量检索
    5. 合并去重排序
    """

    def __init__(self, db: Session):
        """
        初始化GraphRAG

        Args:
            db: 数据库Session
        """
        self.db = db
        from services.ai_service import AIService
        self.ai_service = AIService()

    async def retrieve(
        self,
        query: str,
        course_id: Optional[int] = None,
        top_k: int = 5,
        use_graph: bool = True,
        graph_hops: int = 2
    ) -> GraphRAGResult:
        """
        图谱增强检索

        Args:
            query: 用户查询
            course_id: 课程ID
            top_k: 返回数量
            use_graph: 是否使用图谱增强
            graph_hops: 图谱扩展跳数

        Returns:
            GraphRAGResult: 检索结果
        """
        trace_id = str(uuid.uuid4())
        logger.info(f"[{trace_id}] GraphRAG retrieve: {query[:50]}...")

        trace = {
            "trace_id": trace_id,
            "original_query": query,
            "use_graph": use_graph,
            "steps": []
        }

        try:
            # Step 1: 从query中识别概念
            concepts = await self._extract_query_concepts(query)
            trace["steps"].append({
                "step": "extract_concepts",
                "concepts": concepts
            })

            # Step 2: 图谱扩展
            graph_context = []
            expanded_concepts = []

            if use_graph and concepts:
                graph_nodes = await self._find_graph_nodes(
                    concepts, course_id, graph_hops
                )
                graph_context = graph_nodes
                expanded_concepts = [n["name"] for n in graph_nodes]
                trace["steps"].append({
                    "step": "graph_expansion",
                    "nodes_found": len(graph_nodes)
                })

            # Step 3: 构建扩展查询
            expanded_query = self._build_expanded_query(query, expanded_concepts)
            trace["steps"].append({
                "step": "expand_query",
                "expanded_query": expanded_query[:200]
            })

            # Step 4: 向量检索
            vector_results = await self._vector_search(
                expanded_query, course_id, top_k
            )
            trace["steps"].append({
                "step": "vector_search",
                "results_count": len(vector_results)
            })

            # Step 5: 合并结果
            merged_results = self._merge_results(
                graph_context, vector_results, top_k
            )

            # Step 6: 生成答案
            answer = await self._generate_answer(
                query, merged_results, graph_context
            )

            return GraphRAGResult(
                answer=answer,
                citations=merged_results,
                graph_context=graph_context,
                expanded_concepts=expanded_concepts,
                trace=trace
            )

        except Exception as e:
            logger.error(f"[{trace_id}] GraphRAG error: {e}")
            trace["error"] = str(e)

            # 降级到普通RAG
            return await self._fallback_rag(query, course_id, top_k, trace)

    async def _extract_query_concepts(self, query: str) -> List[str]:
        """从查询中提取关键概念"""
        from services.ai_service import normalize_llm_output

        prompt = f"""请从以下问题中提取关键概念/术语（最多5个）。

问题：{query}

只输出概念名称，每行一个，不要编号或其他说明。如果没有明确的概念，输出"无"。"""

        try:
            response, _ = self.ai_service.chat(prompt)
            response = normalize_llm_output(response)

            if "无" in response:
                return []

            concepts = [c.strip() for c in response.strip().split("\n") if c.strip()]
            return concepts[:5]

        except Exception as e:
            logger.warning(f"Concept extraction error: {e}")
            return []

    async def _find_graph_nodes(
        self,
        concepts: List[str],
        course_id: Optional[int],
        hops: int
    ) -> List[Dict[str, Any]]:
        """在图谱中查找相关节点"""
        from .kg_store import get_kg_store

        kg_store = get_kg_store(self.db)
        all_nodes = []

        for concept in concepts:
            # 搜索匹配的实体
            entities = kg_store.search_entities(
                query=concept,
                course_id=course_id,
                limit=3
            )

            for entity in entities:
                all_nodes.append(entity)

                # 获取相关实体
                if hops > 0:
                    related = kg_store.get_related_entities(
                        entity_id=entity["id"],
                        hops=hops,
                        limit=5
                    )
                    all_nodes.extend(related)

        # 去重
        seen = set()
        unique_nodes = []
        for node in all_nodes:
            if node["id"] not in seen:
                seen.add(node["id"])
                unique_nodes.append(node)

        return unique_nodes[:20]

    def _build_expanded_query(
        self,
        original_query: str,
        expanded_concepts: List[str]
    ) -> str:
        """构建扩展查询"""
        if not expanded_concepts:
            return original_query

        # 添加相关概念到查询
        concepts_str = " ".join(expanded_concepts[:5])
        return f"{original_query} {concepts_str}"

    async def _vector_search(
        self,
        query: str,
        course_id: Optional[int],
        top_k: int
    ) -> List[Dict[str, Any]]:
        """向量检索"""
        from services.enhanced_rag_service import get_enhanced_rag_service

        try:
            rag_service = get_enhanced_rag_service(self.db)
            result = await rag_service.query(
                question=query,
                course_id=course_id,
                use_rerank=True,
                top_k=top_k
            )

            return [
                {
                    "doc_id": c.doc_id,
                    "source": c.source,
                    "page": c.page,
                    "snippet": c.snippet,
                    "score": c.score,
                    "type": "vector"
                }
                for c in result.citations
            ]

        except Exception as e:
            logger.warning(f"Vector search error: {e}")
            return []

    def _merge_results(
        self,
        graph_context: List[Dict[str, Any]],
        vector_results: List[Dict[str, Any]],
        top_k: int
    ) -> List[Dict[str, Any]]:
        """合并图谱和向量检索结果"""
        merged = []

        # 添加向量检索结果
        for result in vector_results:
            merged.append(result)

        # 如果向量结果不足，用图谱上下文补充
        if len(merged) < top_k and graph_context:
            for node in graph_context:
                if len(merged) >= top_k:
                    break
                if node.get("description"):
                    merged.append({
                        "source": f"知识图谱: {node['name']}",
                        "snippet": node.get("description", ""),
                        "score": node.get("importance", 0.5),
                        "type": "graph"
                    })

        return merged[:top_k]

    async def _generate_answer(
        self,
        query: str,
        citations: List[Dict[str, Any]],
        graph_context: List[Dict[str, Any]]
    ) -> str:
        """生成答案"""
        from services.ai_service import normalize_llm_output

        # 构建上下文
        context_parts = []

        # 添加检索结果
        for i, c in enumerate(citations[:5]):
            context_parts.append(f"[{i+1}] {c.get('snippet', '')}")

        # 添加图谱上下文
        if graph_context:
            graph_info = "相关概念：" + ", ".join([
                n["name"] for n in graph_context[:5]
            ])
            context_parts.append(graph_info)

        context = "\n\n".join(context_parts)

        prompt = f"""基于以下参考资料回答问题。

参考资料：
{context}

问题：{query}

请给出准确、详细的回答。如果参考资料不足以回答问题，请说明。"""

        try:
            response, _ = self.ai_service.chat(prompt)
            return normalize_llm_output(response)
        except Exception as e:
            logger.error(f"Answer generation error: {e}")
            return "抱歉，生成答案时出错。"

    async def _fallback_rag(
        self,
        query: str,
        course_id: Optional[int],
        top_k: int,
        trace: Dict[str, Any]
    ) -> GraphRAGResult:
        """降级到普通RAG"""
        logger.info("Falling back to standard RAG")
        trace["fallback"] = True

        vector_results = await self._vector_search(query, course_id, top_k)
        answer = await self._generate_answer(query, vector_results, [])

        return GraphRAGResult(
            answer=answer,
            citations=vector_results,
            graph_context=[],
            expanded_concepts=[],
            trace=trace
        )


def get_graph_rag(db: Session) -> GraphRAG:
    """获取GraphRAG实例"""
    return GraphRAG(db)
