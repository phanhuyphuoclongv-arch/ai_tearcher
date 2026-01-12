"""
Multi-Agent Workflow - 多Agent协作工作流
使用LangGraph风格的状态机实现Agent协作
"""
import logging
import time
import uuid
import asyncio
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
from sqlalchemy.orm import Session

from .base_agent import AgentType, AgentResponse
from .orchestrator import OrchestratorAgent, MultiAgentState, get_orchestrator

logger = logging.getLogger(__name__)


class WorkflowStatus(str, Enum):
    """工作流状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"


@dataclass
class WorkflowResult:
    """工作流执行结果"""
    status: WorkflowStatus
    response: str
    citations: List[Dict] = field(default_factory=list)
    agents_used: List[str] = field(default_factory=list)
    execution_time_ms: float = 0.0
    trace_id: str = ""
    state: Optional[Dict] = None
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status.value,
            "response": self.response,
            "citations": self.citations,
            "agents_used": self.agents_used,
            "execution_time_ms": self.execution_time_ms,
            "trace_id": self.trace_id,
            "error": self.error
        }


class MultiAgentWorkflow:
    """
    多Agent协作工作流

    实现类似LangGraph的状态机工作流，协调多个Agent完成复杂任务
    """

    def __init__(self, db: Session, timeout: float = 60.0):
        """
        初始化工作流

        Args:
            db: 数据库Session
            timeout: 超时时间（秒）
        """
        self.db = db
        self.timeout = timeout
        self.orchestrator = get_orchestrator(db)

    async def run(
        self,
        query: str,
        user_id: Optional[int] = None,
        course_id: Optional[int] = None,
        chapter_id: Optional[int] = None,
        teaching_mode: str = "direct"
    ) -> WorkflowResult:
        """
        运行多Agent工作流

        Args:
            query: 用户查询
            user_id: 用户ID
            course_id: 课程ID
            chapter_id: 章节ID
            teaching_mode: 教学模式 (direct/socratic/defense)

        Returns:
            WorkflowResult: 工作流执行结果
        """
        trace_id = str(uuid.uuid4())
        start_time = time.time()

        logger.info(f"[{trace_id}] Starting multi-agent workflow")

        try:
            # 构建任务和上下文
            task = {
                "query": query,
                "teaching_mode": teaching_mode
            }

            context = {
                "trace_id": trace_id,
                "user_id": user_id,
                "course_id": course_id,
                "chapter_id": chapter_id
            }

            # 使用超时执行
            try:
                response = await asyncio.wait_for(
                    self.orchestrator.execute(task, context),
                    timeout=self.timeout
                )
            except asyncio.TimeoutError:
                logger.error(f"[{trace_id}] Workflow timeout after {self.timeout}s")
                return WorkflowResult(
                    status=WorkflowStatus.TIMEOUT,
                    response="请求处理超时，请稍后重试",
                    trace_id=trace_id,
                    execution_time_ms=(time.time() - start_time) * 1000,
                    error="Timeout"
                )

            if response.success:
                data = response.data
                return WorkflowResult(
                    status=WorkflowStatus.COMPLETED,
                    response=data.get("response", ""),
                    citations=data.get("citations", []),
                    agents_used=data.get("agents_used", []),
                    execution_time_ms=(time.time() - start_time) * 1000,
                    trace_id=trace_id,
                    state=data.get("state")
                )
            else:
                return WorkflowResult(
                    status=WorkflowStatus.FAILED,
                    response="处理请求时出错",
                    trace_id=trace_id,
                    execution_time_ms=(time.time() - start_time) * 1000,
                    error=response.error
                )

        except Exception as e:
            logger.error(f"[{trace_id}] Workflow error: {e}")
            return WorkflowResult(
                status=WorkflowStatus.FAILED,
                response="系统错误，请稍后重试",
                trace_id=trace_id,
                execution_time_ms=(time.time() - start_time) * 1000,
                error=str(e)
            )


def create_multi_agent_workflow(db: Session) -> MultiAgentWorkflow:
    """创建多Agent工作流实例"""
    return MultiAgentWorkflow(db)


async def run_multi_agent_query(
    db: Session,
    query: str,
    user_id: Optional[int] = None,
    course_id: Optional[int] = None,
    chapter_id: Optional[int] = None,
    teaching_mode: str = "direct"
) -> WorkflowResult:
    """
    便捷函数：运行多Agent查询

    Args:
        db: 数据库Session
        query: 用户查询
        user_id: 用户ID
        course_id: 课程ID
        chapter_id: 章节ID
        teaching_mode: 教学模式

    Returns:
        WorkflowResult: 执行结果
    """
    workflow = create_multi_agent_workflow(db)
    return await workflow.run(
        query=query,
        user_id=user_id,
        course_id=course_id,
        chapter_id=chapter_id,
        teaching_mode=teaching_mode
    )


# ==================== LangGraph风格的节点定义 ====================
# 以下代码提供了更灵活的工作流定义方式

class WorkflowNode:
    """工作流节点"""

    def __init__(self, name: str, handler: Callable):
        self.name = name
        self.handler = handler

    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """执行节点"""
        return await self.handler(state)


class WorkflowEdge:
    """工作流边"""

    def __init__(
        self,
        source: str,
        target: str,
        condition: Optional[Callable] = None
    ):
        self.source = source
        self.target = target
        self.condition = condition

    def should_traverse(self, state: Dict[str, Any]) -> bool:
        """判断是否应该遍历这条边"""
        if self.condition is None:
            return True
        return self.condition(state)


class WorkflowGraph:
    """
    工作流图（LangGraph风格）

    支持定义节点、边和条件路由
    """

    def __init__(self):
        self.nodes: Dict[str, WorkflowNode] = {}
        self.edges: List[WorkflowEdge] = []
        self.entry_point: Optional[str] = None

    def add_node(self, name: str, handler: Callable):
        """添加节点"""
        self.nodes[name] = WorkflowNode(name, handler)

    def add_edge(
        self,
        source: str,
        target: str,
        condition: Optional[Callable] = None
    ):
        """添加边"""
        self.edges.append(WorkflowEdge(source, target, condition))

    def set_entry_point(self, name: str):
        """设置入口点"""
        self.entry_point = name

    def get_next_node(self, current: str, state: Dict[str, Any]) -> Optional[str]:
        """获取下一个节点"""
        for edge in self.edges:
            if edge.source == current and edge.should_traverse(state):
                return edge.target
        return None

    async def run(self, initial_state: Dict[str, Any]) -> Dict[str, Any]:
        """运行工作流"""
        if not self.entry_point:
            raise ValueError("Entry point not set")

        state = initial_state.copy()
        current_node = self.entry_point
        visited = set()
        max_iterations = 20

        while current_node and current_node not in visited:
            if len(visited) >= max_iterations:
                logger.warning("Max iterations reached")
                break

            visited.add(current_node)
            node = self.nodes.get(current_node)

            if not node:
                break

            logger.info(f"Executing node: {current_node}")
            state = await node.execute(state)

            # 检查是否应该结束
            if state.get("__end__"):
                break

            current_node = self.get_next_node(current_node, state)

        return state
