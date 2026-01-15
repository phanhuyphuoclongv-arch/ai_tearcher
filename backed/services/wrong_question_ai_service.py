"""
错题本AI增强服务
提供：AI生成相似题目、复习计划生成、薄弱知识点分析、苏格拉底式引导
"""
import json
import logging
import uuid
from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from datetime import datetime, timedelta
from collections import defaultdict

from services.ai_service import AIService, normalize_llm_output
from models import WrongQuestionBook, QuestionBank

logger = logging.getLogger(__name__)


class WrongQuestionAIService:
    """错题本AI增强服务"""

    def __init__(self, db: Session):
        self.db = db
        self.ai_service = AIService()

    async def generate_similar_questions(
        self,
        question_text: str,
        question_type: str,
        answer: str,
        explanation: str = "",
        count: int = 3,
        difficulty: str = "same",
        variation: str = "medium"
    ) -> Dict[str, Any]:
        """
        生成相似题目

        Args:
            question_text: 原题目
            question_type: 题目类型 (choice/fill_blank/short_answer)
            answer: 正确答案
            explanation: 解析
            count: 生成数量
            difficulty: same/easier/harder
            variation: low/medium/high (变化程度)

        Returns:
            {similar_questions, original_question_id, batch_id}
        """
        difficulty_instructions = {
            "same": "保持与原题相同的难度",
            "easier": "降低难度，简化概念，减少条件",
            "harder": "提高难度，增加条件，需要更深入的理解"
        }

        variation_instructions = {
            "low": "只改变数值和具体例子，保持题目结构不变",
            "medium": "改变表述方式和部分条件，保持核心知识点不变",
            "high": "大幅改变题目形式，但考察相同的知识点"
        }

        diff_inst = difficulty_instructions.get(difficulty, "保持相同难度")
        var_inst = variation_instructions.get(variation, "中等变化")

        # 根据题目类型调整输出格式
        if question_type in ["single_choice", "multiple_choice", "choice"]:
            format_hint = '"options": ["A. xxx", "B. xxx", "C. xxx", "D. xxx"],'
        else:
            format_hint = ""

        prompt = f"""请根据以下原题生成{count}道相似题目。

原题：{question_text}
题型：{question_type}
答案：{answer}
解析：{explanation}

要求：
1. {diff_inst}
2. {var_inst}
3. 保持知识点不变
4. 每道题都要有完整的答案和解析

请用JSON格式输出：
{{
    "similar_questions": [
        {{
            "question": "新生成的题目...",
            "question_type": "{question_type}",
            {format_hint}
            "answer": "正确答案",
            "explanation": "解析...",
            "knowledge_points": ["知识点1", "知识点2"]
        }}
    ]
}}"""

        batch_id = f"sim_q_{datetime.now().strftime('%Y%m%d')}_{uuid.uuid4().hex[:6]}"

        try:
            response, _ = self.ai_service.chat(prompt)
            response = normalize_llm_output(response)
            result = json.loads(self._clean_json(response))
            result["batch_id"] = batch_id
            return result
        except Exception as e:
            logger.error(f"生成相似题目失败: {e}")
            return {
                "similar_questions": [],
                "batch_id": batch_id
            }

    async def generate_review_plan(
        self,
        user_id: int,
        plan_type: str = "ebbinghaus",
        days: int = 7,
        daily_time: int = 30
    ) -> Dict[str, Any]:
        """
        生成复习计划

        Args:
            user_id: 用户ID
            plan_type: ebbinghaus(艾宾浩斯)/custom/intensive(强化)
            days: 计划天数
            daily_time: 每日复习时间(分钟)

        Returns:
            {plan_id, plan_name, schedule, statistics}
        """
        # 获取用户的错题
        wrong_questions = self.db.query(WrongQuestionBook).filter(
            WrongQuestionBook.user_id == user_id,
            WrongQuestionBook.is_mastered == 0
        ).order_by(
            WrongQuestionBook.wrong_count.desc(),
            WrongQuestionBook.update_time.desc()
        ).all()

        if not wrong_questions:
            return {
                "plan_id": None,
                "plan_name": "无错题",
                "schedule": [],
                "statistics": {"total_questions": 0, "total_days": 0, "avg_mastery": 1.0}
            }

        plan_id = f"plan_{datetime.now().strftime('%Y%m%d')}_{uuid.uuid4().hex[:6]}"
        plan_name = f"错题复习计划（{days}天）"

        # 艾宾浩斯遗忘曲线复习间隔
        ebbinghaus_intervals = [0, 1, 3, 6, 14]  # 第1天、第2天、第4天、第7天、第15天

        # 根据计划类型生成日程
        schedule = []
        today = datetime.now().date()

        # 按错误次数和时间排序，优先复习高频错题
        question_ids = [wq.id for wq in wrong_questions]
        total_questions = len(question_ids)

        # 计算每天复习的题目数量
        questions_per_day = max(3, total_questions // days + 1)
        estimated_time_per_question = daily_time // questions_per_day

        if plan_type == "ebbinghaus":
            # 艾宾浩斯复习计划
            for day in range(days):
                day_date = today + timedelta(days=day)
                day_questions = []
                focus = ""

                if day == 0:
                    # 第一天：所有新错题
                    day_questions = question_ids[:questions_per_day]
                    focus = "首次复习"
                elif day == 1:
                    # 第二天：复习第一天的 + 新题
                    day_questions = question_ids[:questions_per_day]
                    focus = "24小时巩固"
                elif day == 3:
                    # 第四天
                    start_idx = min(questions_per_day, total_questions)
                    day_questions = question_ids[:start_idx]
                    focus = "3天后复习"
                elif day == 6:
                    # 第七天
                    day_questions = question_ids[:questions_per_day]
                    focus = "一周复习"
                else:
                    # 其他天：轮换复习
                    start_idx = (day * questions_per_day) % total_questions
                    end_idx = min(start_idx + questions_per_day, total_questions)
                    day_questions = question_ids[start_idx:end_idx]
                    focus = "巩固复习"

                if day_questions:
                    schedule.append({
                        "day": day + 1,
                        "date": day_date.isoformat(),
                        "questions": day_questions,
                        "focus": focus,
                        "estimated_time": len(day_questions) * estimated_time_per_question,
                        "completed": False
                    })

        elif plan_type == "intensive":
            # 强化复习：每天复习更多题目
            questions_per_day = max(5, total_questions // days + 2)
            for day in range(days):
                day_date = today + timedelta(days=day)
                start_idx = (day * questions_per_day) % total_questions
                end_idx = min(start_idx + questions_per_day, total_questions)
                day_questions = question_ids[start_idx:end_idx]

                # 高频错题每天都复习
                high_freq = [wq.id for wq in wrong_questions if wq.wrong_count >= 3][:3]
                day_questions = list(set(day_questions + high_freq))

                schedule.append({
                    "day": day + 1,
                    "date": day_date.isoformat(),
                    "questions": day_questions,
                    "focus": "强化训练",
                    "estimated_time": len(day_questions) * estimated_time_per_question,
                    "completed": False
                })
        else:
            # 自定义/默认计划
            for day in range(days):
                day_date = today + timedelta(days=day)
                start_idx = (day * questions_per_day) % total_questions
                end_idx = min(start_idx + questions_per_day, total_questions)
                day_questions = question_ids[start_idx:end_idx]

                schedule.append({
                    "day": day + 1,
                    "date": day_date.isoformat(),
                    "questions": day_questions,
                    "focus": "日常复习",
                    "estimated_time": len(day_questions) * estimated_time_per_question,
                    "completed": False
                })

        # 计算统计信息
        mastered_count = self.db.query(WrongQuestionBook).filter(
            WrongQuestionBook.user_id == user_id,
            WrongQuestionBook.is_mastered == 1
        ).count()

        total_count = mastered_count + total_questions
        avg_mastery = mastered_count / total_count if total_count > 0 else 0

        return {
            "plan_id": plan_id,
            "plan_name": plan_name,
            "schedule": schedule,
            "statistics": {
                "total_questions": total_questions,
                "total_days": days,
                "avg_mastery": round(avg_mastery, 2)
            }
        }

    async def analyze_weakness(
        self,
        user_id: int,
        course_id: Optional[int] = None,
        time_range: int = 30
    ) -> Dict[str, Any]:
        """
        分析薄弱知识点

        Args:
            user_id: 用户ID
            course_id: 课程ID（可选）
            time_range: 时间范围（天）

        Returns:
            {weakness_report, learning_path}
        """
        # 计算时间范围
        start_date = datetime.now() - timedelta(days=time_range)

        # 查询错题
        query = self.db.query(WrongQuestionBook).filter(
            WrongQuestionBook.user_id == user_id,
            WrongQuestionBook.create_time >= start_date
        )

        wrong_questions = query.all()

        if not wrong_questions:
            return {
                "weakness_report": {
                    "summary": "在过去30天内没有错题记录",
                    "knowledge_points": [],
                    "visualization": {"type": "radar", "data": {}}
                },
                "learning_path": []
            }

        # 获取题目详情并按知识点聚合
        knowledge_stats = defaultdict(lambda: {
            "wrong_count": 0,
            "total_count": 0,
            "wrong_question_ids": []
        })

        for wq in wrong_questions:
            question = self.db.query(QuestionBank).filter(
                QuestionBank.id == wq.question_id
            ).first()

            if question:
                # 假设题目有knowledge_point字段，如果没有则使用默认值
                kp = getattr(question, 'knowledge_point', None) or "未分类"
                knowledge_stats[kp]["wrong_count"] += wq.wrong_count
                knowledge_stats[kp]["total_count"] += wq.wrong_count + (1 if wq.is_mastered else 0)
                knowledge_stats[kp]["wrong_question_ids"].append(wq.id)

        # 计算掌握率和严重程度
        knowledge_points = []
        for point, stats in knowledge_stats.items():
            mastery_rate = 1 - (stats["wrong_count"] / max(stats["total_count"], 1))

            if mastery_rate < 0.3:
                severity = "high"
            elif mastery_rate < 0.6:
                severity = "medium"
            else:
                severity = "low"

            knowledge_points.append({
                "point": point,
                "wrong_count": stats["wrong_count"],
                "total_count": stats["total_count"],
                "mastery_rate": round(mastery_rate, 2),
                "severity": severity,
                "related_wrong_questions": stats["wrong_question_ids"][:5],
                "suggested_actions": self._get_suggested_actions(point, severity)
            })

        # 按严重程度排序
        severity_order = {"high": 0, "medium": 1, "low": 2}
        knowledge_points.sort(key=lambda x: (severity_order[x["severity"]], -x["wrong_count"]))

        # 生成雷达图数据
        radar_data = {
            "labels": [kp["point"] for kp in knowledge_points[:6]],
            "values": [kp["mastery_rate"] for kp in knowledge_points[:6]]
        }

        # 使用LLM生成学习路径建议
        learning_path = await self._generate_learning_path(knowledge_points)

        # 生成总结
        high_severity = [kp for kp in knowledge_points if kp["severity"] == "high"]
        summary = f"在过去{time_range}天内，你在以下知识点较为薄弱：" + \
                  "、".join([kp["point"] for kp in high_severity[:3]]) if high_severity else \
                  "你的学习状态良好，继续保持！"

        return {
            "weakness_report": {
                "summary": summary,
                "knowledge_points": knowledge_points,
                "visualization": {
                    "type": "radar",
                    "data": radar_data
                }
            },
            "learning_path": learning_path
        }

    def _get_suggested_actions(self, knowledge_point: str, severity: str) -> List[str]:
        """根据知识点和严重程度生成建议"""
        base_actions = [
            f"复习{knowledge_point}相关教材内容",
            f"观看{knowledge_point}相关视频讲解"
        ]

        if severity == "high":
            return base_actions + [
                f"练习10道{knowledge_point}类似题目",
                "寻求老师或同学帮助"
            ]
        elif severity == "medium":
            return base_actions + [f"练习5道{knowledge_point}类似题目"]
        else:
            return [f"定期复习{knowledge_point}巩固记忆"]

    async def _generate_learning_path(self, knowledge_points: List[Dict]) -> List[str]:
        """使用LLM生成学习路径"""
        if not knowledge_points:
            return []

        weak_points = [kp["point"] for kp in knowledge_points if kp["severity"] in ["high", "medium"]]

        if not weak_points:
            return ["继续保持当前学习节奏"]

        prompt = f"""根据以下薄弱知识点，生成一个学习路径建议。

薄弱知识点：{', '.join(weak_points[:5])}

请按照知识依赖关系，生成3-5步学习路径，每步一句话。
直接输出列表，不需要JSON格式。"""

        try:
            response, _ = self.ai_service.chat(prompt)
            response = normalize_llm_output(response)
            # 解析响应为列表
            lines = [line.strip() for line in response.split('\n') if line.strip()]
            # 清理编号
            path = []
            for line in lines:
                if line[0].isdigit() and '.' in line:
                    line = line.split('.', 1)[1].strip()
                path.append(line)
            return path[:5]
        except Exception as e:
            logger.error(f"生成学习路径失败: {e}")
            return [f"1. 先学习{weak_points[0]}的基础概念"]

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


def get_wrong_question_ai_service(db: Session) -> WrongQuestionAIService:
    """获取错题本AI服务实例"""
    return WrongQuestionAIService(db)
