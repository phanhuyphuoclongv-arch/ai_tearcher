"""
Multi-Agent System - 多Agent协作系统
对应课程第7章：AI智能体开发

架构设计:
                    ┌──────────────────┐
                    │  Orchestrator    │
                    │  协调者Agent      │
                    └────────┬─────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
        ▼                    ▼                    ▼
┌───────────────┐   ┌───────────────┐   ┌───────────────┐
│ Knowledge     │   │ Quiz          │   │ Learning      │
│ Agent         │   │ Agent         │   │ Profile Agent │
└───────────────┘   └───────────────┘   └───────────────┘
        │                    │                    │
        └────────────────────┼────────────────────┘
                             │
                             ▼
                    ┌──────────────────┐
                    │  Tutor Agent     │
                    │  教师模拟Agent    │
                    └──────────────────┘
"""

from .base_agent import BaseAgent, AgentType, AgentMessage, AgentResponse
from .knowledge_agent import KnowledgeAgent
from .quiz_agent import QuizAgent
from .profile_agent import LearningProfileAgent
from .tutor_agent import TutorAgent
from .orchestrator import OrchestratorAgent, MultiAgentState
from .workflow import create_multi_agent_workflow, run_multi_agent_query

__all__ = [
    "BaseAgent",
    "AgentType",
    "AgentMessage",
    "AgentResponse",
    "KnowledgeAgent",
    "QuizAgent",
    "LearningProfileAgent",
    "TutorAgent",
    "OrchestratorAgent",
    "MultiAgentState",
    "create_multi_agent_workflow",
    "run_multi_agent_query",
]
