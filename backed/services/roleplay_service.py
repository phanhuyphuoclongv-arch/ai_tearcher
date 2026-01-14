"""
Roleplay Learning Service
角色扮演学习服务：教师追问模式 + 答辩模拟模式
"""
import json
import uuid
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session

from models import RoleplaySession, RoleplayTurn, DocumentChunk
from services.ai_service import AIService, normalize_llm_output
from services.enhanced_rag_service import EnhancedRAGService, Citation


class RoleplayService:
    """角色扮演学习服务"""

    def __init__(self, db: Session):
        self.db = db
        self.ai_service = AIService()
        self.rag_service = EnhancedRAGService(db, self.ai_service)

    def start_session(
        self,
        user_id: int,
        mode: str,
        topic: str,
        course_id: Optional[int] = None,
        chapter_id: Optional[int] = None,
        max_rounds: int = 4
    ) -> Tuple[RoleplaySession, str, List[Citation], str]:
        """
        开始角色扮演会话

        Args:
            user_id: 用户ID
            mode: 模式 (teacher_followup 或 defense)
            topic: 主题/话题
            course_id: 课程ID
            chapter_id: 章节ID
            max_rounds: 最大轮次

        Returns:
            (RoleplaySession, assistant_message, citations, trace_id)
        """
        trace_id = str(uuid.uuid4())
        session_id = str(uuid.uuid4())

        # Step 1: 创建会话记录
        session = RoleplaySession(
            session_id=session_id,
            user_id=user_id,
            mode=mode,
            topic=topic,
            course_id=course_id,
            chapter_id=chapter_id,
            state_json={},
            round_index=0,
            max_rounds=max_rounds,
            is_done=0
        )

        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)

        # Step 2: RAG检索相关知识
        citations = self.rag_service.retrieve(
            query=topic,
            course_id=course_id,
            chapter_id=chapter_id,
            top_k=5
        )

        # Step 3: 紧急兜底 - 如果没有引用，从数据库获取
        if not citations:
            citations = self._emergency_fallback_citations(topic, course_id, chapter_id)

        # Step 4: 生成首轮AI消息
        if mode == "teacher_followup":
            assistant_message = self._generate_teacher_opening(topic, citations)
        else:  # defense
            assistant_message = self._generate_defense_opening(topic, citations)

        # Step 5: 保存首轮对话
        turn = RoleplayTurn(
            session_id=session_id,
            role="assistant",
            content=assistant_message,
            citations_json=self._citations_to_json(citations),
            trace_id=trace_id
        )

        self.db.add(turn)
        self.db.commit()

        return session, assistant_message, citations, trace_id

    def process_turn(
        self,
        session_id: str,
        user_message: str
    ) -> Tuple[str, List[Citation], Optional[Dict[str, Any]], str, bool]:
        """
        处理对话轮次

        Args:
            session_id: 会话ID
            user_message: 用户消息

        Returns:
            (assistant_message, citations, rubric, trace_id, is_done)
        """
        trace_id = str(uuid.uuid4())

        # Step 1: 获取会话
        session = self.db.query(RoleplaySession).filter(
            RoleplaySession.session_id == session_id
        ).first()

        if not session:
            raise ValueError(f"Session not found: {session_id}")

        if session.is_done:
            raise ValueError(f"Session already ended: {session_id}")

        # Step 2: 保存用户消息
        user_turn = RoleplayTurn(
            session_id=session_id,
            role="user",
            content=user_message,
            trace_id=trace_id
        )
        self.db.add(user_turn)

        # Step 3: 更新轮次
        session.round_index += 1
        is_done = session.round_index >= session.max_rounds

        # Step 4: RAG检索相关知识
        citations = self.rag_service.retrieve(
            query=user_message,
            course_id=session.course_id,
            chapter_id=session.chapter_id,
            top_k=5
        )

        # Step 5: 紧急兜底
        if not citations:
            citations = self._emergency_fallback_citations(
                user_message, session.course_id, session.chapter_id
            )

        # Step 6: 获取历史对话
        history = self._get_session_history(session_id)

        # Step 7: 生成AI回复
        rubric = None
        if session.mode == "teacher_followup":
            assistant_message = self._generate_teacher_followup(
                session.topic, user_message, history, citations, is_done
            )
        else:  # defense
            assistant_message, rubric = self._generate_defense_response(
                session.topic, user_message, history, citations, is_done
            )

        # Step 8: 保存AI回复
        assistant_turn = RoleplayTurn(
            session_id=session_id,
            role="assistant",
            content=assistant_message,
            citations_json=self._citations_to_json(citations),
            rubric_json=rubric,
            trace_id=trace_id
        )
        self.db.add(assistant_turn)

        # Step 9: 更新会话状态
        if is_done:
            session.is_done = 1

        self.db.commit()

        return assistant_message, citations, rubric, trace_id, is_done

    def end_session(
        self,
        session_id: str
    ) -> Tuple[str, Optional[Dict[str, Any]]]:
        """
        结束角色扮演会话

        Args:
            session_id: 会话ID

        Returns:
            (summary, final_rubric)
        """
        # Step 1: 获取会话
        session = self.db.query(RoleplaySession).filter(
            RoleplaySession.session_id == session_id
        ).first()

        if not session:
            raise ValueError(f"Session not found: {session_id}")

        # Step 2: 获取历史对话
        history = self._get_session_history(session_id)

        # Step 3: 生成总结
        if session.mode == "teacher_followup":
            summary = self._generate_teacher_summary(session.topic, history)
            final_rubric = None
        else:  # defense
            summary, final_rubric = self._generate_defense_summary(session.topic, history)

        # Step 4: 标记会话结束
        session.is_done = 1
        self.db.commit()

        return summary, final_rubric

    # ==================== 私有辅助方法 ====================

    def _get_session_history(self, session_id: str) -> List[Dict[str, str]]:
        """获取会话历史"""
        turns = self.db.query(RoleplayTurn).filter(
            RoleplayTurn.session_id == session_id
        ).order_by(RoleplayTurn.create_time).all()

        history = []
        for turn in turns:
            history.append({
                "role": turn.role,
                "content": turn.content
            })

        return history

    def _emergency_fallback_citations(
        self,
        query: str,
        course_id: Optional[int],
        chapter_id: Optional[int]
    ) -> List[Citation]:
        """紧急兜底：从数据库获取引用"""
        chunks_query = self.db.query(DocumentChunk)

        if course_id:
            chunks_query = chunks_query.filter(DocumentChunk.course_id == course_id)
        if chapter_id:
            chunks_query = chunks_query.filter(DocumentChunk.chapter_id == chapter_id)

        chunks = chunks_query.limit(3).all()

        citations = []
        for chunk in chunks:
            citations.append(Citation(
                doc_id=chunk.doc_id,
                source=chunk.source_name,
                page=chunk.page_start,
                chunk_id=chunk.chunk_id,
                snippet=chunk.content[:200],
                score=0.5,
                section_title=chunk.section_title
            ))

        return citations

    def _citations_to_json(self, citations: List[Citation]) -> List[Dict[str, Any]]:
        """将引用列表转换为JSON"""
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

    # ==================== LLM生成方法 ====================

    def _generate_teacher_opening(self, topic: str, citations: List[Citation]) -> str:
        """生成教师追问模式的开场白"""
        evidence = "\n".join([f"- {c.snippet[:100]}... (来源: {c.source})" for c in citations[:3]])

        prompt = f"""你是一位经验丰富的教师，正在与学生进行苏格拉底式对话。学生想讨论的主题是：{topic}

参考资料：
{evidence}

请以教师的身份，用友好但具有启发性的方式开始对话。你的目标是：
1. 欢迎学生并确认主题
2. 提出一个开放性的问题，引导学生思考
3. 不要直接给出答案，而是引导学生自己探索

请用中文回复，语气亲切但专业。"""

        response = self.ai_service.chat(prompt)
        return normalize_llm_output(response)

    def _generate_defense_opening(self, topic: str, citations: List[Citation]) -> str:
        """生成答辩模式的开场白"""
        evidence = "\n".join([f"- {c.snippet[:100]}... (来源: {c.source})" for c in citations[:3]])

        prompt = f"""你是一位答辩委员会成员，正在对学生的研究课题进行答辩。课题是：{topic}

参考资料：
{evidence}

请以答辩委员的身份，用专业但不失礼貌的方式开始答辩。你的目标是：
1. 欢迎学生并确认答辩主题
2. 说明答辩流程（共4轮问答）
3. 提出第一个问题，考察学生对课题的理解

请用中文回复，语气专业严谨。"""

        response = self.ai_service.chat(prompt)
        return normalize_llm_output(response)

    def _generate_teacher_followup(
        self,
        topic: str,
        user_message: str,
        history: List[Dict[str, str]],
        citations: List[Citation],
        is_last_round: bool
    ) -> str:
        """生成教师追问模式的后续回复"""
        evidence = "\n".join([f"- {c.snippet[:100]}... (来源: {c.source})" for c in citations[:3]])

        history_text = "\n".join([f"{h['role']}: {h['content']}" for h in history[-4:]])

        if is_last_round:
            prompt = f"""你是一位经验丰富的教师，正在与学生进行苏格拉底式对话。主题是：{topic}

对话历史：
{history_text}

学生最新回答：
{user_message}

参考资料：
{evidence}

这是最后一轮对话。请：
1. 对学生的回答给予肯定和建设性反馈
2. 总结学生在这次对话中的收获
3. 鼓励学生继续深入学习

请用中文回复，语气温暖鼓励。"""
        else:
            prompt = f"""你是一位经验丰富的教师，正在与学生进行苏格拉底式对话。主题是：{topic}

对话历史：
{history_text}

学生最新回答：
{user_message}

参考资料：
{evidence}

请：
1. 对学生的回答给予反馈（肯定正确的部分，指出需要改进的地方）
2. 提出一个更深入的追问，引导学生进一步思考
3. 不要直接给出答案，而是通过问题引导

请用中文回复，语气亲切但具有启发性。"""

        response = self.ai_service.chat(prompt)
        return normalize_llm_output(response)

    def _generate_defense_response(
        self,
        topic: str,
        user_message: str,
        history: List[Dict[str, str]],
        citations: List[Citation],
        is_last_round: bool
    ) -> Tuple[str, Dict[str, Any]]:
        """生成答辩模式的回复和评分"""
        evidence = "\n".join([f"- {c.snippet[:100]}... (来源: {c.source})" for c in citations[:3]])

        history_text = "\n".join([f"{h['role']}: {h['content']}" for h in history[-4:]])

        if is_last_round:
            prompt = f"""你是一位答辩委员会成员，正在对学生的研究课题进行答辩。课题是：{topic}

对话历史：
{history_text}

学生最新回答：
{user_message}

参考资料：
{evidence}

这是最后一轮答辩。请：
1. 对学生的回答进行评价
2. 总结学生在整个答辩中的表现
3. 给出最终建议

同时，请对学生的回答进行评分（0-5分）：
- 逻辑性 (logic): 论证是否清晰连贯
- 证据支持 (evidence): 是否有充分的证据支持观点
- 技术深度 (tech_depth): 技术理解的深度
- 表达清晰度 (clarity): 表达是否清晰易懂

请用以下JSON格式回复（必须是有效的JSON）：
{{
  "message": "你的评价和总结",
  "rubric": {{
    "logic": 4,
    "evidence": 3,
    "tech_depth": 4,
    "clarity": 5,
    "total": 16,
    "feedback": "详细的评分反馈"
  }}
}}"""
        else:
            prompt = f"""你是一位答辩委员会成员，正在对学生的研究课题进行答辩。课题是：{topic}

对话历史：
{history_text}

学生最新回答：
{user_message}

参考资料：
{evidence}

请：
1. 对学生的回答进行评价
2. 提出下一个问题，考察不同的方面

同时，请对学生的回答进行评分（0-5分）：
- 逻辑性 (logic): 论证是否清晰连贯
- 证据支持 (evidence): 是否有充分的证据支持观点
- 技术深度 (tech_depth): 技术理解的深度
- 表达清晰度 (clarity): 表达是否清晰易懂

请用以下JSON格式回复（必须是有效的JSON）：
{{
  "message": "你的评价和下一个问题",
  "rubric": {{
    "logic": 4,
    "evidence": 3,
    "tech_depth": 4,
    "clarity": 5,
    "total": 16,
    "feedback": "详细的评分反馈"
  }}
}}"""

        response = self.ai_service.chat(prompt)
        response_str = normalize_llm_output(response)

        # 解析JSON响应
        try:
            response_json = json.loads(response_str)
            message = response_json.get("message", response_str)
            rubric = response_json.get("rubric", {
                "logic": 3,
                "evidence": 3,
                "tech_depth": 3,
                "clarity": 3,
                "total": 12,
                "feedback": "评分解析失败，使用默认评分"
            })
        except json.JSONDecodeError:
            # 如果解析失败，使用默认值
            message = response_str
            rubric = {
                "logic": 3,
                "evidence": 3,
                "tech_depth": 3,
                "clarity": 3,
                "total": 12,
                "feedback": "评分解析失败，使用默认评分"
            }

        return message, rubric

    def _generate_teacher_summary(self, topic: str, history: List[Dict[str, str]]) -> str:
        """生成教师追问模式的总结"""
        history_text = "\n".join([f"{h['role']}: {h['content']}" for h in history])

        prompt = f"""你是一位经验丰富的教师，刚刚与学生完成了一次苏格拉底式对话。主题是：{topic}

完整对话历史：
{history_text}

请生成一份总结，包括：
1. 学生在对话中展现的理解程度
2. 学生的进步和亮点
3. 需要继续加强的方面
4. 学习建议

请用中文回复，语气温暖鼓励。"""

        response = self.ai_service.chat(prompt)
        return normalize_llm_output(response)

    def _generate_defense_summary(
        self,
        topic: str,
        history: List[Dict[str, str]]
    ) -> Tuple[str, Dict[str, Any]]:
        """生成答辩模式的总结和最终评分"""
        history_text = "\n".join([f"{h['role']}: {h['content']}" for h in history])

        prompt = f"""你是一位答辩委员会成员，刚刚完成了对学生研究课题的答辩。课题是：{topic}

完整答辩历史：
{history_text}

请生成一份答辩总结，并给出最终评分。

总结应包括：
1. 学生对课题的整体理解
2. 答辩中的优秀表现
3. 存在的不足
4. 最终建议

最终评分（0-5分）：
- 逻辑性 (logic)
- 证据支持 (evidence)
- 技术深度 (tech_depth)
- 表达清晰度 (clarity)

请用以下JSON格式回复（必须是有效的JSON）：
{{
  "summary": "你的总结",
  "final_rubric": {{
    "logic": 4,
    "evidence": 3,
    "tech_depth": 4,
    "clarity": 5,
    "total": 16,
    "feedback": "最终评价"
  }}
}}"""

        response = self.ai_service.chat(prompt)
        response_str = normalize_llm_output(response)

        # 解析JSON响应
        try:
            response_json = json.loads(response_str)
            summary = response_json.get("summary", response_str)
            final_rubric = response_json.get("final_rubric", {
                "logic": 3,
                "evidence": 3,
                "tech_depth": 3,
                "clarity": 3,
                "total": 12,
                "feedback": "评分解析失败，使用默认评分"
            })
        except json.JSONDecodeError:
            # 如果解析失败，使用默认值
            summary = response_str
            final_rubric = {
                "logic": 3,
                "evidence": 3,
                "tech_depth": 3,
                "clarity": 3,
                "total": 12,
                "feedback": "评分解析失败，使用默认评分"
            }

        return summary, final_rubric
