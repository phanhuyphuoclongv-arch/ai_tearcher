"""
Knowledge Agent - 知识检索专家
负责RAG检索、知识图谱查询、概念解释等
"""
import logging
import time
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from .base_agent import BaseAgent, AgentType, AgentTool, AgentResponse

logger = logging.getLogger(__name__)


class KnowledgeAgent(BaseAgent):
    """
    知识检索Agent - 负责RAG检索和知识解答

    工具集:
    1. search_knowledge_base: 向量检索
    2. query_knowledge_graph: 知识图谱查询（如果实现）
    3. explain_concept: 概念深度解释
    """

    def __init__(self, db: Session):
        """
        初始化知识检索Agent

        Args:
            db: 数据库Session
        """
        self.db = db
        super().__init__(
            agent_type=AgentType.KNOWLEDGE,
            name="知识检索专家",
            description="负责从知识库中检索相关信息，解答知识性问题，解释概念"
        )

    def _init_tools(self):
        """初始化工具列表"""
        self.tools = [
            AgentTool(
                name="search_knowledge_base",
                description="搜索课程知识库，返回相关文档片段和答案",
                parameters={
                    "query": "搜索关键词或问题",
                    "course_id": "课程ID（可选）",
                    "top_k": "返回数量，默认5"
                },
                required_params=["query"]
            ),
            AgentTool(
                name="explain_concept",
                description="深度解释某个概念，包含定义、示例、关联概念",
                parameters={
                    "concept": "概念名称",
                    "depth": "解释深度: basic/intermediate/advanced",
                    "course_id": "课程ID（可选）"
                },
                required_params=["concept"]
            ),
            AgentTool(
                name="get_related_concepts",
                description="获取与某个概念相关的其他概念",
                parameters={
                    "concept": "概念名称",
                    "course_id": "课程ID（可选）"
                },
                required_params=["concept"]
            )
        ]

    async def execute(self, task: Dict[str, Any], context: Dict[str, Any]) -> AgentResponse:
        """
        执行知识检索任务

        Args:
            task: 任务描述，包含:
                - action: 动作类型 (search/explain/related)
                - query: 查询内容
                - params: 其他参数
            context: 上下文信息

        Returns:
            AgentResponse: 执行结果
        """
        start_time = time.time()
        trace_id = context.get("trace_id", "")

        try:
            action = task.get("action", "search")
            query = task.get("query", "")
            course_id = context.get("course_id")

            logger.info(f"[{trace_id}] KnowledgeAgent executing: {action}")

            if action == "search":
                result = await self._search_knowledge_base(
                    query=query,
                    course_id=course_id,
                    top_k=task.get("top_k", 5)
                )
            elif action == "explain":
                result = await self._explain_concept(
                    concept=query,
                    depth=task.get("depth", "intermediate"),
                    course_id=course_id
                )
            elif action == "related":
                result = await self._get_related_concepts(
                    concept=query,
                    course_id=course_id
                )
            else:
                # 默认执行搜索
                result = await self._search_knowledge_base(
                    query=query,
                    course_id=course_id,
                    top_k=5
                )

            return AgentResponse(
                success=True,
                data=result,
                execution_time_ms=(time.time() - start_time) * 1000,
                trace_id=trace_id
            )

        except Exception as e:
            logger.error(f"[{trace_id}] KnowledgeAgent error: {e}")
            return AgentResponse(
                success=False,
                error=str(e),
                execution_time_ms=(time.time() - start_time) * 1000,
                trace_id=trace_id
            )

    async def _search_knowledge_base(
        self,
        query: str,
        course_id: Optional[int] = None,
        top_k: int = 5
    ) -> Dict[str, Any]:
        """搜索知识库"""
        from services.enhanced_rag_service import get_enhanced_rag_service

        rag_service = get_enhanced_rag_service(self.db)
        result = await rag_service.query(
            question=query,
            course_id=course_id,
            use_rerank=True,
            top_k=top_k
        )

        return {
            "answer": result.answer,
            "citations": [
                {
                    "doc_id": c.doc_id,
                    "source": c.source,
                    "page": c.page,
                    "snippet": c.snippet,
                    "score": c.score
                }
                for c in result.citations
            ],
            "trace": result.trace
        }

    async def _explain_concept(
        self,
        concept: str,
        depth: str = "intermediate",
        course_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """深度解释概念"""
        from services.ai_service import AIService

        # 先检索相关知识
        search_result = await self._search_knowledge_base(
            query=f"什么是{concept}？{concept}的定义和原理",
            course_id=course_id,
            top_k=3
        )

        # 构建上下文
        context_text = "\n\n".join([
            f"[来源: {c['source']}]\n{c['snippet']}"
            for c in search_result.get("citations", [])[:3]
        ])

        # 根据深度调整提示词
        depth_prompts = {
            "basic": "请用简单易懂的语言解释，适合初学者理解",
            "intermediate": "请提供中等深度的解释，包含核心原理和常见应用",
            "advanced": "请提供深入的技术解释，包含底层原理、数学公式（如适用）和高级应用"
        }

        depth_instruction = depth_prompts.get(depth, depth_prompts["intermediate"])

        prompt = f"""请详细解释概念：{concept}

{depth_instruction}

参考资料：
{context_text}

请按以下结构输出：
1. 定义：简洁准确的定义
2. 核心原理：关键原理和机制
3. 示例：具体的例子帮助理解
4. 关联概念：与之相关的其他概念
5. 常见误区：学习者容易犯的错误"""

        ai_service = AIService()
        explanation, _ = ai_service.chat(prompt)

        return {
            "concept": concept,
            "depth": depth,
            "explanation": explanation,
            "citations": search_result.get("citations", [])
        }

    async def _get_related_concepts(
        self,
        concept: str,
        course_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """获取相关概念"""
        from models import ConceptNode, ConceptEdge
        from sqlalchemy import or_

        # 尝试从概念图谱中获取
        related = []

        # 查找概念节点
        node = self.db.query(ConceptNode).filter(
            ConceptNode.name.ilike(f"%{concept}%")
        )
        if course_id:
            node = node.filter(ConceptNode.course_id == course_id)
        node = node.first()

        if node:
            # 查找相关边
            edges = self.db.query(ConceptEdge).filter(
                or_(
                    ConceptEdge.source_id == node.id,
                    ConceptEdge.target_id == node.id
                )
            ).all()

            # 获取相关节点
            related_ids = set()
            for edge in edges:
                if edge.source_id != node.id:
                    related_ids.add(edge.source_id)
                if edge.target_id != node.id:
                    related_ids.add(edge.target_id)

            if related_ids:
                related_nodes = self.db.query(ConceptNode).filter(
                    ConceptNode.id.in_(related_ids)
                ).all()
                related = [
                    {"name": n.name, "importance": n.importance}
                    for n in related_nodes
                ]

        # 如果图谱中没有，使用LLM生成
        if not related:
            from services.ai_service import AIService
            ai_service = AIService()

            prompt = f"""请列出与"{concept}"相关的5-8个概念，按相关性排序。

只输出概念名称，每行一个，不要编号或其他说明。"""

            response, _ = ai_service.chat(prompt)
            concepts = [c.strip() for c in response.strip().split("\n") if c.strip()]
            related = [{"name": c, "importance": 1.0 - i * 0.1} for i, c in enumerate(concepts[:8])]

        return {
            "concept": concept,
            "related_concepts": related
        }


def get_knowledge_agent(db: Session) -> KnowledgeAgent:
    """获取知识检索Agent实例"""
    return KnowledgeAgent(db)
