"""
Quiz Agent - 出题专家
负责题目生成、难度调整、答案批改等
"""
import logging
import time
import json
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from .base_agent import BaseAgent, AgentType, AgentTool, AgentResponse

logger = logging.getLogger(__name__)


class QuizAgent(BaseAgent):
    """
    出题Agent - 负责题目生成和批改

    工具集:
    1. generate_questions: 生成题目
    2. adjust_difficulty: 根据学习画像调整难度
    3. grade_answer: 批改答案
    """

    def __init__(self, db: Session):
        """
        初始化出题Agent

        Args:
            db: 数据库Session
        """
        self.db = db
        super().__init__(
            agent_type=AgentType.QUIZ,
            name="出题专家",
            description="负责生成各类题目、调整难度、批改答案，支持选择题、填空题、简答题等"
        )

    def _init_tools(self):
        """初始化工具列表"""
        self.tools = [
            AgentTool(
                name="generate_questions",
                description="根据知识点生成题目",
                parameters={
                    "knowledge_points": "知识点列表",
                    "difficulty": "难度: easy/medium/hard/progressive",
                    "count": "题目数量",
                    "question_types": "题型列表: choice/fill_blank/short_answer"
                },
                required_params=["knowledge_points"]
            ),
            AgentTool(
                name="grade_answer",
                description="批改学生答案",
                parameters={
                    "question": "题目内容",
                    "correct_answer": "标准答案",
                    "student_answer": "学生答案",
                    "question_type": "题型"
                },
                required_params=["question", "correct_answer", "student_answer"]
            ),
            AgentTool(
                name="get_questions_from_bank",
                description="从题库中获取题目",
                parameters={
                    "chapter_id": "章节ID",
                    "difficulty": "难度",
                    "count": "数量"
                },
                required_params=["chapter_id"]
            )
        ]

    async def execute(self, task: Dict[str, Any], context: Dict[str, Any]) -> AgentResponse:
        """
        执行出题任务

        Args:
            task: 任务描述
            context: 上下文信息

        Returns:
            AgentResponse: 执行结果
        """
        start_time = time.time()
        trace_id = context.get("trace_id", "")

        try:
            action = task.get("action", "generate")
            logger.info(f"[{trace_id}] QuizAgent executing: {action}")

            if action == "generate":
                result = await self._generate_questions(
                    knowledge_points=task.get("knowledge_points", []),
                    difficulty=task.get("difficulty", "medium"),
                    count=task.get("count", 5),
                    question_types=task.get("question_types", ["choice"]),
                    chapter_id=context.get("chapter_id"),
                    user_id=context.get("user_id")
                )
            elif action == "grade":
                result = await self._grade_answer(
                    question=task.get("question", {}),
                    student_answer=task.get("student_answer", "")
                )
            elif action == "grade_batch":
                result = await self._grade_batch(
                    questions=task.get("questions", []),
                    answers=task.get("answers", [])
                )
            elif action == "from_bank":
                result = await self._get_from_bank(
                    chapter_id=context.get("chapter_id"),
                    difficulty=task.get("difficulty", "medium"),
                    count=task.get("count", 5)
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
            logger.error(f"[{trace_id}] QuizAgent error: {e}")
            return AgentResponse(
                success=False,
                error=str(e),
                execution_time_ms=(time.time() - start_time) * 1000,
                trace_id=trace_id
            )

    async def _generate_questions(
        self,
        knowledge_points: List[str],
        difficulty: str = "medium",
        count: int = 5,
        question_types: List[str] = None,
        chapter_id: Optional[int] = None,
        user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """生成题目"""
        from services.ai_service import AIService, normalize_llm_output
        from models import Chapter, LearningProgress

        question_types = question_types or ["choice"]

        # 获取章节信息
        chapter_info = ""
        if chapter_id:
            chapter = self.db.query(Chapter).filter(Chapter.id == chapter_id).first()
            if chapter:
                chapter_info = f"章节: {chapter.title}\n内容概要: {chapter.content[:500] if chapter.content else ''}"

        # 获取用户薄弱点
        weak_concepts = []
        if user_id and chapter_id:
            progress = self.db.query(LearningProgress).filter(
                LearningProgress.user_id == user_id,
                LearningProgress.chapter_id == chapter_id
            ).first()
            if progress and progress.weak_concepts:
                weak_concepts = progress.weak_concepts

        # 构建难度分布
        if difficulty == "progressive":
            difficulties = self._get_progressive_difficulties(count)
        else:
            difficulties = [difficulty] * count

        # 构建提示词
        type_mapping = {
            "choice": "单选题",
            "multiple_choice": "多选题",
            "fill_blank": "填空题",
            "short_answer": "简答题"
        }
        types_str = "、".join([type_mapping.get(t, t) for t in question_types])

        prompt = f"""请生成{count}道题目，题型包括：{types_str}

{chapter_info}

知识点：{', '.join(knowledge_points) if knowledge_points else '根据章节内容自动选择'}

{"重点关注薄弱知识点：" + ', '.join(weak_concepts) if weak_concepts else ''}

难度分布：{difficulties}

请按以下JSON格式输出（确保是有效的JSON数组）：
[
  {{
    "question": "题目内容",
    "type": "choice|multiple_choice|fill_blank|short_answer",
    "options": ["A. 选项1", "B. 选项2", "C. 选项3", "D. 选项4"],
    "answer": "正确答案",
    "explanation": "答案解析",
    "difficulty": "easy|medium|hard",
    "concept": "考察的知识点"
  }}
]

注意：
1. 选择题必须有options字段
2. 填空题answer用___表示空位
3. 简答题answer为参考答案要点
4. 每道题都要有详细的explanation"""

        ai_service = AIService()
        response, _ = ai_service.chat(prompt)
        response = normalize_llm_output(response)

        # 解析JSON
        try:
            response_clean = self._clean_json_response(response)
            questions = json.loads(response_clean)
            return {"questions": questions, "count": len(questions)}
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse questions JSON: {e}")
            return {"questions": [], "error": "题目生成格式错误", "raw": response}

    async def _grade_answer(
        self,
        question: Dict[str, Any],
        student_answer: str
    ) -> Dict[str, Any]:
        """批改单个答案"""
        from services.ai_service import AIService, normalize_llm_output

        q_type = question.get("type", "short_answer")
        correct_answer = question.get("answer", "")
        q_text = question.get("question", "")

        # 客观题：规则判断
        if q_type in ["choice", "single_choice"]:
            # 提取选项字母
            student_letter = student_answer.strip().upper()[:1]
            correct_letter = correct_answer.strip().upper()[:1]
            is_correct = student_letter == correct_letter
            score = 10 if is_correct else 0
            feedback = question.get("explanation", "") if not is_correct else "回答正确！"

            return {
                "is_correct": is_correct,
                "score": score,
                "max_score": 10,
                "feedback": feedback,
                "correct_answer": correct_answer
            }

        elif q_type == "multiple_choice":
            # 多选题
            student_set = set(student_answer.strip().upper().replace(" ", ""))
            correct_set = set(correct_answer.strip().upper().replace(" ", ""))
            is_correct = student_set == correct_set
            # 部分正确给部分分
            if is_correct:
                score = 10
            elif student_set.issubset(correct_set):
                score = int(10 * len(student_set) / len(correct_set))
            else:
                score = 0

            return {
                "is_correct": is_correct,
                "score": score,
                "max_score": 10,
                "feedback": question.get("explanation", ""),
                "correct_answer": correct_answer
            }

        else:
            # 主观题：LLM批改
            prompt = f"""请批改以下答案（满分10分）：

题目：{q_text}
参考答案：{correct_answer}
学生答案：{student_answer}

评分标准：
- 正确性 (0-6分)
- 完整性 (0-2分)
- 表达清晰度 (0-2分)

请用JSON格式输出：
{{
  "score": 0-10的整数,
  "is_correct": true/false,
  "feedback": "详细的批改反馈"
}}"""

            ai_service = AIService()
            response, _ = ai_service.chat(prompt)
            response = normalize_llm_output(response)

            try:
                result = json.loads(self._clean_json_response(response))
                return {
                    "is_correct": result.get("is_correct", False),
                    "score": result.get("score", 0),
                    "max_score": 10,
                    "feedback": result.get("feedback", ""),
                    "correct_answer": correct_answer
                }
            except:
                return {
                    "is_correct": False,
                    "score": 5,
                    "max_score": 10,
                    "feedback": "自动批改失败，请人工复核",
                    "correct_answer": correct_answer
                }

    async def _grade_batch(
        self,
        questions: List[Dict[str, Any]],
        answers: List[str]
    ) -> Dict[str, Any]:
        """批量批改答案"""
        results = []
        total_score = 0
        max_score = 0
        weak_concepts = []

        for i, (question, answer) in enumerate(zip(questions, answers)):
            result = await self._grade_answer(question, answer)
            result["question_index"] = i
            results.append(result)

            total_score += result.get("score", 0)
            max_score += result.get("max_score", 10)

            if not result.get("is_correct", False):
                concept = question.get("concept", "")
                if concept:
                    weak_concepts.append(concept)

        return {
            "results": results,
            "total_score": total_score,
            "max_score": max_score,
            "accuracy": total_score / max_score if max_score > 0 else 0,
            "weak_concepts": list(set(weak_concepts))
        }

    async def _get_from_bank(
        self,
        chapter_id: int,
        difficulty: str = "medium",
        count: int = 5
    ) -> Dict[str, Any]:
        """从题库获取题目"""
        from models import QuestionBank

        query = self.db.query(QuestionBank).filter(
            QuestionBank.chapter_id == chapter_id
        )

        if difficulty != "all":
            query = query.filter(QuestionBank.difficulty == difficulty)

        questions = query.limit(count).all()

        return {
            "questions": [
                {
                    "id": q.id,
                    "question": q.question,
                    "type": q.question_type,
                    "options": json.loads(q.options) if q.options else [],
                    "answer": q.answer,
                    "explanation": q.explanation,
                    "difficulty": q.difficulty
                }
                for q in questions
            ],
            "count": len(questions)
        }

    def _get_progressive_difficulties(self, count: int) -> List[str]:
        """生成递进难度分布"""
        if count <= 2:
            return ["easy"] * count
        elif count <= 4:
            return ["easy", "easy", "medium", "medium"][:count]
        else:
            # 2 easy, 2 medium, rest hard
            easy_count = 2
            medium_count = 2
            hard_count = count - easy_count - medium_count
            return ["easy"] * easy_count + ["medium"] * medium_count + ["hard"] * hard_count

    def _clean_json_response(self, content: str) -> str:
        """清理JSON响应"""
        content = content.strip()
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
        return content.strip()


def get_quiz_agent(db: Session) -> QuizAgent:
    """获取出题Agent实例"""
    return QuizAgent(db)
