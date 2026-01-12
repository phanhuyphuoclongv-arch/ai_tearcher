"""
Tutor Agent - 教师模拟Agent
负责教学对话、苏格拉底式追问、答辩模拟等
"""
import logging
import time
import json
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from .base_agent import BaseAgent, AgentType, AgentTool, AgentResponse

logger = logging.getLogger(__name__)


class TeachingMode:
    """教学模式"""
    DIRECT = "direct"          # 直接讲解
    SOCRATIC = "socratic"      # 苏格拉底式追问
    DEFENSE = "defense"        # 答辩模式


class TutorAgent(BaseAgent):
    """
    教师模拟Agent - 负责教学对话和引导

    教学模式:
    1. 直接讲解模式: 直接给出答案和解释
    2. 苏格拉底模式: 通过追问引导学生思考
    3. 答辩模式: 扮演提问者，考察学生理解
    """

    def __init__(self, db: Session):
        """
        初始化教师模拟Agent

        Args:
            db: 数据库Session
        """
        self.db = db
        super().__init__(
            agent_type=AgentType.TUTOR,
            name="智能教师",
            description="负责教学对话、引导学生思考、解答疑问，支持多种教学模式"
        )

    def _init_tools(self):
        """初始化工具列表"""
        self.tools = [
            AgentTool(
                name="generate_response",
                description="生成教学回复",
                parameters={
                    "student_message": "学生消息",
                    "context": "对话上下文",
                    "teaching_mode": "教学模式: direct/socratic/defense"
                },
                required_params=["student_message"]
            ),
            AgentTool(
                name="generate_explanation",
                description="生成概念解释",
                parameters={
                    "concept": "要解释的概念",
                    "student_level": "学生水平: beginner/intermediate/advanced"
                },
                required_params=["concept"]
            ),
            AgentTool(
                name="generate_follow_up",
                description="生成追问问题",
                parameters={
                    "topic": "讨论主题",
                    "student_response": "学生回答",
                    "understanding_level": "理解程度: none/partial/mostly/complete"
                },
                required_params=["topic", "student_response"]
            )
        ]

    async def execute(self, task: Dict[str, Any], context: Dict[str, Any]) -> AgentResponse:
        """
        执行教学任务

        Args:
            task: 任务描述
            context: 上下文信息

        Returns:
            AgentResponse: 执行结果
        """
        start_time = time.time()
        trace_id = context.get("trace_id", "")

        try:
            action = task.get("action", "respond")
            teaching_mode = task.get("teaching_mode", TeachingMode.DIRECT)

            logger.info(f"[{trace_id}] TutorAgent executing: {action}, mode: {teaching_mode}")

            if action == "respond":
                result = await self._generate_response(
                    student_message=task.get("student_message", ""),
                    knowledge_context=task.get("knowledge_context", ""),
                    teaching_mode=teaching_mode,
                    conversation_history=task.get("conversation_history", [])
                )
            elif action == "explain":
                result = await self._generate_explanation(
                    concept=task.get("concept", ""),
                    student_level=task.get("student_level", "intermediate"),
                    knowledge_context=task.get("knowledge_context", "")
                )
            elif action == "follow_up":
                result = await self._generate_follow_up(
                    topic=task.get("topic", ""),
                    student_response=task.get("student_response", ""),
                    understanding_level=task.get("understanding_level", "partial")
                )
            elif action == "synthesize":
                # 整合其他Agent的结果生成最终回复
                result = await self._synthesize_response(
                    student_message=task.get("student_message", ""),
                    knowledge_result=task.get("knowledge_result"),
                    quiz_result=task.get("quiz_result"),
                    profile_result=task.get("profile_result"),
                    teaching_mode=teaching_mode
                )
            else:
                result = {"error": f"Unknown action: {action}"}

            return AgentResponse(
                success=True,
                data=result,
                execution_time_ms=(time.time() - start_time) * 1000,
                trace_id=trace_id
            )

        except Exception as e:
            logger.error(f"[{trace_id}] TutorAgent error: {e}")
            return AgentResponse(
                success=False,
                error=str(e),
                execution_time_ms=(time.time() - start_time) * 1000,
                trace_id=trace_id
            )

    async def _generate_response(
        self,
        student_message: str,
        knowledge_context: str = "",
        teaching_mode: str = TeachingMode.DIRECT,
        conversation_history: List[Dict] = None
    ) -> Dict[str, Any]:
        """生成教学回复"""
        from services.ai_service import AIService, normalize_llm_output

        conversation_history = conversation_history or []

        # 构建历史对话文本
        history_text = ""
        if conversation_history:
            history_text = "\n".join([
                f"{'学生' if h.get('role') == 'user' else '老师'}: {h.get('content', '')}"
                for h in conversation_history[-6:]
            ])

        # 根据教学模式选择提示词
        if teaching_mode == TeachingMode.SOCRATIC:
            system_prompt = self._get_socratic_prompt()
        elif teaching_mode == TeachingMode.DEFENSE:
            system_prompt = self._get_defense_prompt()
        else:
            system_prompt = self._get_direct_prompt()

        prompt = f"""{system_prompt}

{"参考资料：" + knowledge_context if knowledge_context else ""}

{"对话历史：" + history_text if history_text else ""}

学生问题/回答：{student_message}

请生成回复："""

        ai_service = AIService()
        response, _ = ai_service.chat(prompt)
        response = normalize_llm_output(response)

        return {
            "response": response,
            "teaching_mode": teaching_mode,
            "has_follow_up": teaching_mode == TeachingMode.SOCRATIC
        }

    async def _generate_explanation(
        self,
        concept: str,
        student_level: str = "intermediate",
        knowledge_context: str = ""
    ) -> Dict[str, Any]:
        """生成概念解释"""
        from services.ai_service import AIService, normalize_llm_output

        level_prompts = {
            "beginner": "请用最简单的语言解释，避免专业术语，多用类比和生活中的例子",
            "intermediate": "请提供清晰的解释，可以使用一些专业术语，但要解释清楚",
            "advanced": "请提供深入的技术解释，可以包含原理、公式和高级应用"
        }

        level_instruction = level_prompts.get(student_level, level_prompts["intermediate"])

        prompt = f"""你是一位经验丰富的教师，请解释概念：{concept}

{level_instruction}

{"参考资料：" + knowledge_context if knowledge_context else ""}

请按以下结构组织回答：
1. 简洁定义（1-2句话）
2. 核心原理
3. 具体例子
4. 常见误区（如果有）
5. 与其他概念的关联"""

        ai_service = AIService()
        response, _ = ai_service.chat(prompt)
        response = normalize_llm_output(response)

        return {
            "concept": concept,
            "explanation": response,
            "level": student_level
        }

    async def _generate_follow_up(
        self,
        topic: str,
        student_response: str,
        understanding_level: str = "partial"
    ) -> Dict[str, Any]:
        """生成追问问题（苏格拉底式）"""
        from services.ai_service import AIService, normalize_llm_output

        level_strategies = {
            "none": "学生完全不理解，需要从最基础的概念开始引导",
            "partial": "学生有部分理解，需要聚焦于理解不清的部分进行追问",
            "mostly": "学生大部分理解正确，可以追问更深入的问题",
            "complete": "学生理解完整，可以问一个拓展性问题"
        }

        strategy = level_strategies.get(understanding_level, level_strategies["partial"])

        prompt = f"""你是一位善于苏格拉底式教学的老师。

主题：{topic}
学生回答：{student_response}
理解程度：{understanding_level}
引导策略：{strategy}

请生成一个引导性问题，帮助学生进一步思考。

要求：
1. 不要直接给出答案
2. 问题要具体，学生能够回答
3. 基于学生已有的认知
4. 一次只聚焦一个点

请用JSON格式输出：
{{
    "follow_up_question": "你的追问问题",
    "hint": "如果学生仍然困惑，可以给的小提示",
    "target_understanding": "这个问题希望引导学生理解什么"
}}"""

        ai_service = AIService()
        response, _ = ai_service.chat(prompt)
        response = normalize_llm_output(response)

        try:
            result = json.loads(self._clean_json(response))
            return result
        except:
            return {
                "follow_up_question": response,
                "hint": "",
                "target_understanding": ""
            }

    async def _synthesize_response(
        self,
        student_message: str,
        knowledge_result: Optional[Dict] = None,
        quiz_result: Optional[Dict] = None,
        profile_result: Optional[Dict] = None,
        teaching_mode: str = TeachingMode.DIRECT
    ) -> Dict[str, Any]:
        """整合多个Agent的结果生成最终回复"""
        from services.ai_service import AIService, normalize_llm_output

        # 构建上下文
        context_parts = []

        if knowledge_result and knowledge_result.get("answer"):
            context_parts.append(f"【知识检索结果】\n{knowledge_result['answer']}")

        if quiz_result and quiz_result.get("questions"):
            questions_text = "\n".join([
                f"- {q.get('question', '')}"
                for q in quiz_result['questions'][:3]
            ])
            context_parts.append(f"【相关练习题】\n{questions_text}")

        if profile_result:
            mastery = profile_result.get("mastery_score", 0)
            weak = profile_result.get("weak_concepts", [])
            context_parts.append(
                f"【学习画像】\n掌握度: {mastery:.1%}\n薄弱点: {', '.join(weak[:3]) if weak else '无'}"
            )

        context = "\n\n".join(context_parts)

        # 根据教学模式生成回复
        mode_instructions = {
            TeachingMode.DIRECT: "请直接、清晰地回答学生的问题",
            TeachingMode.SOCRATIC: "请通过提问引导学生思考，不要直接给出答案",
            TeachingMode.DEFENSE: "请扮演答辩委员，对学生的回答进行追问和考察"
        }

        prompt = f"""你是一位智能教师助手。

学生消息：{student_message}

{context}

教学模式：{teaching_mode}
指导原则：{mode_instructions.get(teaching_mode, mode_instructions[TeachingMode.DIRECT])}

请生成一个有帮助的回复，要：
1. 针对学生的具体问题
2. 利用检索到的知识
3. 考虑学生的学习情况
4. 符合当前的教学模式"""

        ai_service = AIService()
        response, _ = ai_service.chat(prompt)
        response = normalize_llm_output(response)

        return {
            "response": response,
            "teaching_mode": teaching_mode,
            "sources_used": {
                "knowledge": knowledge_result is not None,
                "quiz": quiz_result is not None,
                "profile": profile_result is not None
            }
        }

    def _get_direct_prompt(self) -> str:
        """获取直接讲解模式的系统提示词"""
        return """你是一位经验丰富的教师，擅长清晰、准确地解答学生的问题。

教学原则：
1. 直接回答问题，不绕弯子
2. 解释要清晰，逻辑要严密
3. 适当举例帮助理解
4. 如果问题有多个方面，分点回答"""

    def _get_socratic_prompt(self) -> str:
        """获取苏格拉底模式的系统提示词"""
        return """你是一位善于苏格拉底式教学的老师。你的目标是通过提问引导学生自己发现答案。

教学原则：
1. 不直接给出答案
2. 通过追问引导思考
3. 从学生已知的出发
4. 一次只聚焦一个点
5. 适时给出提示，但不是答案
6. 当学生接近正确答案时，给予肯定"""

    def _get_defense_prompt(self) -> str:
        """获取答辩模式的系统提示词"""
        return """你是一位答辩委员会成员，正在考察学生对知识的理解。

考察原则：
1. 提出有深度的问题
2. 追问细节和原理
3. 考察学生的理解深度
4. 对回答进行评价
5. 保持专业但友好的态度"""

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


def get_tutor_agent(db: Session) -> TutorAgent:
    """获取教师模拟Agent实例"""
    return TutorAgent(db)
