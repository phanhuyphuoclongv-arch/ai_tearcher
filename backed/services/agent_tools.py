"""
Agent Tools - 封装Agent可调用的工具函数
Tools for Agent: search_kb, generate_questions, grade_answers, etc.
"""
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from models import Course, Chapter, QuestionBank, LearningProgress, QuizAttempt
from services.enhanced_rag_service import get_enhanced_rag_service
from services.ai_service import AIService
import json
import time
from datetime import datetime


class AgentTools:
    """Agent工具集"""

    def __init__(self, db: Session, ai_service: AIService):
        self.db = db
        self.ai_service = ai_service

    async def search_kb(
        self,
        query: str,
        course_id: Optional[int] = None,
        chapter_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """搜索知识库"""
        rag_service = get_enhanced_rag_service(self.db)
        result = await rag_service.query(query, course_id=course_id, use_rerank=True, top_k=5)

        return {
            "answer": result.answer,
            "citations": [
                {
                    "doc_id": c.doc_id,
                    "source": c.source,
                    "page": c.page,
                    "snippet": c.snippet,
                    "score": c.score
                }
                for c in result.citations
            ],
            "trace": result.trace
        }

    def get_course_outline(self, course_id: int) -> Dict[str, Any]:
        """获取课程大纲"""
        course = self.db.query(Course).filter(Course.id == course_id).first()
        if not course:
            return {"error": "Course not found"}

        chapters = self.db.query(Chapter).filter(
            Chapter.course_id == course_id
        ).order_by(Chapter.sort_order).all()

        return {
            "course_id": course.id,
            "title": course.title,
            "description": course.description,
            "chapters": [
                {
                    "id": ch.id,
                    "title": ch.title,
                    "content_preview": ch.content[:200] if ch.content else "",
                    "sort_order": ch.sort_order
                }
                for ch in chapters
            ]
        }

    async def generate_questions(
        self,
        chapter_id: int,
        difficulty: str = "medium",
        count: int = 5,
        user_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """生成题目（难度递进）"""
        # 获取章节信息
        chapter = self.db.query(Chapter).filter(Chapter.id == chapter_id).first()
        if not chapter:
            return []

        # 获取用户薄弱点
        weak_concepts = []
        if user_id:
            progress = self.db.query(LearningProgress).filter(
                LearningProgress.user_id == user_id,
                LearningProgress.chapter_id == chapter_id
            ).first()
            if progress and progress.weak_concepts:
                weak_concepts = progress.weak_concepts

        # 构建生成prompt
        difficulty_levels = ["easy", "medium", "hard"]
        if difficulty == "progressive":
            # 难度递进：2 easy, 2 medium, 1 hard
            difficulties = ["easy", "easy", "medium", "medium", "hard"][:count]
        else:
            difficulties = [difficulty] * count

        prompt = f"""Generate {count} questions for the following chapter with progressive difficulty.

Chapter: {chapter.title}
Content: {chapter.content[:500]}...

{"Focus on weak concepts: " + ", ".join(weak_concepts) if weak_concepts else ""}

Generate questions with these difficulties in order: {difficulties}

Output JSON array:
[
  {{
    "question": "question text",
    "type": "single_choice|multiple_choice|short_answer",
    "options": ["A", "B", "C", "D"] (if choice type),
    "answer": "correct answer",
    "explanation": "why this is correct",
    "difficulty": "easy|medium|hard",
    "concept": "main concept tested"
  }},
  ...
]"""

        try:
            from services.ai_service import normalize_llm_output
            response, _ = self.ai_service.chat(prompt)
            # Normalize LLM output to ensure it's a string
            response = normalize_llm_output(response)
            # 解析JSON
            response_clean = response.strip()
            if response_clean.startswith('```json'):
                response_clean = response_clean[7:]
            if response_clean.startswith('```'):
                response_clean = response_clean[3:]
            if response_clean.endswith('```'):
                response_clean = response_clean[:-3]

            questions = json.loads(response_clean.strip())
            return questions
        except Exception as e:
            # 降级：从题库抽题
            return self._fallback_get_questions(chapter_id, count, difficulties)

    def _fallback_get_questions(
        self,
        chapter_id: int,
        count: int,
        difficulties: List[str]
    ) -> List[Dict[str, Any]]:
        """降级方案：从题库抽题"""
        questions = []
        for diff in difficulties[:count]:
            q = self.db.query(QuestionBank).filter(
                QuestionBank.chapter_id == chapter_id,
                QuestionBank.difficulty == diff
            ).first()

            if q:
                questions.append({
                    "question_id": q.id,
                    "question": q.question,
                    "type": q.question_type,
                    "options": json.loads(q.options) if q.options else [],
                    "answer": q.answer,
                    "explanation": q.explanation,
                    "difficulty": q.difficulty
                })

        return questions

    async def grade_answers(
        self,
        questions: List[Dict[str, Any]],
        user_answers: List[str]
    ) -> Dict[str, Any]:
        """批改答案"""
        results = []
        total_score = 0
        max_score = 0
        weak_concepts = []

        for i, (question, user_answer) in enumerate(zip(questions, user_answers)):
            q_type = question.get("type", "short_answer")
            correct_answer = question.get("answer", "")
            max_score += 10

            if q_type in ["single_choice", "multiple_choice"]:
                # 客观题：规则判断
                is_correct = user_answer.strip().lower() == correct_answer.strip().lower()
                score = 10 if is_correct else 0
                feedback = question.get("explanation", "")

            else:
                # 主观题：LLM批改
                grading_result = await self._grade_subjective(
                    question["question"],
                    correct_answer,
                    user_answer,
                    question.get("explanation", "")
                )
                is_correct = grading_result["score"] >= 6
                score = grading_result["score"]
                feedback = grading_result["feedback"]

            total_score += score

            results.append({
                "question_index": i,
                "is_correct": is_correct,
                "score": score,
                "feedback": feedback,
                "correct_answer": correct_answer
            })

            # 记录薄弱概念
            if not is_correct and "concept" in question:
                weak_concepts.append(question["concept"])

        return {
            "results": results,
            "total_score": total_score,
            "max_score": max_score,
            "accuracy": total_score / max_score if max_score > 0 else 0,
            "weak_concepts": list(set(weak_concepts))
        }

    async def _grade_subjective(
        self,
        question: str,
        correct_answer: str,
        user_answer: str,
        explanation: str
    ) -> Dict[str, Any]:
        """LLM批改主观题"""
        prompt = f"""Grade the following answer (0-10 points).

Question: {question}
Reference Answer: {correct_answer}
Student Answer: {user_answer}

Grading criteria:
- Correctness (0-6 points)
- Completeness (0-2 points)
- Clarity (0-2 points)

Output JSON:
{{
  "score": 0-10,
  "feedback": "detailed feedback"
}}"""

        try:
            from services.ai_service import normalize_llm_output
            response, _ = self.ai_service.chat(prompt)
            # Normalize LLM output to ensure it's a string
            response = normalize_llm_output(response)
            result = json.loads(response.strip())
            return result
        except:
            # 降级：简单匹配
            score = 5 if correct_answer.lower() in user_answer.lower() else 2
            return {
                "score": score,
                "feedback": explanation
            }

    def update_progress(
        self,
        user_id: int,
        course_id: int,
        chapter_id: int,
        grading_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """更新学习进度"""
        # 查找或创建进度记录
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
                total_attempts=0,
                correct_attempts=0
            )
            self.db.add(progress)

        # 更新统计
        accuracy = grading_result["accuracy"]
        progress.total_attempts += len(grading_result["results"])
        progress.correct_attempts += sum(1 for r in grading_result["results"] if r["is_correct"])

        # 更新掌握度（指数移动平均）
        alpha = 0.3
        progress.mastery_score = alpha * accuracy + (1 - alpha) * progress.mastery_score

        # 更新薄弱概念
        new_weak = grading_result.get("weak_concepts", [])
        if new_weak:
            existing_weak = progress.weak_concepts or []
            progress.weak_concepts = list(set(existing_weak + new_weak))[:10]  # 最多保留10个

        # 更新信心度
        if accuracy > 0.8:
            progress.confidence = min(1.0, progress.confidence + 0.1)
        elif accuracy < 0.5:
            progress.confidence = max(0.0, progress.confidence - 0.1)

        progress.last_practiced_at = datetime.now()

        self.db.commit()

        return {
            "mastery_score": progress.mastery_score,
            "weak_concepts": progress.weak_concepts,
            "confidence": progress.confidence,
            "total_attempts": progress.total_attempts,
            "correct_rate": progress.correct_attempts / progress.total_attempts if progress.total_attempts > 0 else 0
        }

    async def recommend_next_steps(
        self,
        user_id: int,
        course_id: int,
        current_chapter_id: int
    ) -> Dict[str, Any]:
        """推荐下一步学习路径"""
        # 获取当前章节进度
        progress = self.db.query(LearningProgress).filter(
            LearningProgress.user_id == user_id,
            LearningProgress.chapter_id == current_chapter_id
        ).first()

        if not progress:
            return {"recommendation": "继续练习当前章节"}

        # 基于掌握度推荐
        if progress.mastery_score < 0.6:
            return {
                "recommendation": "继续巩固当前章节",
                "reason": f"当前掌握度 {progress.mastery_score:.1%}，建议达到60%以上再进入下一章节",
                "weak_concepts": progress.weak_concepts,
                "suggested_action": "review_weak_concepts"
            }
        elif progress.mastery_score < 0.8:
            return {
                "recommendation": "可以尝试更难的题目",
                "reason": f"当前掌握度 {progress.mastery_score:.1%}，可以挑战难题巩固",
                "suggested_action": "practice_hard"
            }
        else:
            # 查找下一章节
            next_chapter = self.db.query(Chapter).filter(
                Chapter.course_id == course_id,
                Chapter.sort_order > self.db.query(Chapter.sort_order).filter(
                    Chapter.id == current_chapter_id
                ).scalar()
            ).order_by(Chapter.sort_order).first()

            if next_chapter:
                return {
                    "recommendation": f"进入下一章节：{next_chapter.title}",
                    "reason": f"当前掌握度 {progress.mastery_score:.1%}，已经很好地掌握了本章内容",
                    "next_chapter_id": next_chapter.id,
                    "suggested_action": "next_chapter"
                }
            else:
                return {
                    "recommendation": "恭喜完成本课程！",
                    "reason": "已完成所有章节学习",
                    "suggested_action": "course_completed"
                }


# 全局实例
def get_agent_tools(db: Session) -> AgentTools:
    """获取Agent工具实例"""
    from services.ai_service import ai_service
    return AgentTools(db, ai_service)
