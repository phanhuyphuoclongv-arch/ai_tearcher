"""
Learning Profile Agent - 学情分析专家
负责学习进度查询、画像更新、弱点分析等
"""
import logging
import time
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func

from .base_agent import BaseAgent, AgentType, AgentTool, AgentResponse

logger = logging.getLogger(__name__)


class LearningProfileAgent(BaseAgent):
    """
    学情分析Agent - 负责学习画像管理

    工具集:
    1. get_learning_progress: 获取学习进度
    2. update_progress: 更新学习进度
    3. analyze_weakness: 分析薄弱点
    4. get_learning_stats: 获取学习统计
    """

    def __init__(self, db: Session):
        """
        初始化学情分析Agent

        Args:
            db: 数据库Session
        """
        self.db = db
        super().__init__(
            agent_type=AgentType.LEARNING_PROFILE,
            name="学情分析专家",
            description="负责追踪学习进度、分析学习画像、识别薄弱知识点、提供个性化建议"
        )

    def _init_tools(self):
        """初始化工具列表"""
        self.tools = [
            AgentTool(
                name="get_learning_progress",
                description="获取用户在某课程/章节的学习进度",
                parameters={
                    "user_id": "用户ID",
                    "course_id": "课程ID",
                    "chapter_id": "章节ID（可选）"
                },
                required_params=["user_id", "course_id"]
            ),
            AgentTool(
                name="update_progress",
                description="更新学习进度",
                parameters={
                    "user_id": "用户ID",
                    "course_id": "课程ID",
                    "chapter_id": "章节ID",
                    "score": "本次得分",
                    "weak_concepts": "薄弱概念列表"
                },
                required_params=["user_id", "course_id", "chapter_id"]
            ),
            AgentTool(
                name="analyze_weakness",
                description="分析用户的薄弱知识点",
                parameters={
                    "user_id": "用户ID",
                    "course_id": "课程ID（可选）"
                },
                required_params=["user_id"]
            ),
            AgentTool(
                name="get_learning_stats",
                description="获取学习统计数据",
                parameters={
                    "user_id": "用户ID",
                    "days": "统计天数，默认7天"
                },
                required_params=["user_id"]
            )
        ]

    async def execute(self, task: Dict[str, Any], context: Dict[str, Any]) -> AgentResponse:
        """
        执行学情分析任务

        Args:
            task: 任务描述
            context: 上下文信息

        Returns:
            AgentResponse: 执行结果
        """
        start_time = time.time()
        trace_id = context.get("trace_id", "")
        user_id = context.get("user_id")

        try:
            action = task.get("action", "get_progress")
            logger.info(f"[{trace_id}] LearningProfileAgent executing: {action}")

            if action == "get_progress":
                result = await self._get_learning_progress(
                    user_id=user_id,
                    course_id=context.get("course_id"),
                    chapter_id=context.get("chapter_id")
                )
            elif action == "update":
                result = await self._update_progress(
                    user_id=user_id,
                    course_id=context.get("course_id"),
                    chapter_id=context.get("chapter_id"),
                    score=task.get("score", 0),
                    weak_concepts=task.get("weak_concepts", [])
                )
            elif action == "analyze_weakness":
                result = await self._analyze_weakness(
                    user_id=user_id,
                    course_id=context.get("course_id")
                )
            elif action == "stats":
                result = await self._get_learning_stats(
                    user_id=user_id,
                    days=task.get("days", 7)
                )
            elif action == "recommend":
                result = await self._get_recommendations(
                    user_id=user_id,
                    course_id=context.get("course_id")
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
            logger.error(f"[{trace_id}] LearningProfileAgent error: {e}")
            return AgentResponse(
                success=False,
                error=str(e),
                execution_time_ms=(time.time() - start_time) * 1000,
                trace_id=trace_id
            )

    async def _get_learning_progress(
        self,
        user_id: int,
        course_id: Optional[int] = None,
        chapter_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """获取学习进度"""
        from models import LearningProgress, Course, Chapter

        query = self.db.query(LearningProgress).filter(
            LearningProgress.user_id == user_id
        )

        if course_id:
            query = query.filter(LearningProgress.course_id == course_id)
        if chapter_id:
            query = query.filter(LearningProgress.chapter_id == chapter_id)

        progress_list = query.all()

        if not progress_list:
            return {
                "has_progress": False,
                "message": "暂无学习记录",
                "mastery_score": 0.0,
                "weak_concepts": [],
                "confidence": 0.5
            }

        # 汇总进度
        total_mastery = sum(p.mastery_score for p in progress_list)
        avg_mastery = total_mastery / len(progress_list) if progress_list else 0

        all_weak_concepts = []
        for p in progress_list:
            if p.weak_concepts:
                all_weak_concepts.extend(p.weak_concepts)

        # 统计薄弱概念频率
        from collections import Counter
        weak_counter = Counter(all_weak_concepts)
        top_weak = [c for c, _ in weak_counter.most_common(5)]

        total_attempts = sum(p.total_attempts for p in progress_list)
        correct_attempts = sum(p.correct_attempts for p in progress_list)

        return {
            "has_progress": True,
            "mastery_score": round(avg_mastery, 3),
            "weak_concepts": top_weak,
            "confidence": round(sum(p.confidence for p in progress_list) / len(progress_list), 3),
            "total_attempts": total_attempts,
            "correct_rate": round(correct_attempts / total_attempts, 3) if total_attempts > 0 else 0,
            "chapters_studied": len(progress_list),
            "details": [
                {
                    "chapter_id": p.chapter_id,
                    "mastery_score": p.mastery_score,
                    "weak_concepts": p.weak_concepts or [],
                    "last_practiced": p.last_practiced_at.isoformat() if p.last_practiced_at else None
                }
                for p in progress_list
            ]
        }

    async def _update_progress(
        self,
        user_id: int,
        course_id: int,
        chapter_id: int,
        score: float,
        weak_concepts: List[str]
    ) -> Dict[str, Any]:
        """更新学习进度"""
        from models import LearningProgress

        progress = self.db.query(LearningProgress).filter(
            LearningProgress.user_id == user_id,
            LearningProgress.course_id == course_id,
            LearningProgress.chapter_id == chapter_id
        ).first()

        if not progress:
            progress = LearningProgress(
                user_id=user_id,
                course_id=course_id,
                chapter_id=chapter_id,
                mastery_score=0.0,
                weak_concepts=[],
                confidence=0.5,
                total_attempts=0,
                correct_attempts=0
            )
            self.db.add(progress)

        # 更新掌握度（指数移动平均）
        alpha = 0.3
        progress.mastery_score = alpha * score + (1 - alpha) * progress.mastery_score

        # 更新薄弱概念
        if weak_concepts:
            existing = progress.weak_concepts or []
            progress.weak_concepts = list(set(existing + weak_concepts))[:10]

        # 更新信心度
        if score > 0.8:
            progress.confidence = min(1.0, progress.confidence + 0.1)
        elif score < 0.5:
            progress.confidence = max(0.0, progress.confidence - 0.1)

        progress.total_attempts += 1
        if score >= 0.6:
            progress.correct_attempts += 1

        progress.last_practiced_at = datetime.now()

        self.db.commit()

        return {
            "updated": True,
            "mastery_score": progress.mastery_score,
            "weak_concepts": progress.weak_concepts,
            "confidence": progress.confidence
        }

    async def _analyze_weakness(
        self,
        user_id: int,
        course_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """分析薄弱知识点"""
        from models import LearningProgress, QuizAttempt
        from collections import Counter

        # 获取所有薄弱概念
        query = self.db.query(LearningProgress).filter(
            LearningProgress.user_id == user_id
        )
        if course_id:
            query = query.filter(LearningProgress.course_id == course_id)

        progress_list = query.all()

        all_weak = []
        low_mastery_chapters = []

        for p in progress_list:
            if p.weak_concepts:
                all_weak.extend(p.weak_concepts)
            if p.mastery_score < 0.6:
                low_mastery_chapters.append({
                    "chapter_id": p.chapter_id,
                    "mastery_score": p.mastery_score
                })

        # 统计薄弱概念
        weak_counter = Counter(all_weak)
        top_weak = [
            {"concept": c, "frequency": f}
            for c, f in weak_counter.most_common(10)
        ]

        # 生成建议
        suggestions = []
        if top_weak:
            suggestions.append(f"重点复习以下概念：{', '.join([w['concept'] for w in top_weak[:3]])}")
        if low_mastery_chapters:
            suggestions.append(f"有{len(low_mastery_chapters)}个章节掌握度较低，建议重新学习")

        return {
            "weak_concepts": top_weak,
            "low_mastery_chapters": low_mastery_chapters,
            "suggestions": suggestions,
            "overall_status": "需要加强" if len(top_weak) > 3 else "良好"
        }

    async def _get_learning_stats(
        self,
        user_id: int,
        days: int = 7
    ) -> Dict[str, Any]:
        """获取学习统计"""
        from models import ChatHistory, QuizAttempt, LearningProgress

        start_date = datetime.now() - timedelta(days=days)

        # 统计对话数
        chat_count = self.db.query(func.count(ChatHistory.id)).filter(
            ChatHistory.user_id == user_id,
            ChatHistory.create_time >= start_date
        ).scalar() or 0

        # 统计学习进度更新
        progress_updates = self.db.query(LearningProgress).filter(
            LearningProgress.user_id == user_id,
            LearningProgress.last_practiced_at >= start_date
        ).count()

        # 计算平均掌握度
        avg_mastery = self.db.query(func.avg(LearningProgress.mastery_score)).filter(
            LearningProgress.user_id == user_id
        ).scalar() or 0

        return {
            "period_days": days,
            "chat_count": chat_count,
            "practice_sessions": progress_updates,
            "average_mastery": round(float(avg_mastery), 3),
            "study_streak": self._calculate_streak(user_id),
            "summary": f"过去{days}天内进行了{chat_count}次对话，{progress_updates}次练习"
        }

    async def _get_recommendations(
        self,
        user_id: int,
        course_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """获取学习建议"""
        # 获取进度和薄弱点分析
        progress = await self._get_learning_progress(user_id, course_id)
        weakness = await self._analyze_weakness(user_id, course_id)

        recommendations = []

        # 基于掌握度推荐
        mastery = progress.get("mastery_score", 0)
        if mastery < 0.4:
            recommendations.append({
                "type": "review",
                "priority": "high",
                "message": "建议从基础概念开始复习，打好基础"
            })
        elif mastery < 0.7:
            recommendations.append({
                "type": "practice",
                "priority": "medium",
                "message": "建议多做练习题巩固知识"
            })
        else:
            recommendations.append({
                "type": "advance",
                "priority": "low",
                "message": "掌握良好，可以尝试更高难度的内容"
            })

        # 基于薄弱点推荐
        weak_concepts = weakness.get("weak_concepts", [])
        if weak_concepts:
            recommendations.append({
                "type": "focus",
                "priority": "high",
                "message": f"重点关注：{', '.join([w['concept'] for w in weak_concepts[:3]])}"
            })

        return {
            "recommendations": recommendations,
            "next_action": recommendations[0] if recommendations else None
        }

    def _calculate_streak(self, user_id: int) -> int:
        """计算连续学习天数"""
        from models import LearningProgress

        progress_list = self.db.query(LearningProgress).filter(
            LearningProgress.user_id == user_id,
            LearningProgress.last_practiced_at.isnot(None)
        ).order_by(LearningProgress.last_practiced_at.desc()).all()

        if not progress_list:
            return 0

        streak = 0
        current_date = datetime.now().date()

        practice_dates = set()
        for p in progress_list:
            if p.last_practiced_at:
                practice_dates.add(p.last_practiced_at.date())

        while current_date in practice_dates or (current_date - timedelta(days=1)) in practice_dates:
            if current_date in practice_dates:
                streak += 1
            current_date -= timedelta(days=1)
            if streak > 365:  # 防止无限循环
                break

        return streak


def get_profile_agent(db: Session) -> LearningProfileAgent:
    """获取学情分析Agent实例"""
    return LearningProfileAgent(db)
