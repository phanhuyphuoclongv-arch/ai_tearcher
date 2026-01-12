"""
Orchestrator Agent - 协调者Agent
负责任务分发、Agent协调、结果整合
"""
import logging
import time
import uuid
from typing import Dict, Any, List, Optional, Set
from dataclasses import dataclass, field
from enum import Enum
from sqlalchemy.orm import Session

from .base_agent import BaseAgent, AgentType, AgentTool, AgentResponse, AgentMessage, MessageType

logger = logging.getLogger(__name__)


class IntentType(str, Enum):
    """用户意图类型"""
    KNOWLEDGE_QUERY = "knowledge_query"      # 知识查询
    PRACTICE_REQUEST = "practice_request"    # 练习请求
    PROGRESS_CHECK = "progress_check"        # 进度查询
    COMPREHENSIVE = "comprehensive"          # 综合学习
    EXPLANATION = "explanation"              # 概念解释
    UNKNOWN = "unknown"


@dataclass
class MultiAgentState:
    """多Agent协作状态"""
    trace_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_query: str = ""
    user_id: Optional[int] = None
    course_id: Optional[int] = None
    chapter_id: Optional[int] = None

    # 意图分析结果
    intent: IntentType = IntentType.UNKNOWN
    need_agents: List[AgentType] = field(default_factory=list)

    # Agent执行结果
    knowledge_result: Optional[Dict] = None
    quiz_result: Optional[Dict] = None
    profile_result: Optional[Dict] = None
    tutor_result: Optional[Dict] = None

    # 协调状态
    completed_agents: Set[AgentType] = field(default_factory=set)
    agent_messages: List[AgentMessage] = field(default_factory=list)

    # 最终结果
    final_response: Optional[str] = None
    citations: List[Dict] = field(default_factory=list)

    # 执行追踪
    start_time: float = field(default_factory=time.time)
    execution_log: List[Dict] = field(default_factory=list)
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "trace_id": self.trace_id,
            "user_query": self.user_query,
            "intent": self.intent.value,
            "need_agents": [a.value for a in self.need_agents],
            "completed_agents": [a.value for a in self.completed_agents],
            "has_knowledge": self.knowledge_result is not None,
            "has_quiz": self.quiz_result is not None,
            "has_profile": self.profile_result is not None,
            "final_response": self.final_response,
            "execution_time_ms": (time.time() - self.start_time) * 1000,
            "error": self.error
        }


class OrchestratorAgent(BaseAgent):
    """
    协调者Agent - 负责任务分发和结果整合

    职责:
    1. 分析用户意图，决定需要哪些Agent参与
    2. 协调Agent执行顺序
    3. 整合各Agent结果，生成最终回复
    """

    # 意图关键词映射
    INTENT_KEYWORDS = {
        IntentType.KNOWLEDGE_QUERY: [
            "什么是", "解释", "介绍", "原理", "概念", "定义", "如何", "怎么",
            "为什么", "区别", "比较", "what", "how", "why", "explain"
        ],
        IntentType.PRACTICE_REQUEST: [
            "出题", "练习", "测试", "考考我", "题目", "做题", "quiz", "test",
            "练一练", "检验", "巩固"
        ],
        IntentType.PROGRESS_CHECK: [
            "进度", "掌握", "学习情况", "薄弱", "弱点", "统计", "分析",
            "progress", "mastery", "weakness"
        ],
        IntentType.EXPLANATION: [
            "详细解释", "深入讲解", "举例说明", "通俗", "简单说",
            "不理解", "不明白", "confused"
        ]
    }

    def __init__(self, db: Session):
        """初始化协调者Agent"""
        self.db = db
        self._agents: Dict[AgentType, BaseAgent] = {}
        super().__init__(
            agent_type=AgentType.ORCHESTRATOR,
            name="协调者",
            description="负责分析用户意图、协调各专业Agent、整合结果生成最终回复"
        )

    def _init_tools(self):
        """初始化工具列表"""
        self.tools = [
            AgentTool(
                name="analyze_intent",
                description="分析用户意图，决定需要调用哪些Agent",
                parameters={"query": "用户查询"},
                required_params=["query"]
            ),
            AgentTool(
                name="dispatch_to_agent",
                description="将任务分发给指定Agent",
                parameters={"agent_type": "Agent类型", "task": "任务内容"},
                required_params=["agent_type", "task"]
            ),
            AgentTool(
                name="synthesize_results",
                description="整合各Agent的结果",
                parameters={"results": "各Agent的结果"},
                required_params=["results"]
            )
        ]

    def _get_agent(self, agent_type: AgentType) -> BaseAgent:
        """获取或创建Agent实例"""
        if agent_type not in self._agents:
            if agent_type == AgentType.KNOWLEDGE:
                from .knowledge_agent import KnowledgeAgent
                self._agents[agent_type] = KnowledgeAgent(self.db)
            elif agent_type == AgentType.QUIZ:
                from .quiz_agent import QuizAgent
                self._agents[agent_type] = QuizAgent(self.db)
            elif agent_type == AgentType.LEARNING_PROFILE:
                from .profile_agent import LearningProfileAgent
                self._agents[agent_type] = LearningProfileAgent(self.db)
            elif agent_type == AgentType.TUTOR:
                from .tutor_agent import TutorAgent
                self._agents[agent_type] = TutorAgent(self.db)
        return self._agents.get(agent_type)

    async def execute(self, task: Dict[str, Any], context: Dict[str, Any]) -> AgentResponse:
        """执行协调任务"""
        start_time = time.time()
        trace_id = context.get("trace_id", str(uuid.uuid4()))

        try:
            query = task.get("query", "")
            teaching_mode = task.get("teaching_mode", "direct")

            logger.info(f"[{trace_id}] Orchestrator processing: {query[:50]}...")

            # 创建状态
            state = MultiAgentState(
                trace_id=trace_id,
                user_query=query,
                user_id=context.get("user_id"),
                course_id=context.get("course_id"),
                chapter_id=context.get("chapter_id")
            )

            # 1. 分析意图
            state = await self._analyze_intent(state)

            # 2. 执行各Agent
            state = await self._execute_agents(state, context)

            # 3. 整合结果
            state = await self._synthesize_response(state, teaching_mode)

            return AgentResponse(
                success=True,
                data={
                    "response": state.final_response,
                    "citations": state.citations,
                    "intent": state.intent.value,
                    "agents_used": [a.value for a in state.completed_agents],
                    "state": state.to_dict()
                },
                execution_time_ms=(time.time() - start_time) * 1000,
                trace_id=trace_id
            )

        except Exception as e:
            logger.error(f"[{trace_id}] Orchestrator error: {e}")
            return AgentResponse(
                success=False,
                error=str(e),
                execution_time_ms=(time.time() - start_time) * 1000,
                trace_id=trace_id
            )

    async def _analyze_intent(self, state: MultiAgentState) -> MultiAgentState:
        """分析用户意图"""
        query_lower = state.user_query.lower()

        # 基于关键词匹配意图
        intent_scores = {intent: 0 for intent in IntentType}

        for intent, keywords in self.INTENT_KEYWORDS.items():
            for keyword in keywords:
                if keyword in query_lower:
                    intent_scores[intent] += 1

        # 选择得分最高的意图
        max_score = max(intent_scores.values())
        if max_score > 0:
            state.intent = max(intent_scores, key=intent_scores.get)
        else:
            state.intent = IntentType.KNOWLEDGE_QUERY  # 默认知识查询

        # 根据意图决定需要的Agent
        state.need_agents = self._get_required_agents(state.intent)

        state.execution_log.append({
            "step": "analyze_intent",
            "intent": state.intent.value,
            "need_agents": [a.value for a in state.need_agents],
            "timestamp": time.time()
        })

        logger.info(f"[{state.trace_id}] Intent: {state.intent.value}, Agents: {state.need_agents}")
        return state

    def _get_required_agents(self, intent: IntentType) -> List[AgentType]:
        """根据意图获取需要的Agent列表"""
        agent_mapping = {
            IntentType.KNOWLEDGE_QUERY: [AgentType.KNOWLEDGE, AgentType.TUTOR],
            IntentType.PRACTICE_REQUEST: [AgentType.QUIZ, AgentType.LEARNING_PROFILE, AgentType.TUTOR],
            IntentType.PROGRESS_CHECK: [AgentType.LEARNING_PROFILE, AgentType.TUTOR],
            IntentType.EXPLANATION: [AgentType.KNOWLEDGE, AgentType.TUTOR],
            IntentType.COMPREHENSIVE: [
                AgentType.KNOWLEDGE, AgentType.QUIZ,
                AgentType.LEARNING_PROFILE, AgentType.TUTOR
            ],
            IntentType.UNKNOWN: [AgentType.KNOWLEDGE, AgentType.TUTOR]
        }
        return agent_mapping.get(intent, [AgentType.KNOWLEDGE, AgentType.TUTOR])

    async def _execute_agents(
        self,
        state: MultiAgentState,
        context: Dict[str, Any]
    ) -> MultiAgentState:
        """执行所需的Agent"""
        for agent_type in state.need_agents:
            if agent_type == AgentType.TUTOR:
                continue  # Tutor最后执行

            try:
                agent = self._get_agent(agent_type)
                if not agent:
                    continue

                # 构建任务
                task = self._build_agent_task(agent_type, state)
                agent_context = {
                    "trace_id": state.trace_id,
                    "user_id": state.user_id,
                    "course_id": state.course_id,
                    "chapter_id": state.chapter_id
                }

                # 执行Agent
                logger.info(f"[{state.trace_id}] Executing {agent_type.value}")
                response = await agent.execute(task, agent_context)

                # 保存结果
                if response.success:
                    self._save_agent_result(state, agent_type, response.data)
                    state.completed_agents.add(agent_type)

                state.execution_log.append({
                    "step": f"execute_{agent_type.value}",
                    "success": response.success,
                    "execution_time_ms": response.execution_time_ms,
                    "timestamp": time.time()
                })

            except Exception as e:
                logger.error(f"[{state.trace_id}] Error executing {agent_type.value}: {e}")
                state.execution_log.append({
                    "step": f"execute_{agent_type.value}",
                    "success": False,
                    "error": str(e),
                    "timestamp": time.time()
                })

        return state

    def _build_agent_task(
        self,
        agent_type: AgentType,
        state: MultiAgentState
    ) -> Dict[str, Any]:
        """为Agent构建任务"""
        if agent_type == AgentType.KNOWLEDGE:
            return {
                "action": "search",
                "query": state.user_query,
                "top_k": 5
            }
        elif agent_type == AgentType.QUIZ:
            return {
                "action": "generate",
                "knowledge_points": [],  # 从知识结果中提取
                "difficulty": "progressive",
                "count": 3
            }
        elif agent_type == AgentType.LEARNING_PROFILE:
            return {
                "action": "get_progress"
            }
        else:
            return {"query": state.user_query}

    def _save_agent_result(
        self,
        state: MultiAgentState,
        agent_type: AgentType,
        data: Dict[str, Any]
    ):
        """保存Agent执行结果"""
        if agent_type == AgentType.KNOWLEDGE:
            state.knowledge_result = data
            # 提取引用
            if "citations" in data:
                state.citations.extend(data["citations"])
        elif agent_type == AgentType.QUIZ:
            state.quiz_result = data
        elif agent_type == AgentType.LEARNING_PROFILE:
            state.profile_result = data

    async def _synthesize_response(
        self,
        state: MultiAgentState,
        teaching_mode: str = "direct"
    ) -> MultiAgentState:
        """整合结果生成最终回复"""
        try:
            tutor = self._get_agent(AgentType.TUTOR)
            if not tutor:
                state.final_response = state.knowledge_result.get("answer", "抱歉，无法生成回复")
                return state

            # 构建Tutor任务
            task = {
                "action": "synthesize",
                "student_message": state.user_query,
                "knowledge_result": state.knowledge_result,
                "quiz_result": state.quiz_result,
                "profile_result": state.profile_result,
                "teaching_mode": teaching_mode
            }

            context = {
                "trace_id": state.trace_id,
                "user_id": state.user_id,
                "course_id": state.course_id
            }

            response = await tutor.execute(task, context)

            if response.success:
                state.tutor_result = response.data
                state.final_response = response.data.get("response", "")
                state.completed_agents.add(AgentType.TUTOR)
            else:
                # 降级：直接使用知识检索结果
                if state.knowledge_result:
                    state.final_response = state.knowledge_result.get("answer", "抱歉，处理请求时出错")
                else:
                    state.final_response = "抱歉，处理请求时出错"

            state.execution_log.append({
                "step": "synthesize",
                "success": response.success,
                "timestamp": time.time()
            })

        except Exception as e:
            logger.error(f"[{state.trace_id}] Error synthesizing response: {e}")
            state.error = str(e)
            if state.knowledge_result:
                state.final_response = state.knowledge_result.get("answer", "处理请求时出错")

        return state


def get_orchestrator(db: Session) -> OrchestratorAgent:
    """获取协调者Agent实例"""
    return OrchestratorAgent(db)
