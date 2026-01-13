"""
Blog Generation Service
博客生成服务：从聊天历史和答题记录生成学习笔记和错题复习博客
"""
import json
import uuid
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session

from models import BlogPost, BlogRevision, ChatHistory, QuizAttempt, DocumentChunk
from services.ai_service import AIService, normalize_llm_output
from services.enhanced_rag_service import EnhancedRAGService, Citation


class BlogGenerationService:
    """博客生成服务"""

    def __init__(self, db: Session):
        self.db = db
        self.ai_service = AIService()
        self.rag_service = EnhancedRAGService(db, self.ai_service)

    def generate_from_chat(
        self,
        user_id: int,
        conversation_id: str,
        blog_type: str = "study_notes",
        length: str = "medium",
        style: str = "formal",
        language: str = "zh"
    ) -> Tuple[BlogPost, List[Citation]]:
        """
        从聊天历史生成学习笔记博客

        Args:
            user_id: 用户ID
            conversation_id: 对话会话ID
            blog_type: 博客类型 (study_notes)
            length: 长度 (short/medium/long)
            style: 风格 (formal/casual)
            language: 语言 (zh/en)

        Returns:
            (BlogPost, List[Citation]): 生成的博客和引用列表
        """
        trace_id = str(uuid.uuid4())

        # Step 1: 读取对话消息
        # 先尝试用conversation_id查询
        messages = self.db.query(ChatHistory).filter(
            ChatHistory.conversation_id == conversation_id,
            ChatHistory.user_id == user_id
        ).order_by(ChatHistory.create_time).all()

        # 如果没找到，尝试用session_id查询（兼容旧数据）
        if not messages:
            messages = self.db.query(ChatHistory).filter(
                ChatHistory.session_id == conversation_id,
                ChatHistory.user_id == user_id
            ).order_by(ChatHistory.create_time).all()

        if not messages:
            raise ValueError(f"No messages found for conversation_id: {conversation_id}")

        # Step 2: 生成博客大纲
        outline = self._generate_outline(messages, length, style, language)

        # Step 3: 为每个章节检索证据并生成内容
        sections = []
        all_citations = []

        for section_title in outline:
            section_content, section_citations = self._generate_section(
                section_title, messages, style, language
            )
            sections.append({
                "title": section_title,
                "content": section_content
            })
            all_citations.extend(section_citations)

        # Step 4: 紧急兜底 - 如果没有引用，从数据库获取
        if not all_citations:
            all_citations = self._emergency_fallback_citations(messages)

        # Step 5: 合并为完整Markdown
        title = self._generate_title(messages, language)
        content_md = self._merge_to_markdown(title, sections, all_citations)

        # Step 6: 自检引用完整性
        content_md = self._self_check_citations(content_md, all_citations)

        # Step 7: 保存到数据库
        blog_post = BlogPost(
            user_id=user_id,
            conversation_id=conversation_id,
            source_type="chat",
            blog_type=blog_type,
            title=title,
            status="draft",
            content_md=content_md,
            citations_json=self._citations_to_json(all_citations),
            trace_id=trace_id,
            generation_params={
                "length": length,
                "style": style,
                "language": language
            }
        )

        self.db.add(blog_post)
        self.db.commit()
        self.db.refresh(blog_post)

        return blog_post, all_citations

    def generate_from_attempt(
        self,
        user_id: int,
        attempt_ids: List[int],
        blog_type: str = "wrong_answer_review",
        length: str = "medium",
        style: str = "formal",
        language: str = "zh"
    ) -> Tuple[BlogPost, List[Citation]]:
        """
        从答题记录生成错题复习博客

        Args:
            user_id: 用户ID
            attempt_ids: 答题记录ID列表
            blog_type: 博客类型 (wrong_answer_review)
            length: 长度
            style: 风格
            language: 语言

        Returns:
            (BlogPost, List[Citation]): 生成的博客和引用列表
        """
        trace_id = str(uuid.uuid4())

        # Step 1: 读取答题记录
        attempts = self.db.query(QuizAttempt).filter(
            QuizAttempt.id.in_(attempt_ids),
            QuizAttempt.user_id == user_id
        ).all()

        if not attempts:
            raise ValueError(f"No quiz attempts found for ids: {attempt_ids}")

        # Step 2: 提取错题和薄弱知识点
        wrong_attempts = [a for a in attempts if a.is_correct == 0]
        weak_concepts = self._extract_weak_concepts(wrong_attempts)

        # Step 3: RAG检索相关知识点
        all_citations = []
        concept_explanations = []

        for concept in weak_concepts:
            explanation, citations = self._retrieve_and_explain_concept(
                concept, style, language
            )
            concept_explanations.append({
                "concept": concept,
                "explanation": explanation
            })
            all_citations.extend(citations)

        # Step 4: 紧急兜底
        if not all_citations:
            all_citations = self._emergency_fallback_citations_for_attempts(attempts)

        # Step 5: 生成复习文章 + 练习题
        title = f"错题复习：{', '.join(weak_concepts[:3])}" if language == "zh" else f"Wrong Answer Review: {', '.join(weak_concepts[:3])}"
        content_md = self._generate_review_article(
            wrong_attempts, concept_explanations, all_citations, style, language
        )

        # Step 6: 保存到数据库
        blog_post = BlogPost(
            user_id=user_id,
            source_type="quiz_attempt",
            source_ref_id=attempt_ids[0] if attempt_ids else None,
            blog_type=blog_type,
            title=title,
            status="draft",
            content_md=content_md,
            citations_json=self._citations_to_json(all_citations),
            trace_id=trace_id,
            generation_params={
                "length": length,
                "style": style,
                "language": language,
                "attempt_count": len(attempts)
            }
        )

        self.db.add(blog_post)
        self.db.commit()
        self.db.refresh(blog_post)

        return blog_post, all_citations

    def _generate_outline(
        self, messages: List[ChatHistory], length: str, style: str, language: str
    ) -> List[str]:
        """生成博客大纲"""
        # 提取对话主题
        conversation_text = "\n".join([
            f"Q: {msg.question}\nA: {msg.answer}" for msg in messages[:5]
        ])

        prompt = f"""基于以下对话内容，生成一个学习笔记的大纲（章节标题列表）。

对话内容：
{conversation_text}

要求：
- 长度：{length} (short=3章节, medium=5章节, long=7章节)
- 风格：{style}
- 语言：{language}

请只返回章节标题列表，每行一个标题，不要编号。"""

        response, _ = self.ai_service.chat(prompt)
        response = normalize_llm_output(response)

        # 解析章节标题
        sections = [line.strip() for line in response.split('\n') if line.strip()]

        # 根据长度限制
        max_sections = {"short": 3, "medium": 5, "long": 7}.get(length, 5)
        return sections[:max_sections]

    def _generate_section(
        self, section_title: str, messages: List[ChatHistory], style: str, language: str
    ) -> Tuple[str, List[Citation]]:
        """生成单个章节内容并检索引用"""
        # 提取相关对话
        conversation_text = "\n".join([
            f"Q: {msg.question}\nA: {msg.answer}" for msg in messages
        ])

        # RAG检索相关证据
        rag_result = self.rag_service.retrieve_and_generate(
            query=section_title,
            context=conversation_text[:1000],
            course_id=messages[0].course_id if messages else None
        )

        # 生成章节内容
        prompt = f"""基于以下信息，撰写章节"{section_title}"的内容。

对话内容：
{conversation_text[:800]}

参考资料：
{rag_result.answer if rag_result.rag_used else "无"}

要求：
- 风格：{style}
- 语言：{language}
- 包含具体例子和解释
- 200-400字

请直接输出章节内容，不要包含标题。"""

        section_content, _ = self.ai_service.chat(prompt)
        section_content = normalize_llm_output(section_content)

        return section_content, rag_result.citations if rag_result.rag_used else []

    def _emergency_fallback_citations(self, messages: List[ChatHistory]) -> List[Citation]:
        """紧急兜底：从数据库获取前2个chunks作为引用"""
        course_id = messages[0].course_id if messages else None

        query = self.db.query(DocumentChunk)
        if course_id:
            query = query.filter(DocumentChunk.course_id == course_id)

        chunks = query.limit(2).all()

        citations = []
        for chunk in chunks:
            citations.append(Citation(
                doc_id=chunk.doc_id,
                source=chunk.source_name + " [证据不足-兜底]",
                page=chunk.page_start,
                chunk_id=chunk.id,
                snippet=chunk.content[:150] + "...",
                score=0.1,  # 低分标记为兜底
                section_title=chunk.section_title
            ))

        return citations

    def _emergency_fallback_citations_for_attempts(
        self, attempts: List[QuizAttempt]
    ) -> List[Citation]:
        """答题记录的紧急兜底引用"""
        course_id = attempts[0].course_id if attempts else None

        query = self.db.query(DocumentChunk)
        if course_id:
            query = query.filter(DocumentChunk.course_id == course_id)

        chunks = query.limit(2).all()

        citations = []
        for chunk in chunks:
            citations.append(Citation(
                doc_id=chunk.doc_id,
                source=chunk.source_name + " [证据不足-兜底]",
                page=chunk.page_start,
                chunk_id=chunk.id,
                snippet=chunk.content[:150] + "...",
                score=0.1,
                section_title=chunk.section_title
            ))

        return citations

    def _generate_title(self, messages: List[ChatHistory], language: str) -> str:
        """生成博客标题"""
        first_question = messages[0].question if messages else "学习笔记"

        prompt = f"""基于以下问题，生成一个简洁的学习笔记标题（10字以内）。

问题：{first_question}

语言：{language}

只返回标题，不要其他内容。"""

        title, _ = self.ai_service.chat(prompt)
        title = normalize_llm_output(title).strip()

        return title[:100]  # 限制长度

    def _merge_to_markdown(
        self, title: str, sections: List[Dict], citations: List[Citation]
    ) -> str:
        """合并为完整Markdown"""
        md_parts = [f"# {title}\n"]

        # 添加章节
        for section in sections:
            md_parts.append(f"\n## {section['title']}\n")
            md_parts.append(section['content'] + "\n")

        # 添加引用部分
        if citations:
            md_parts.append("\n## 参考资料\n")
            for i, citation in enumerate(citations, 1):
                page_info = f"第{citation.page}页" if citation.page else ""
                md_parts.append(
                    f"{i}. **{citation.source}** {page_info} (相关度: {citation.score:.2f})\n"
                    f"   > {citation.snippet}\n"
                )

        return "".join(md_parts)

    def _self_check_citations(self, content_md: str, citations: List[Citation]) -> str:
        """自检引用完整性"""
        if not citations:
            # 添加警告标记
            warning = "\n\n> ⚠️ **注意**: 本文档暂无引用来源，内容仅供参考。\n"
            return content_md + warning

        return content_md

    def _citations_to_json(self, citations: List[Citation]) -> List[Dict]:
        """将Citation对象转换为JSON"""
        return [
            {
                "doc_id": c.doc_id,
                "source": c.source,
                "page": c.page,
                "chunk_id": c.chunk_id,
                "snippet": c.snippet,
                "score": c.score,
                "section_title": c.section_title
            }
            for c in citations
        ]

    def _extract_weak_concepts(self, wrong_attempts: List[QuizAttempt]) -> List[str]:
        """从错题中提取薄弱知识点"""
        concepts = []
        for attempt in wrong_attempts:
            # 从题目和反馈中提取关键词
            question_text = attempt.generated_question or ""
            feedback_text = attempt.feedback or ""

            # 简单提取（实际可用NLP）
            text = question_text + " " + feedback_text
            # 这里简化处理，实际应该用更复杂的NLP
            concepts.append(question_text[:50])

        return list(set(concepts))[:5]  # 去重并限制数量

    def _retrieve_and_explain_concept(
        self, concept: str, style: str, language: str
    ) -> Tuple[str, List[Citation]]:
        """检索并解释知识点"""
        rag_result = self.rag_service.retrieve_and_generate(
            query=concept,
            context=f"请解释以下知识点：{concept}"
        )

        explanation = normalize_llm_output(rag_result.answer)
        return explanation, rag_result.citations if rag_result.rag_used else []

    def _generate_review_article(
        self,
        wrong_attempts: List[QuizAttempt],
        concept_explanations: List[Dict],
        citations: List[Citation],
        style: str,
        language: str
    ) -> str:
        """生成错题复习文章"""
        md_parts = []

        # 错题列表
        md_parts.append("## 错题回顾\n")
        for i, attempt in enumerate(wrong_attempts, 1):
            md_parts.append(f"\n### 错题 {i}\n")
            md_parts.append(f"**题目**: {attempt.generated_question or '无'}\n\n")
            md_parts.append(f"**你的答案**: {attempt.user_answer}\n\n")
            md_parts.append(f"**正确答案**: {attempt.correct_answer or '无'}\n\n")
            md_parts.append(f"**反馈**: {attempt.feedback or '无'}\n\n")

        # 知识点讲解
        md_parts.append("\n## 知识点讲解\n")
        for concept_exp in concept_explanations:
            md_parts.append(f"\n### {concept_exp['concept']}\n")
            md_parts.append(concept_exp['explanation'] + "\n")

        # 引用
        if citations:
            md_parts.append("\n## 参考资料\n")
            for i, citation in enumerate(citations, 1):
                page_info = f"第{citation.page}页" if citation.page else ""
                md_parts.append(
                    f"{i}. **{citation.source}** {page_info}\n"
                    f"   > {citation.snippet}\n"
                )

        return "".join(md_parts)

    def get_blog(self, blog_id: int, user_id: int) -> Optional[BlogPost]:
        """获取博客"""
        return self.db.query(BlogPost).filter(
            BlogPost.id == blog_id,
            BlogPost.user_id == user_id
        ).first()

    def update_blog(
        self, blog_id: int, user_id: int, title: str = None, content_md: str = None
    ) -> BlogPost:
        """更新博客"""
        blog = self.get_blog(blog_id, user_id)
        if not blog:
            raise ValueError(f"Blog not found: {blog_id}")

        # 保存修订历史
        revision = BlogRevision(
            blog_id=blog.id,
            version=self._get_next_version(blog_id),
            title=blog.title,
            content_md=blog.content_md,
            citations_json=blog.citations_json,
            revision_note="Auto-saved before update"
        )
        self.db.add(revision)

        # 更新博客
        if title:
            blog.title = title
        if content_md:
            blog.content_md = content_md

        self.db.commit()
        self.db.refresh(blog)

        return blog

    def publish_blog(self, blog_id: int, user_id: int) -> BlogPost:
        """发布博客"""
        blog = self.get_blog(blog_id, user_id)
        if not blog:
            raise ValueError(f"Blog not found: {blog_id}")

        blog.status = "published"
        blog.published_at = datetime.now()

        self.db.commit()
        self.db.refresh(blog)

        return blog

    def list_blogs(
        self, user_id: int, blog_type: str = None, status: str = None, limit: int = 20
    ) -> List[BlogPost]:
        """列出博客"""
        query = self.db.query(BlogPost).filter(BlogPost.user_id == user_id)

        if blog_type:
            query = query.filter(BlogPost.blog_type == blog_type)
        if status:
            query = query.filter(BlogPost.status == status)

        return query.order_by(BlogPost.create_time.desc()).limit(limit).all()

    def _get_next_version(self, blog_id: int) -> int:
        """获取下一个版本号"""
        max_version = self.db.query(BlogRevision.version).filter(
            BlogRevision.blog_id == blog_id
        ).order_by(BlogRevision.version.desc()).first()

        return (max_version[0] + 1) if max_version else 1
