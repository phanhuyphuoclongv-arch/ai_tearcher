"""
Agent Workflow - 简化的状态机实现
Simplified State Machine for Study Agent Workflow
不依赖LangGraph，使用简单的状态机模式
"""
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import time
import uuid
from sqlalchemy.orm import Session


class WorkflowState(str, Enum):
    """工作流状态"""
    INIT = "init"
    GET_PROGRESS = "get_progress"
    RETRIEVE_KEYPOINTS = "retrieve_keypoints"
    TEACH = "teach"
    GENERATE_QUIZ = "generate_quiz"
    WAIT_ANSWERS = "wait_answers"
    GRADE = "grade"
    DIAGNOSE = "diagnose"
    UPDATE_PROGRESS = "update_progress"
    RECOMMEND = "recommend"
    COMPLETED = "completed"
    ERROR = "error"


@dataclass
class WorkflowContext:
    """工作流上下文"""
    trace_id: str
    user_id: int
    course_id: int
    chapter_id: int
    state: WorkflowState = WorkflowState.INIT

    # 数据
    progress: Optional[Dict[str, Any]] = None
    keypoints: Optional[str] = None
    quiz: Optional[List[Dict[str, Any]]] = None
    user_answers: Optional[List[str]] = None
    grading_result: Optional[Dict[str, Any]] = None
    diagnosis: Optional[Dict[str, Any]] = None
    recommendation: Optional[Dict[str, Any]] = None

    # 追踪
    steps: List[Dict[str, Any]] = field(default_factory=list)
    start_time: float = field(default_factory=time.time)
    error: Optional[str] = None


class StudyAgentWorkflow:
    """学习Agent工作流"""

    def __init__(self, db: Session, tools):
        """
        Args:
            db: 数据库session
            tools: AgentTools实例
        """
        self.db = db
        self.tools = tools

        # 状态转换映射
        self.transitions = {
            WorkflowState.INIT: self._init_workflow,
            WorkflowState.GET_PROGRESS: self._get_progress,
            WorkflowState.RETRIEVE_KEYPOINTS: self._retrieve_keypoints,
            WorkflowState.TEACH: self._teach,
            WorkflowState.GENERATE_QUIZ: self._generate_quiz,
            WorkflowState.WAIT_ANSWERS: self._wait_answers,
            WorkflowState.GRADE: self._grade,
            WorkflowState.DIAGNOSE: self._diagnose,
            WorkflowState.UPDATE_PROGRESS: self._update_progress,
            WorkflowState.RECOMMEND: self._recommend,
        }

    async def run(self, context: WorkflowContext) -> WorkflowContext:
        """运行工作流"""
        while context.state not in [WorkflowState.COMPLETED, WorkflowState.ERROR, WorkflowState.WAIT_ANSWERS]:
            step_start = time.time()

            # 执行当前状态的处理函数
            handler = self.transitions.get(context.state)
            if not handler:
                context.state = WorkflowState.ERROR
                context.error = f"No handler for state: {context.state}"
                break

            try:
                await handler(context)

                # 记录步骤
                context.steps.append({
                    "state": context.state.value,
                    "duration_ms": int((time.time() - step_start) * 1000),
                    "timestamp": time.time()
                })

            except Exception as e:
                context.state = WorkflowState.ERROR
                context.error = str(e)
                context.steps.append({
                    "state": "error",
                    "error": str(e),
                    "timestamp": time.time()
                })
                break

        return context

    async def _init_workflow(self, context: WorkflowContext):
        """初始化工作流"""
        context.trace_id = str(uuid.uuid4())
        context.state = WorkflowState.GET_PROGRESS

    async def _get_progress(self, context: WorkflowContext):
        """获取学习进度"""
        from models import LearningProgress

        progress = self.db.query(LearningProgress).filter(
            LearningProgress.user_id == context.user_id,
            LearningProgress.chapter_id == context.chapter_id
        ).first()

        if progress:
            context.progress = {
                "mastery_score": progress.mastery_score,
                "weak_concepts": progress.weak_concepts or [],
                "confidence": progress.confidence,
                "total_attempts": progress.total_attempts
            }
        else:
            context.progress = {
                "mastery_score": 0.0,
                "weak_concepts": [],
                "confidence": 0.5,
                "total_attempts": 0
            }

        context.state = WorkflowState.RETRIEVE_KEYPOINTS

    async def _retrieve_keypoints(self, context: WorkflowContext):
        """检索章节要点"""
        from models import Chapter
        from services.ai_service import normalize_llm_output

        chapter = self.db.query(Chapter).filter(Chapter.id == context.chapter_id).first()
        if not chapter:
            raise ValueError(f"Chapter {context.chapter_id} not found")

        # 使用RAG检索要点
        query = f"请总结{chapter.title}的核心要点和重点知识"
        result = await self.tools.search_kb(query, context.course_id, context.chapter_id)

        # Normalize the answer to ensure it's a string
        raw_answer = result.get("answer", chapter.content[:500] if chapter.content else "")
        context.keypoints = normalize_llm_output(raw_answer)
        context.state = WorkflowState.TEACH

    async def _teach(self, context: WorkflowContext):
        """讲解要点"""
        # 这一步主要是准备教学内容，实际讲解由前端展示
        # 可以根据用户的薄弱点调整讲解重点
        weak_concepts = context.progress.get("weak_concepts", [])

        if weak_concepts:
            # 针对薄弱点补充讲解
            from services.ai_service import ai_service, normalize_llm_output
            prompt = f"""基于以下要点，特别针对学生的薄弱概念进行讲解：

要点：
{context.keypoints}

学生薄弱概念：{', '.join(weak_concepts)}

请用通俗易懂的语言，重点讲解这些薄弱概念，并给出例子。"""

            enhanced_teaching, _ = ai_service.chat(prompt)
            context.keypoints = normalize_llm_output(enhanced_teaching)

        context.state = WorkflowState.GENERATE_QUIZ

    async def _generate_quiz(self, context: WorkflowContext):
        """生成测验题目"""
        # 难度递进：根据掌握度调整
        mastery = context.progress.get("mastery_score", 0.0)

        if mastery < 0.5:
            difficulty = "easy"
            count = 5
        elif mastery < 0.8:
            difficulty = "progressive"  # 混合难度
            count = 5
        else:
            difficulty = "hard"
            count = 5

        quiz = await self.tools.generate_questions(
            chapter_id=context.chapter_id,
            difficulty=difficulty,
            count=count,
            user_id=context.user_id
        )

        context.quiz = quiz
        context.state = WorkflowState.WAIT_ANSWERS

    async def _wait_answers(self, context: WorkflowContext):
        """等待用户答题（暂停状态）"""
        # 这个状态会暂停工作流，等待前端提交答案
        pass

    async def _grade(self, context: WorkflowContext):
        """批改答案"""
        if not context.user_answers or not context.quiz:
            raise ValueError("Missing answers or quiz")

        grading_result = await self.tools.grade_answers(
            context.quiz,
            context.user_answers
        )

        context.grading_result = grading_result
        context.state = WorkflowState.DIAGNOSE

    async def _diagnose(self, context: WorkflowContext):
        """诊断薄弱点"""
        grading = context.grading_result
        weak_concepts = grading.get("weak_concepts", [])
        accuracy = grading.get("accuracy", 0.0)

        # 生成诊断报告
        diagnosis = {
            "accuracy": accuracy,
            "weak_concepts": weak_concepts,
            "strong_points": [],
            "suggestions": []
        }

        # 分析强项
        for i, result in enumerate(grading.get("results", [])):
            if result["is_correct"] and i < len(context.quiz):
                concept = context.quiz[i].get("concept", "")
                if concept:
                    diagnosis["strong_points"].append(concept)

        # 生成建议
        if accuracy < 0.6:
            diagnosis["suggestions"].append("建议重新学习本章节内容")
            diagnosis["suggestions"].append("重点关注：" + ", ".join(weak_concepts[:3]))
        elif accuracy < 0.8:
            diagnosis["suggestions"].append("基础掌握良好，建议多做练习巩固")
        else:
            diagnosis["suggestions"].append("掌握优秀，可以进入下一章节")

        context.diagnosis = diagnosis
        context.state = WorkflowState.UPDATE_PROGRESS

    async def _update_progress(self, context: WorkflowContext):
        """更新学习进度"""
        progress_update = self.tools.update_progress(
            user_id=context.user_id,
            course_id=context.course_id,
            chapter_id=context.chapter_id,
            grading_result=context.grading_result
        )

        context.progress = progress_update
        context.state = WorkflowState.RECOMMEND

    async def _recommend(self, context: WorkflowContext):
        """推荐下一步"""
        recommendation = await self.tools.recommend_next_steps(
            user_id=context.user_id,
            course_id=context.course_id,
            current_chapter_id=context.chapter_id
        )

        context.recommendation = recommendation
        context.state = WorkflowState.COMPLETED

    def resume_from_answers(self, context: WorkflowContext, user_answers: List[str]) -> WorkflowContext:
        """从答题状态恢复（用户提交答案后）"""
        if context.state != WorkflowState.WAIT_ANSWERS:
            raise ValueError(f"Cannot resume from state: {context.state}")

        context.user_answers = user_answers
        context.state = WorkflowState.GRADE
        return context


# 工作流管理器（用于存储和恢复工作流状态）
class WorkflowManager:
    """工作流管理器"""

    def __init__(self):
        self._workflows: Dict[str, WorkflowContext] = {}

    def save(self, context: WorkflowContext):
        """保存工作流状态"""
        self._workflows[context.trace_id] = context

    def load(self, trace_id: str) -> Optional[WorkflowContext]:
        """加载工作流状态"""
        return self._workflows.get(trace_id)

    def delete(self, trace_id: str):
        """删除工作流状态"""
        if trace_id in self._workflows:
            del self._workflows[trace_id]


# 全局实例
workflow_manager = WorkflowManager()


def get_study_workflow(db: Session) -> StudyAgentWorkflow:
    """获取学习工作流实例"""
    from services.agent_tools import get_agent_tools
    tools = get_agent_tools(db)
    return StudyAgentWorkflow(db, tools)
