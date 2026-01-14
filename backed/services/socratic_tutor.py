"""
Socratic Tutor - 苏格拉底式追问教学引擎
通过连续追问引导学生自己得出答案，而不是直接给答案
"""
import logging
import json
import uuid
from typing import Optional, List, Dict, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class UnderstandingLevel(str, Enum):
    """学生理解程度"""
    NONE = "none"           # 完全不理解
    PARTIAL = "partial"     # 部分理解
    MOSTLY = "mostly"       # 大部分理解
    COMPLETE = "complete"   # 完全理解


class SessionStatus(str, Enum):
    """会话状态"""
    ACTIVE = "active"
    COMPLETED = "completed"
    REVEALED = "revealed"   # 已揭示答案


@dataclass
class SocraticState:
    """苏格拉底对话状态"""
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    original_question: str = ""           # 原始问题
    target_concept: str = ""              # 目标概念
    correct_answer: str = ""              # 正确答案（内部使用）
    understanding_level: UnderstandingLevel = UnderstandingLevel.NONE

    # 对话追踪
    question_chain: List[str] = field(default_factory=list)   # 追问链
    student_responses: List[str] = field(default_factory=list) # 学生回答
    hints_given: List[str] = field(default_factory=list)      # 已给提示
    assessments: List[Dict] = field(default_factory=list)     # 评估记录

    # 控制参数
    max_questions: int = 5           # 最大追问次数
    current_step: int = 0
    should_reveal: bool = False      # 是否应该揭示答案
    status: SessionStatus = SessionStatus.ACTIVE

    # 上下文
    knowledge_context: str = ""      # RAG检索的知识上下文
    course_id: Optional[int] = None
    user_id: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "original_question": self.original_question,
            "target_concept": self.target_concept,
            "understanding_level": self.understanding_level.value,
            "current_step": self.current_step,
            "max_questions": self.max_questions,
            "should_reveal": self.should_reveal,
            "status": self.status.value,
            "question_count": len(self.question_chain),
            "hints_count": len(self.hints_given)
        }


@dataclass
class SocraticResponse:
    """苏格拉底回复"""
    response: str                    # 回复内容
    response_type: str               # question/hint/confirmation/reveal
    follow_up_question: Optional[str] = None  # 追问问题
    hint: Optional[str] = None       # 提示
    understanding_level: UnderstandingLevel = UnderstandingLevel.NONE
    should_continue: bool = True     # 是否继续对话
    session_state: Optional[Dict] = None


class SocraticTutor:
    """
    苏格拉底式教学引擎

    教学策略:
    1. 不直接给答案
    2. 通过追问引导思考
    3. 适时给出提示
    4. 判断何时揭示答案
    """

    def __init__(self, db: Session):
        """初始化苏格拉底教学引擎"""
        self.db = db
        from services.ai_service import AIService
        self.ai_service = AIService()
        self._sessions: Dict[str, SocraticState] = {}

    async def start_session(
        self,
        student_question: str,
        user_id: Optional[int] = None,
        course_id: Optional[int] = None,
        max_questions: int = 5
    ) -> Tuple[SocraticResponse, str]:
        """
        开始苏格拉底对话

        Args:
            student_question: 学生的问题
            user_id: 用户ID
            course_id: 课程ID
            max_questions: 最大追问次数

        Returns:
            (SocraticResponse, session_id)
        """
        session_id = str(uuid.uuid4())
        logger.info(f"[{session_id}] Starting Socratic session")

        # 获取知识上下文
        knowledge_context, target_concept, correct_answer = await self._prepare_context(
            student_question, course_id
        )

        # 创建会话状态
        state = SocraticState(
            session_id=session_id,
            original_question=student_question,
            target_concept=target_concept,
            correct_answer=correct_answer,
            knowledge_context=knowledge_context,
            max_questions=max_questions,
            course_id=course_id,
            user_id=user_id
        )

        # 生成开场引导问题
        opening = await self._generate_opening(state)

        state.question_chain.append(opening["guiding_question"])
        state.current_step = 1

        self._sessions[session_id] = state

        return SocraticResponse(
            response=opening["response"],
            response_type="question",
            follow_up_question=opening["guiding_question"],
            understanding_level=UnderstandingLevel.NONE,
            should_continue=True,
            session_state=state.to_dict()
        ), session_id

    async def process_response(
        self,
        session_id: str,
        student_response: str
    ) -> SocraticResponse:
        """
        处理学生回答，决定下一步

        Args:
            session_id: 会话ID
            student_response: 学生回答

        Returns:
            SocraticResponse: 下一步回复
        """
        state = self._sessions.get(session_id)
        if not state:
            raise ValueError(f"Session not found: {session_id}")

        if state.status != SessionStatus.ACTIVE:
            return SocraticResponse(
                response="对话已结束。",
                response_type="completed",
                should_continue=False,
                session_state=state.to_dict()
            )

        logger.info(f"[{session_id}] Processing student response, step {state.current_step}")

        # 记录学生回答
        state.student_responses.append(student_response)

        # 评估学生理解程度
        assessment = await self._assess_understanding(state, student_response)
        state.assessments.append(assessment)
        state.understanding_level = assessment["level"]

        # 决定下一步行动
        if assessment["level"] == UnderstandingLevel.COMPLETE:
            return await self._handle_complete_understanding(state)
        elif self._should_reveal_answer(state, assessment):
            return await self._reveal_answer(state)
        elif assessment["level"] == UnderstandingLevel.MOSTLY:
            return await self._handle_mostly_understanding(state, assessment)
        elif assessment["level"] == UnderstandingLevel.PARTIAL:
            return await self._handle_partial_understanding(state, assessment)
        else:
            return await self._handle_no_understanding(state, assessment)

    async def reveal_answer(self, session_id: str) -> SocraticResponse:
        """主动揭示答案"""
        state = self._sessions.get(session_id)
        if not state:
            raise ValueError(f"Session not found: {session_id}")
        return await self._reveal_answer(state)

    def get_session(self, session_id: str) -> Optional[SocraticState]:
        """获取会话状态"""
        return self._sessions.get(session_id)

    # ==================== 私有方法 ====================

    async def _prepare_context(
        self,
        question: str,
        course_id: Optional[int]
    ) -> Tuple[str, str, str]:
        """准备知识上下文"""
        from services.enhanced_rag_service import get_enhanced_rag_service
        from services.ai_service import normalize_llm_output

        # RAG检索
        try:
            rag_service = get_enhanced_rag_service(self.db)
            result = await rag_service.query(question, course_id=course_id, top_k=3)
            knowledge_context = "\n\n".join([c.snippet for c in result.citations[:3]])
            correct_answer = result.answer
        except Exception as e:
            logger.warning(f"RAG retrieval error: {e}")
            knowledge_context = ""
            correct_answer = ""

        # 提取目标概念
        prompt = f"从以下问题中提取核心概念（只输出概念名称）：{question}"
        try:
            response, _ = self.ai_service.chat(prompt)
            target_concept = normalize_llm_output(response).strip()
        except:
            target_concept = question[:50]

        return knowledge_context, target_concept, correct_answer

    async def _generate_opening(self, state: SocraticState) -> Dict[str, str]:
        """生成开场引导"""
        from services.ai_service import normalize_llm_output

        prompt = f"""你是一位善于苏格拉底式教学的老师。学生问了一个问题，你需要通过引导性问题帮助学生自己思考。

学生问题：{state.original_question}

参考知识：
{state.knowledge_context[:500] if state.knowledge_context else "无"}

请生成：
1. 一个友好的开场白（确认问题，表示愿意一起探讨）
2. 一个引导性问题（帮助学生开始思考，不要直接给答案）

用JSON格式输出：
{{
    "response": "开场白内容",
    "guiding_question": "引导性问题"
}}"""

        try:
            response, _ = self.ai_service.chat(prompt)
            response = normalize_llm_output(response)
            result = json.loads(self._clean_json(response))
            return result
        except:
            return {
                "response": f"这是一个很好的问题！让我们一起来探讨{state.target_concept}。",
                "guiding_question": f"首先，你对{state.target_concept}有什么初步的了解吗？"
            }

    async def _assess_understanding(
        self,
        state: SocraticState,
        student_response: str
    ) -> Dict[str, Any]:
        """评估学生理解程度"""
        from services.ai_service import normalize_llm_output

        prompt = f"""评估学生对问题的理解程度。

原始问题：{state.original_question}
目标概念：{state.target_concept}
参考答案要点：{state.correct_answer[:300] if state.correct_answer else "无"}

学生回答：{student_response}

请评估学生的理解程度，用JSON格式输出：
{{
    "level": "none|partial|mostly|complete",
    "correct_points": ["学生理解正确的点"],
    "missing_points": ["学生还没理解的点"],
    "misconceptions": ["学生的误解（如果有）"],
    "reasoning": "评估理由"
}}"""

        try:
            response, _ = self.ai_service.chat(prompt)
            response = normalize_llm_output(response)
            result = json.loads(self._clean_json(response))
            result["level"] = UnderstandingLevel(result.get("level", "partial"))
            return result
        except:
            return {
                "level": UnderstandingLevel.PARTIAL,
                "correct_points": [],
                "missing_points": [],
                "misconceptions": [],
                "reasoning": "评估失败"
            }

    def _should_reveal_answer(
        self,
        state: SocraticState,
        assessment: Dict[str, Any]
    ) -> bool:
        """判断是否应该揭示答案"""
        # 达到最大追问次数
        if state.current_step >= state.max_questions:
            return True

        # 学生明确表示放弃或困惑
        last_response = state.student_responses[-1].lower() if state.student_responses else ""
        give_up_keywords = ["不知道", "放弃", "告诉我答案", "直接说", "不会", "不懂"]
        if any(kw in last_response for kw in give_up_keywords):
            return True

        # 连续多次没有进步
        if len(state.assessments) >= 3:
            recent = state.assessments[-3:]
            if all(a["level"] in [UnderstandingLevel.NONE, UnderstandingLevel.PARTIAL] for a in recent):
                return True

        return False

    async def _handle_complete_understanding(
        self,
        state: SocraticState
    ) -> SocraticResponse:
        """处理完全理解的情况"""
        from services.ai_service import normalize_llm_output

        prompt = f"""学生已经完全理解了问题！请生成一个总结性的确认回复。

原始问题：{state.original_question}
目标概念：{state.target_concept}
学生的最终回答：{state.student_responses[-1] if state.student_responses else ""}

请生成：
1. 对学生理解的肯定
2. 简短总结关键要点
3. 可能的延伸学习建议

用JSON格式输出：
{{
    "confirmation": "确认和肯定内容",
    "summary": "关键要点总结",
    "extension": "延伸学习建议（可选）"
}}"""

        try:
            response, _ = self.ai_service.chat(prompt)
            response = normalize_llm_output(response)
            result = json.loads(self._clean_json(response))

            full_response = f"{result.get('confirmation', '很好！')}\n\n"
            full_response += f"**总结**：{result.get('summary', '')}\n\n"
            if result.get('extension'):
                full_response += f"**延伸学习**：{result.get('extension', '')}"

        except:
            full_response = f"太棒了！你已经完全理解了{state.target_concept}的核心概念。继续保持这种思考方式！"

        state.status = SessionStatus.COMPLETED

        return SocraticResponse(
            response=full_response,
            response_type="confirmation",
            understanding_level=UnderstandingLevel.COMPLETE,
            should_continue=False,
            session_state=state.to_dict()
        )

    async def _handle_mostly_understanding(
        self,
        state: SocraticState,
        assessment: Dict[str, Any]
    ) -> SocraticResponse:
        """处理大部分理解的情况 - 给出确认并补充细节"""
        from services.ai_service import normalize_llm_output

        missing_points = assessment.get("missing_points", [])

        prompt = f"""学生已经大部分理解了问题，但还有一些细节需要补充。

原始问题：{state.original_question}
学生回答：{state.student_responses[-1] if state.student_responses else ""}
学生理解正确的点：{assessment.get("correct_points", [])}
还需要补充的点：{missing_points}

请生成：
1. 对学生理解的肯定
2. 一个引导性问题，帮助学生思考遗漏的部分

用JSON格式输出：
{{
    "response": "肯定学生的理解，并自然过渡到下一个问题",
    "follow_up": "引导性问题"
}}"""

        try:
            response, _ = self.ai_service.chat(prompt)
            response = normalize_llm_output(response)
            result = json.loads(self._clean_json(response))

            full_response = result.get("response", "你理解得很好！")
            follow_up = result.get("follow_up", "")

        except:
            full_response = "你的理解已经很接近了！"
            follow_up = f"能再想想还有什么要点吗？"

        state.question_chain.append(follow_up)
        state.current_step += 1

        return SocraticResponse(
            response=full_response,
            response_type="question",
            follow_up_question=follow_up,
            understanding_level=UnderstandingLevel.MOSTLY,
            should_continue=True,
            session_state=state.to_dict()
        )

    async def _handle_partial_understanding(
        self,
        state: SocraticState,
        assessment: Dict[str, Any]
    ) -> SocraticResponse:
        """处理部分理解的情况 - 给出提示并追问"""
        from services.ai_service import normalize_llm_output

        correct_points = assessment.get("correct_points", [])
        missing_points = assessment.get("missing_points", [])
        misconceptions = assessment.get("misconceptions", [])

        prompt = f"""学生部分理解了问题，需要进一步引导。

原始问题：{state.original_question}
目标概念：{state.target_concept}
学生回答：{state.student_responses[-1] if state.student_responses else ""}
正确的理解：{correct_points}
遗漏的点：{missing_points}
误解（如果有）：{misconceptions}
已给过的提示：{state.hints_given}

请生成：
1. 肯定学生正确的部分
2. 一个小提示（不要直接给答案）
3. 一个更具体的引导问题

用JSON格式输出：
{{
    "response": "肯定正确部分，自然过渡",
    "hint": "一个小提示",
    "follow_up": "引导性问题"
}}"""

        try:
            response, _ = self.ai_service.chat(prompt)
            response = normalize_llm_output(response)
            result = json.loads(self._clean_json(response))

            full_response = result.get("response", "")
            hint = result.get("hint", "")
            follow_up = result.get("follow_up", "")

            if hint:
                full_response += f"\n\n💡 **提示**：{hint}"
                state.hints_given.append(hint)

        except:
            full_response = "你已经有了一些正确的想法！"
            hint = "试着从基本概念出发思考"
            follow_up = "能具体说说你是怎么理解的吗？"
            state.hints_given.append(hint)
            full_response += f"\n\n💡 **提示**：{hint}"

        state.question_chain.append(follow_up)
        state.current_step += 1

        return SocraticResponse(
            response=full_response,
            response_type="hint",
            follow_up_question=follow_up,
            hint=hint,
            understanding_level=UnderstandingLevel.PARTIAL,
            should_continue=True,
            session_state=state.to_dict()
        )

    async def _handle_no_understanding(
        self,
        state: SocraticState,
        assessment: Dict[str, Any]
    ) -> SocraticResponse:
        """处理完全不理解的情况 - 给出更多提示"""
        from services.ai_service import normalize_llm_output

        prompt = f"""学生似乎还没有理解问题，需要更多引导。

原始问题：{state.original_question}
目标概念：{state.target_concept}
学生回答：{state.student_responses[-1] if state.student_responses else ""}
已给过的提示：{state.hints_given}
当前是第{state.current_step}次追问（最多{state.max_questions}次）

请生成：
1. 鼓励性的回应（不要让学生感到挫败）
2. 一个更基础的提示
3. 一个更简单的引导问题（从基础概念开始）

用JSON格式输出：
{{
    "response": "鼓励性回应",
    "hint": "更基础的提示",
    "follow_up": "更简单的引导问题"
}}"""

        try:
            response, _ = self.ai_service.chat(prompt)
            response = normalize_llm_output(response)
            result = json.loads(self._clean_json(response))

            full_response = result.get("response", "没关系，让我们换个角度思考。")
            hint = result.get("hint", "")
            follow_up = result.get("follow_up", "")

            if hint:
                full_response += f"\n\n💡 **提示**：{hint}"
                state.hints_given.append(hint)

        except:
            full_response = "没关系，这个概念确实需要一些时间来理解。"
            hint = f"让我们从{state.target_concept}的基本定义开始"
            follow_up = f"你知道{state.target_concept}是用来做什么的吗？"
            state.hints_given.append(hint)
            full_response += f"\n\n💡 **提示**：{hint}"

        state.question_chain.append(follow_up)
        state.current_step += 1

        return SocraticResponse(
            response=full_response,
            response_type="hint",
            follow_up_question=follow_up,
            hint=hint,
            understanding_level=UnderstandingLevel.NONE,
            should_continue=True,
            session_state=state.to_dict()
        )

    async def _reveal_answer(self, state: SocraticState) -> SocraticResponse:
        """揭示答案"""
        from services.ai_service import normalize_llm_output

        prompt = f"""现在需要向学生揭示答案。请生成一个教学性的解答。

原始问题：{state.original_question}
目标概念：{state.target_concept}
参考答案：{state.correct_answer[:500] if state.correct_answer else "无"}
学生的尝试：{state.student_responses}
学生理解正确的部分：{[a.get("correct_points", []) for a in state.assessments]}

请生成一个完整的解答，包括：
1. 对学生努力的肯定
2. 完整的答案解释
3. 关键要点总结
4. 学习建议

用JSON格式输出：
{{
    "encouragement": "对学生努力的肯定",
    "answer": "完整的答案解释",
    "key_points": ["要点1", "要点2"],
    "advice": "学习建议"
}}"""

        try:
            response, _ = self.ai_service.chat(prompt)
            response = normalize_llm_output(response)
            result = json.loads(self._clean_json(response))

            full_response = f"{result.get('encouragement', '')}\n\n"
            full_response += f"**答案**：\n{result.get('answer', state.correct_answer)}\n\n"

            key_points = result.get('key_points', [])
            if key_points:
                full_response += "**关键要点**：\n"
                for i, point in enumerate(key_points, 1):
                    full_response += f"{i}. {point}\n"
                full_response += "\n"

            if result.get('advice'):
                full_response += f"**学习建议**：{result.get('advice')}"

        except:
            full_response = f"让我来解释一下这个问题。\n\n"
            full_response += f"**答案**：\n{state.correct_answer if state.correct_answer else '这个问题涉及到' + state.target_concept + '的核心概念。'}\n\n"
            full_response += "希望这个解释对你有帮助！如果还有疑问，可以继续提问。"

        state.status = SessionStatus.REVEALED
        state.should_reveal = True

        return SocraticResponse(
            response=full_response,
            response_type="reveal",
            understanding_level=state.understanding_level,
            should_continue=False,
            session_state=state.to_dict()
        )

    def _clean_json(self, content: str) -> str:
        """清理JSON响应"""
        content = content.strip()
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
        return content.strip()


# 全局会话存储 - 确保会话在请求之间持久化
_global_sessions: Dict[str, SocraticState] = {}


def get_socratic_tutor(db: Session) -> SocraticTutor:
    """获取苏格拉底教学引擎实例（使用全局会话存储）"""
    tutor = SocraticTutor(db)
    tutor._sessions = _global_sessions  # 使用全局会话存储
    return tutor
