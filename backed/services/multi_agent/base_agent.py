"""
Base Agent - Agent基类定义
定义所有Agent的通用接口和数据结构
"""
import logging
import uuid
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime

logger = logging.getLogger(__name__)


class AgentType(str, Enum):
    """Agent类型枚举"""
    ORCHESTRATOR = "orchestrator"      # 协调者
    KNOWLEDGE = "knowledge"            # 知识检索专家
    QUIZ = "quiz"                      # 出题专家
    LEARNING_PROFILE = "learning_profile"  # 学情分析专家
    TUTOR = "tutor"                    # 教师模拟


class MessageType(str, Enum):
    """消息类型"""
    REQUEST = "request"      # 请求
    RESPONSE = "response"    # 响应
    BROADCAST = "broadcast"  # 广播
    ERROR = "error"          # 错误


@dataclass
class AgentMessage:
    """Agent间通信消息"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    from_agent: AgentType = AgentType.ORCHESTRATOR
    to_agent: AgentType = AgentType.ORCHESTRATOR
    message_type: MessageType = MessageType.REQUEST
    content: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "from_agent": self.from_agent.value,
            "to_agent": self.to_agent.value,
            "message_type": self.message_type.value,
            "content": self.content,
            "metadata": self.metadata,
            "timestamp": self.timestamp.isoformat()
        }


@dataclass
class AgentResponse:
    """Agent执行响应"""
    success: bool = True
    data: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    execution_time_ms: float = 0.0
    trace_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "success": self.success,
            "data": self.data,
            "error": self.error,
            "execution_time_ms": self.execution_time_ms,
            "trace_id": self.trace_id
        }


@dataclass
class AgentTool:
    """Agent工具定义"""
    name: str
    description: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    required_params: List[str] = field(default_factory=list)


class BaseAgent(ABC):
    """
    Agent基类

    所有专业Agent都需要继承此类并实现execute方法
    """

    def __init__(self, agent_type: AgentType, name: str, description: str):
        """
        初始化Agent

        Args:
            agent_type: Agent类型
            name: Agent名称
            description: Agent描述
        """
        self.agent_type = agent_type
        self.name = name
        self.description = description
        self.tools: List[AgentTool] = []
        self._init_tools()

        logger.info(f"Agent initialized: {name} ({agent_type.value})")

    @abstractmethod
    def _init_tools(self):
        """初始化Agent可用的工具列表（子类实现）"""
        pass

    @abstractmethod
    async def execute(self, task: Dict[str, Any], context: Dict[str, Any]) -> AgentResponse:
        """
        执行任务（子类实现）

        Args:
            task: 任务描述
            context: 上下文信息（包含用户ID、课程ID等）

        Returns:
            AgentResponse: 执行结果
        """
        pass

    def get_tools_description(self) -> str:
        """获取工具描述（用于Prompt）"""
        if not self.tools:
            return "无可用工具"

        descriptions = []
        for tool in self.tools:
            params_str = ", ".join([
                f"{k}: {v}" for k, v in tool.parameters.items()
            ])
            descriptions.append(f"- {tool.name}: {tool.description}\n  参数: {params_str}")

        return "\n".join(descriptions)

    def get_system_prompt(self) -> str:
        """获取Agent的系统提示词"""
        return f"""你是{self.name}，{self.description}

你可以使用以下工具：
{self.get_tools_description()}

请根据任务要求，选择合适的工具完成任务。"""

    async def handle_message(self, message: AgentMessage) -> AgentResponse:
        """
        处理接收到的消息

        Args:
            message: Agent消息

        Returns:
            AgentResponse: 处理结果
        """
        import time
        start_time = time.time()

        try:
            logger.info(f"[{self.name}] Handling message from {message.from_agent.value}")

            # 提取任务和上下文
            task = message.content.get("task", {})
            context = message.content.get("context", {})

            # 执行任务
            response = await self.execute(task, context)
            response.execution_time_ms = (time.time() - start_time) * 1000

            return response

        except Exception as e:
            logger.error(f"[{self.name}] Error handling message: {e}")
            return AgentResponse(
                success=False,
                error=str(e),
                execution_time_ms=(time.time() - start_time) * 1000
            )

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(name={self.name}, type={self.agent_type.value})>"
