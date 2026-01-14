"""
Discover Service
资料发现服务：智能推荐相关学习资料
"""
import uuid
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session

from models import DocumentChunk
from services.enhanced_rag_service import EnhancedRAGService, Citation
from services.ai_service import AIService


class DiscoverService:
    """资料发现服务"""

    def __init__(self, db: Session):
        self.db = db
        self.ai_service = AIService()
        self.rag_service = EnhancedRAGService(db, self.ai_service)

    def discover_sources(
        self,
        query: str,
        course_id: Optional[int] = None,
        chapter_id: Optional[int] = None,
        top_k: int = 8
    ) -> Tuple[List[Dict[str, Any]], List[str], List[str], str]:
        """
        发现推荐资料

        Args:
            query: 查询文本
            course_id: 课程ID（可选）
            chapter_id: 章节ID（可选）
            top_k: 返回数量

        Returns:
            (recommended_sources, related_concepts, next_actions, trace_id)
        """
        trace_id = str(uuid.uuid4())

        # Step 1: 使用RAG检索相关资料
        citations = self.rag_service.retrieve(
            query=query,
            course_id=course_id,
            chapter_id=chapter_id,
            top_k=top_k
        )

        # Step 2: 如果没有结果，使用数据库兜底
        if not citations:
            citations = self._fallback_retrieve(query, course_id, chapter_id, top_k)

        # Step 3: 转换为推荐格式（带推荐理由）
        recommended_sources = self._build_recommendations(citations, query)

        # Step 4: 提取相关概念
        related_concepts = self._extract_related_concepts(citations, query)

        # Step 5: 生成下一步行动建议
        next_actions = self._generate_next_actions(query, citations)

        return recommended_sources, related_concepts, next_actions, trace_id

    def _fallback_retrieve(
        self,
        query: str,
        course_id: Optional[int],
        chapter_id: Optional[int],
        top_k: int
    ) -> List[Citation]:
        """数据库兜底检索"""
        chunks_query = self.db.query(DocumentChunk)

        if course_id:
            chunks_query = chunks_query.filter(DocumentChunk.course_id == course_id)
        if chapter_id:
            chunks_query = chunks_query.filter(DocumentChunk.chapter_id == chapter_id)

        chunks = chunks_query.limit(top_k).all()

        citations = []
        for chunk in chunks:
            citations.append(Citation(
                doc_id=chunk.doc_id,
                source=chunk.source_name,
                page=chunk.page_start,
                chunk_id=chunk.chunk_id,
                snippet=chunk.content[:300],
                score=0.5,
                section_title=chunk.section_title
            ))

        return citations

    def _build_recommendations(
        self,
        citations: List[Citation],
        query: str
    ) -> List[Dict[str, Any]]:
        """构建推荐列表（带推荐理由）"""
        recommendations = []

        for idx, citation in enumerate(citations):
            # 生成推荐理由（规则式）
            reason = self._generate_reason(citation, query, idx)

            recommendation = {
                "doc_id": citation.doc_id,
                "source": citation.source,
                "page": citation.page,
                "chunk_id": citation.chunk_id,
                "snippet": citation.snippet,
                "score": citation.score,
                "section_title": citation.section_title,
                "reason": reason,
                "rank": idx + 1
            }

            recommendations.append(recommendation)

        return recommendations

    def _generate_reason(
        self,
        citation: Citation,
        query: str,
        rank: int
    ) -> str:
        """
        生成推荐理由（规则式）

        规则优先级：
        1. 关键词匹配
        2. 相似度得分
        3. 排名兜底
        """
        query_lower = query.lower()
        snippet_lower = citation.snippet.lower()

        # 规则1：检查关键词匹配
        keywords = self._extract_keywords(query_lower)
        matched_keywords = [kw for kw in keywords if kw in snippet_lower]

        if matched_keywords and len(matched_keywords) >= 2:
            return f"包含关键概念：{', '.join(matched_keywords[:3])}"

        # 规则2：基于相似度得分
        if citation.score >= 0.8:
            return "高度相关的权威资料"
        elif citation.score >= 0.6:
            return "相关度较高的参考资料"

        # 规则3：基于排名
        if rank == 0:
            return "最相关的推荐资料"
        elif rank < 3:
            return "推荐阅读的相关内容"
        else:
            return "可能有帮助的补充资料"

    def _extract_keywords(self, text: str) -> List[str]:
        """提取关键词（简单分词）"""
        # 简单的关键词提取：去除常见停用词
        stopwords = {
            "的", "是", "在", "了", "和", "与", "或", "等", "及", "以",
            "为", "有", "这", "那", "个", "中", "对", "从", "到", "用",
            "what", "is", "the", "a", "an", "and", "or", "of", "to", "in"
        }

        # 分词（简单按空格和标点分割）
        import re
        words = re.findall(r'\w+', text.lower())

        # 过滤停用词和短词
        keywords = [w for w in words if w not in stopwords and len(w) > 1]

        return keywords[:10]  # 返回前10个关键词

    def _extract_related_concepts(
        self,
        citations: List[Citation],
        query: str
    ) -> List[str]:
        """提取相关概念"""
        concepts = set()

        # 从查询中提取概念
        query_keywords = self._extract_keywords(query)
        concepts.update(query_keywords[:5])

        # 从引用的section_title中提取概念
        for citation in citations[:5]:  # 只看前5个
            if citation.section_title:
                title_keywords = self._extract_keywords(citation.section_title)
                concepts.update(title_keywords[:3])

        # 限制数量并排序
        concepts_list = sorted(list(concepts))[:8]

        return concepts_list

    def _generate_next_actions(
        self,
        query: str,
        citations: List[Citation]
    ) -> List[str]:
        """生成下一步行动建议"""
        actions = []

        # 规则1：如果有高质量资料，建议深入阅读
        high_quality = [c for c in citations if c.score >= 0.7]
        if high_quality:
            actions.append(f"深入阅读《{high_quality[0].source}》相关章节")

        # 规则2：建议练习
        if any(kw in query.lower() for kw in ["如何", "怎么", "实现", "使用"]):
            actions.append("尝试动手实践相关示例代码")

        # 规则3：建议扩展学习
        if len(citations) >= 3:
            actions.append("对比不同资料中的观点和方法")

        # 规则4：建议提问
        actions.append("在AI对话中提出具体问题以深入理解")

        # 规则5：建议总结
        if len(citations) >= 5:
            actions.append("整理学习笔记，总结核心要点")

        return actions[:5]  # 最多返回5条建议
