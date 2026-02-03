"""
多Agent并行教学服务
实现设计文档中的并行教学系统架构
"""
import asyncio
import time
import json
import re
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass, field
from enum import Enum

from services.ai_service import AIService
from services.enhanced_rag_service import get_enhanced_rag_service
from sqlalchemy.orm import Session


class IntentType(str, Enum):
    """意图类型"""
    KNOWLEDGE_ONLY = "knowledge_only"      # 仅知识讲解
    PRACTICE_ONLY = "practice_only"        # 仅练习题
    COMPREHENSIVE = "comprehensive"         # 知识+练习


@dataclass
class Intent:
    """用户意图"""
    topic: str
    need_knowledge: bool = True
    need_practice: bool = True
    intent_type: IntentType = IntentType.COMPREHENSIVE
    difficulty: str = "medium"  # easy, medium, hard
    question_count: int = 3


@dataclass
class KnowledgeResult:
    """知识Agent输出"""
    content: str = ""
    sources: List[Dict[str, str]] = field(default_factory=list)
    confidence: float = 0.0
    error: Optional[str] = None


@dataclass
class QuizResult:
    """出题Agent输出"""
    questions: List[Dict[str, Any]] = field(default_factory=list)
    difficulty_distribution: Dict[str, int] = field(default_factory=dict)
    error: Optional[str] = None


@dataclass
class TutorResult:
    """教学整合输出"""
    teaching_text: str = ""
    left_panel: Dict[str, Any] = field(default_factory=dict)
    right_panel: Dict[str, Any] = field(default_factory=dict)
    execution_time_ms: float = 0.0
    agents_used: List[str] = field(default_factory=list)


@dataclass
class ParallelGenerateResult:
    """并行生成结果（不含Tutor整合）"""
    topic: str = ""
    left_panel: Dict[str, Any] = field(default_factory=dict)
    right_panel: Dict[str, Any] = field(default_factory=dict)
    execution_time_ms: float = 0.0
    agents_used: List[str] = field(default_factory=list)


class ParallelTutorService:
    """多Agent并行教学服务"""

    def __init__(self, db: Session):
        self.db = db
        self.ai_service = AIService()
        self.rag_service = get_enhanced_rag_service(db)
        self.timeout = 90  # 超时时间（秒），增加到90秒以适应RAG检索+AI生成

    async def orchestrate(
        self,
        user_input: str,
        course_id: Optional[int] = None,
        difficulty: str = "medium",
        question_count: int = 3
    ) -> TutorResult:
        """
        编排器主流程（旧版，保留兼容）
        1. 解析用户意图
        2. 并行调用Knowledge Agent和Quiz Agent
        3. 调用Tutor Agent整合结果
        """
        start_time = time.time()
        agents_used = []

        # 1. 意图解析
        intent = await self._analyze_intent(user_input, difficulty, question_count)

        # 2. 准备并行任务
        tasks = []
        knowledge_task = None
        quiz_task = None

        if intent.need_knowledge:
            knowledge_task = self._call_knowledge_agent(intent.topic, course_id)
            tasks.append(knowledge_task)
            agents_used.append("KnowledgeAgent")

        if intent.need_practice:
            quiz_task = self._call_quiz_agent(
                intent.topic,
                intent.question_count,
                intent.difficulty
            )
            tasks.append(quiz_task)
            agents_used.append("QuizAgent")

        # 3. 并行执行（允许部分失败）
        knowledge_result = KnowledgeResult()
        quiz_result = QuizResult()

        if tasks:
            try:
                results = await asyncio.wait_for(
                    asyncio.gather(*tasks, return_exceptions=True),
                    timeout=self.timeout
                )

                # 解析结果
                result_idx = 0
                if intent.need_knowledge:
                    if isinstance(results[result_idx], Exception):
                        knowledge_result.error = str(results[result_idx])
                    else:
                        knowledge_result = results[result_idx]
                    result_idx += 1

                if intent.need_practice:
                    if isinstance(results[result_idx], Exception):
                        quiz_result.error = str(results[result_idx])
                    else:
                        quiz_result = results[result_idx]

            except asyncio.TimeoutError:
                knowledge_result.error = "请求超时"
                quiz_result.error = "请求超时"

        # 4. 调用Tutor Agent整合
        agents_used.append("TutorAgent")
        tutor_response = await self._call_tutor_agent(
            intent.topic,
            knowledge_result,
            quiz_result
        )

        execution_time = (time.time() - start_time) * 1000

        return TutorResult(
            teaching_text=tutor_response,
            left_panel={
                "type": "knowledge",
                "content": knowledge_result.content,
                "sources": knowledge_result.sources,
                "confidence": knowledge_result.confidence,
                "error": knowledge_result.error
            },
            right_panel={
                "type": "quiz",
                "questions": quiz_result.questions,
                "difficulty_distribution": quiz_result.difficulty_distribution,
                "error": quiz_result.error
            },
            execution_time_ms=execution_time,
            agents_used=agents_used
        )

    async def parallel_generate(
        self,
        user_input: str,
        course_id: Optional[int] = None,
        difficulty: str = "medium",
        question_count: int = 3
    ) -> ParallelGenerateResult:
        """
        并行生成知识和题目（不调用Tutor Agent）
        用于新的分步教学流程
        """
        start_time = time.time()
        agents_used = []

        # 1. 意图解析
        intent = await self._analyze_intent(user_input, difficulty, question_count)

        # 2. 准备并行任务
        tasks = []

        if intent.need_knowledge:
            tasks.append(self._call_knowledge_agent(intent.topic, course_id))
            agents_used.append("KnowledgeAgent")

        if intent.need_practice:
            tasks.append(self._call_quiz_agent(
                intent.topic,
                intent.question_count,
                intent.difficulty
            ))
            agents_used.append("QuizAgent")

        # 3. 并行执行
        knowledge_result = KnowledgeResult()
        quiz_result = QuizResult()

        if tasks:
            try:
                results = await asyncio.wait_for(
                    asyncio.gather(*tasks, return_exceptions=True),
                    timeout=self.timeout
                )

                result_idx = 0
                if intent.need_knowledge:
                    if isinstance(results[result_idx], Exception):
                        knowledge_result.error = str(results[result_idx])
                    else:
                        knowledge_result = results[result_idx]
                    result_idx += 1

                if intent.need_practice:
                    if isinstance(results[result_idx], Exception):
                        quiz_result.error = str(results[result_idx])
                    else:
                        quiz_result = results[result_idx]

            except asyncio.TimeoutError:
                knowledge_result.error = "请求超时"
                quiz_result.error = "请求超时"

        execution_time = (time.time() - start_time) * 1000

        return ParallelGenerateResult(
            topic=intent.topic,
            left_panel={
                "type": "knowledge",
                "content": knowledge_result.content,
                "sources": knowledge_result.sources,
                "confidence": knowledge_result.confidence,
                "error": knowledge_result.error
            },
            right_panel={
                "type": "quiz",
                "questions": quiz_result.questions,
                "difficulty_distribution": quiz_result.difficulty_distribution,
                "error": quiz_result.error
            },
            execution_time_ms=execution_time,
            agents_used=agents_used
        )

    async def _analyze_intent(
        self,
        user_input: str,
        difficulty: str = "medium",
        question_count: int = 3
    ) -> Intent:
        """解析用户意图"""
        # 关键词匹配判断意图
        practice_keywords = ["练习", "题目", "测试", "考试", "做题", "习题", "quiz", "test", "practice"]
        knowledge_keywords = ["讲解", "解释", "什么是", "介绍", "学习", "了解", "知识", "概念", "explain", "what is"]

        user_lower = user_input.lower()

        need_practice = any(kw in user_lower for kw in practice_keywords)
        need_knowledge = any(kw in user_lower for kw in knowledge_keywords)

        # 如果都没匹配到，默认两者都需要
        if not need_practice and not need_knowledge:
            need_practice = True
            need_knowledge = True

        # 确定意图类型
        if need_knowledge and need_practice:
            intent_type = IntentType.COMPREHENSIVE
        elif need_knowledge:
            intent_type = IntentType.KNOWLEDGE_ONLY
        else:
            intent_type = IntentType.PRACTICE_ONLY

        # 提取主题（使用AI提取更准确的主题）
        topic = await self._extract_topic(user_input)

        return Intent(
            topic=topic,
            need_knowledge=need_knowledge,
            need_practice=need_practice,
            intent_type=intent_type,
            difficulty=difficulty,
            question_count=question_count
        )

    async def _extract_topic(self, user_input: str) -> str:
        """使用AI提取主题"""
        prompt = f"""从以下用户输入中提取学习主题，只返回主题名称，不要其他内容。

用户输入：{user_input}

主题："""

        try:
            response, _ = await self.ai_service.chat_async(
                question=prompt,
                system_prompt="你是一个主题提取助手，只返回提取的主题名称，不要任何解释。"
            )
            return response.strip()
        except Exception:
            # 如果AI提取失败，使用简单的规则提取
            # 移除常见的请求词
            topic = user_input
            for word in ["请", "帮我", "讲解", "解释", "学习", "了解", "练习", "题目"]:
                topic = topic.replace(word, "")
            return topic.strip() or user_input

    async def _call_knowledge_agent(
        self,
        topic: str,
        course_id: Optional[int] = None
    ) -> KnowledgeResult:
        """调用知识Agent（含RAG）"""
        try:
            # 1. RAG检索（优化参数以减少延迟）
            rag_result = await self.rag_service.query(
                question=f"请详细讲解{topic}",
                course_id=course_id,
                use_rerank=False,  # 禁用rerank以加快速度，并行教学场景下速度优先
                top_k=3  # 减少检索数量从5到3，加快检索速度
            )

            # 2. 构建知识讲解Prompt
            context = ""
            sources = []

            if rag_result.citations:
                for i, citation in enumerate(rag_result.citations):
                    context += f"\n参考资料{i+1}：{citation.snippet}\n"
                    sources.append({
                        "title": citation.source or f"资料{i+1}",
                        "snippet": citation.snippet,
                        "score": citation.score
                    })

            prompt = f"""你是一位专业的AI教师，请基于以下参考资料，为学生详细讲解"{topic}"。

{context if context else "（无参考资料，请基于你的知识进行讲解）"}

要求：
1. 使用清晰的结构（可以用标题、列表等）
2. 从基础概念开始，逐步深入
3. 举例说明帮助理解
4. 语言通俗易懂，适合学生学习
5. 如果有数学公式，请用纯文本描述（如：x的平方写作x^2，求和写作sum，分数写作a/b），不要使用$符号或LaTeX格式
6. 不要使用*符号（不要用**加粗**或*斜体*），直接用普通文本

请开始讲解："""

            response, _ = await self.ai_service.chat_async(
                question=prompt,
                system_prompt="你是一位经验丰富的AI教师，擅长用通俗易懂的方式讲解复杂概念。"
            )

            return KnowledgeResult(
                content=response,
                sources=sources,
                confidence=rag_result.citations[0].score if rag_result.citations else 0.5
            )

        except Exception as e:
            return KnowledgeResult(error=str(e))

    async def _call_quiz_agent(
        self,
        topic: str,
        count: int = 3,
        difficulty: str = "medium"
    ) -> QuizResult:
        """调用出题Agent"""
        try:
            # 根据难度分配题目
            if difficulty == "easy":
                distribution = {"easy": count, "medium": 0, "hard": 0}
            elif difficulty == "hard":
                distribution = {"easy": 0, "medium": 0, "hard": count}
            else:
                # medium: 均匀分布
                easy_count = count // 3
                hard_count = count // 3
                medium_count = count - easy_count - hard_count
                distribution = {"easy": easy_count or 1, "medium": medium_count or 1, "hard": hard_count or 1}

            prompt = f"""为主题"{topic}"生成{count}道选择题。

难度分布要求：
- 简单题：{distribution['easy']}道
- 中等题：{distribution['medium']}道
- 困难题：{distribution['hard']}道

请严格按照以下JSON格式返回，不要包含其他内容：
{{
  "questions": [
    {{
      "id": "q1",
      "type": "mcq",
      "text": "题目内容",
      "choices": ["A. 选项A", "B. 选项B", "C. 选项C", "D. 选项D"],
      "answer": "A",
      "explanation": "答案解析",
      "difficulty": "easy"
    }}
  ]
}}"""

            response, _ = await self.ai_service.chat_async(
                question=prompt,
                system_prompt="你是一位专业的出题专家，擅长设计高质量的选择题。请只返回JSON格式的题目，不要其他内容。"
            )

            # 解析JSON
            questions = self._parse_quiz_json(response)

            return QuizResult(
                questions=questions,
                difficulty_distribution=distribution
            )

        except Exception as e:
            return QuizResult(error=str(e))

    def _parse_quiz_json(self, response: str) -> List[Dict[str, Any]]:
        """解析出题Agent返回的JSON"""
        try:
            # 尝试直接解析
            data = json.loads(response)
            if isinstance(data, dict) and "questions" in data:
                return data["questions"]
            elif isinstance(data, list):
                return data
        except json.JSONDecodeError:
            pass

        # 尝试从markdown代码块中提取JSON
        json_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', response)
        if json_match:
            try:
                data = json.loads(json_match.group(1))
                if isinstance(data, dict) and "questions" in data:
                    return data["questions"]
                elif isinstance(data, list):
                    return data
            except json.JSONDecodeError:
                pass

        # 尝试找到JSON对象
        json_match = re.search(r'\{[\s\S]*"questions"[\s\S]*\}', response)
        if json_match:
            try:
                data = json.loads(json_match.group(0))
                if "questions" in data:
                    return data["questions"]
            except json.JSONDecodeError:
                pass

        # 返回空列表
        return []

    async def _call_tutor_agent(
        self,
        topic: str,
        knowledge: KnowledgeResult,
        quiz: QuizResult
    ) -> str:
        """调用Tutor Agent整合教学内容"""
        try:
            # 构建知识部分
            knowledge_text = knowledge.content if knowledge.content else "（知识讲解生成失败）"
            if knowledge.error:
                knowledge_text = f"（知识讲解出错：{knowledge.error}）"

            # 构建题目部分
            quiz_text = ""
            if quiz.questions:
                for i, q in enumerate(quiz.questions):
                    quiz_text += f"\n题目{i+1}：{q.get('text', '')}\n"
                    choices = q.get('choices', [])
                    for choice in choices:
                        quiz_text += f"  {choice}\n"
                    quiz_text += f"  难度：{q.get('difficulty', 'medium')}\n"
            elif quiz.error:
                quiz_text = f"（题目生成出错：{quiz.error}）"
            else:
                quiz_text = "（暂无练习题）"

            prompt = f"""你是一名AI助教，请整合以下内容进行教学讲解。

【主题】{topic}

【知识讲解】
{knowledge_text}

【练习题】
{quiz_text}

要求：
1. 使用教学语气，亲切友好
2. 结构清晰，先总结知识要点
3. 引导学生思考练习题，但不直接暴露答案
4. 给出学习建议
5. 如果涉及数学公式，请用纯文本描述（如：x的平方写作x^2），不要使用$符号或LaTeX格式
6. 不要使用*符号（不要用**加粗**或*斜体*），直接用普通文本

请生成教学总结："""

            response, _ = await self.ai_service.chat_async(
                question=prompt,
                system_prompt="你是一位经验丰富的AI助教，擅长整合知识和练习，帮助学生高效学习。"
            )

            return response

        except Exception as e:
            return f"教学整合失败：{str(e)}"

    async def grade_answers(
        self,
        topic: str,
        questions: List[Dict[str, Any]],
        user_answers: List[str]
    ) -> Dict[str, Any]:
        """
        批改用户答案，返回详细解析
        """
        results = []
        wrong_indices = []
        weak_points = []
        correct_count = 0

        for i, (question, user_answer) in enumerate(zip(questions, user_answers)):
            correct_answer = question.get("answer", "")
            is_correct = user_answer.upper() == correct_answer.upper()

            if is_correct:
                correct_count += 1
            else:
                wrong_indices.append(i)

            # 获取或生成解析
            explanation = question.get("explanation", "")
            if not explanation:
                # 如果没有预设解析，使用AI生成
                explanation = await self._generate_explanation(
                    topic, question, correct_answer, user_answer
                )

            # 提取知识点
            knowledge_point = await self._extract_knowledge_point(topic, question)

            if not is_correct and knowledge_point:
                if knowledge_point not in weak_points:
                    weak_points.append(knowledge_point)

            results.append({
                "question_index": i,
                "question_text": question.get("text", ""),
                "user_answer": user_answer,
                "correct_answer": correct_answer,
                "is_correct": is_correct,
                "explanation": explanation,
                "knowledge_point": knowledge_point
            })

        total_count = len(questions)
        score = (correct_count / total_count * 100) if total_count > 0 else 0

        return {
            "total_count": total_count,
            "correct_count": correct_count,
            "score": round(score, 1),
            "results": results,
            "wrong_question_indices": wrong_indices,
            "weak_points": weak_points
        }

    async def _generate_explanation(
        self,
        topic: str,
        question: Dict[str, Any],
        correct_answer: str,
        user_answer: str
    ) -> str:
        """生成题目解析"""
        try:
            prompt = f"""请为以下题目生成详细解析。

主题：{topic}
题目：{question.get('text', '')}
选项：{json.dumps(question.get('choices', []), ensure_ascii=False)}
正确答案：{correct_answer}
学生答案：{user_answer}

请解释：
1. 为什么正确答案是 {correct_answer}
2. 如果学生答错了，分析可能的错误原因
3. 相关知识点回顾

注意：
- 如果涉及数学公式，请用纯文本描述（如：x的平方写作x^2），不要使用$符号或LaTeX格式
- 不要使用*符号（不要用**加粗**或*斜体*），直接用普通文本

解析："""

            response, _ = await self.ai_service.chat_async(
                question=prompt,
                system_prompt="你是一位耐心的教师，擅长解析题目并帮助学生理解错误原因。"
            )
            return response.strip()
        except Exception:
            return "暂无解析"

    async def _extract_knowledge_point(
        self,
        topic: str,
        question: Dict[str, Any]
    ) -> str:
        """提取题目涉及的知识点"""
        try:
            prompt = f"""从以下题目中提取核心知识点，只返回知识点名称（10字以内）。

主题：{topic}
题目：{question.get('text', '')}

知识点："""

            response, _ = await self.ai_service.chat_async(
                question=prompt,
                system_prompt="你是一个知识点提取助手，只返回简短的知识点名称。"
            )
            return response.strip()[:20]  # 限制长度
        except Exception:
            return topic

    async def recommend_similar_questions(
        self,
        topic: str,
        wrong_questions: List[Dict[str, Any]],
        difficulty: str = "medium",
        count: int = 2
    ) -> Dict[str, Any]:
        """
        根据错题推荐同类型巩固题目
        """
        reinforcement_questions = []
        related_to = []

        for wrong_q in wrong_questions:
            # 为每道错题生成巩固题
            similar_questions = await self._generate_similar_questions(
                topic=topic,
                original_question=wrong_q,
                difficulty=difficulty,
                count=count
            )
            reinforcement_questions.extend(similar_questions)
            related_to.append(wrong_q.get("text", "")[:50])

        return {
            "reinforcement_questions": reinforcement_questions,
            "related_to": related_to
        }

    async def _generate_similar_questions(
        self,
        topic: str,
        original_question: Dict[str, Any],
        difficulty: str,
        count: int
    ) -> List[Dict[str, Any]]:
        """生成与原题相似的巩固题目"""
        try:
            prompt = f"""请根据以下错题，生成{count}道同类型的巩固练习题。

主题：{topic}
原题：{original_question.get('text', '')}
原题知识点：{original_question.get('knowledge_point', topic)}
难度要求：{difficulty}

要求：
1. 题目考察相同或相近的知识点
2. 题型相同（选择题）
3. 难度适中，帮助学生巩固理解

请严格按照以下JSON格式返回：
{{
  "questions": [
    {{
      "id": "r1",
      "type": "mcq",
      "text": "题目内容",
      "choices": ["A. 选项A", "B. 选项B", "C. 选项C", "D. 选项D"],
      "answer": "A",
      "explanation": "答案解析",
      "difficulty": "{difficulty}",
      "related_to": "原题知识点"
    }}
  ]
}}"""

            response, _ = await self.ai_service.chat_async(
                question=prompt,
                system_prompt="你是一位专业的出题专家，擅长设计针对性的巩固练习题。请只返回JSON格式。"
            )

            questions = self._parse_quiz_json(response)
            # 添加标记表示这是巩固题
            for q in questions:
                q["is_reinforcement"] = True
            return questions

        except Exception as e:
            return []

    async def generate_tutor_summary(
        self,
        topic: str,
        knowledge_content: str,
        quiz_results: Dict[str, Any],
        reinforcement_results: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        根据用户作答情况生成个性化教学总结
        """
        try:
            # 构建作答情况描述
            score = quiz_results.get("score", 0)
            correct_count = quiz_results.get("correct_count", 0)
            total_count = quiz_results.get("total_count", 0)
            weak_points = quiz_results.get("weak_points", [])

            quiz_summary = f"初次测验：{correct_count}/{total_count}题正确，得分{score}分"
            if weak_points:
                quiz_summary += f"\n薄弱知识点：{', '.join(weak_points)}"

            # 巩固题情况
            reinforcement_summary = ""
            if reinforcement_results:
                r_score = reinforcement_results.get("score", 0)
                r_correct = reinforcement_results.get("correct_count", 0)
                r_total = reinforcement_results.get("total_count", 0)
                reinforcement_summary = f"\n巩固练习：{r_correct}/{r_total}题正确，得分{r_score}分"

            # 评估掌握程度
            mastery_level = self._evaluate_mastery(score, reinforcement_results)

            prompt = f"""你是一位经验丰富的AI教师，请根据学生的学习情况生成个性化教学总结。

【学习主题】{topic}

【知识讲解内容摘要】
{knowledge_content[:1000] if len(knowledge_content) > 1000 else knowledge_content}

【作答情况】
{quiz_summary}
{reinforcement_summary}

【掌握程度评估】{mastery_level}

请生成教学总结，包括：
1. 对学生本次学习的整体评价
2. 针对薄弱知识点的重点讲解和建议

总结结构（严格遵守）：
- 第一部分：整体评价（2-3段）
- 第二部分：薄弱知识点讲解和建议（2-3段）
- 最后一行：书信格式的签名落款，右对齐显示"你的AI教师 2026年1月15日"（使用多个空格实现右对齐效果）

【重要】签名落款后的内容限制：
- 签名落款必须是总结的最后一行
- 签名落款后绝对不能有任何内容
- 不要在签名后添加"学习建议"板块
- 不要在签名后添加任何列表、总结或说明
- 签名后直接结束，不要有任何文字

格式要求：
- 如果涉及数学公式，请用纯文本描述（如：x的平方写作x^2，求和写作sum），不要使用$符号或LaTeX格式
- 不要使用*符号（不要用**加粗**或*斜体*），直接用普通文本
- 不要生成任务清单、打卡表或每日计划表（如"第1天：..."、"[ ] 任务"等格式）
- 可以适当使用emoji增加趣味性

请用鼓励性的语气，帮助学生建立信心。"""

            response, _ = await self.ai_service.chat_async(
                question=prompt,
                system_prompt="你是一位经验丰富、善于鼓励学生的AI教师。"
            )

            # 清理签名后的内容
            response = self._clean_signature_content(response)

            # 提取学习建议
            suggestions = self._extract_suggestions(response)

            return {
                "teaching_summary": response,
                "learning_suggestions": suggestions,
                "mastery_level": mastery_level
            }

        except Exception as e:
            return {
                "teaching_summary": f"教学总结生成失败：{str(e)}",
                "learning_suggestions": [],
                "mastery_level": "未知"
            }

    def _evaluate_mastery(
        self,
        initial_score: float,
        reinforcement_results: Optional[Dict[str, Any]]
    ) -> str:
        """评估掌握程度"""
        if reinforcement_results:
            r_score = reinforcement_results.get("score", 0)
            # 综合评估
            if initial_score >= 80 and r_score >= 80:
                return "优秀 - 知识掌握扎实"
            elif initial_score >= 60 and r_score >= 70:
                return "良好 - 通过巩固有明显进步"
            elif r_score > initial_score:
                return "进步中 - 巩固练习效果明显"
            else:
                return "需加强 - 建议重点复习薄弱知识点"
        else:
            if initial_score >= 90:
                return "优秀 - 知识掌握扎实"
            elif initial_score >= 70:
                return "良好 - 基本掌握"
            elif initial_score >= 60:
                return "及格 - 需要巩固"
            else:
                return "需加强 - 建议重点复习"

    def _clean_signature_content(self, text: str) -> str:
        """清理签名后的内容"""
        lines = text.split('\n')
        result_lines = []

        for i, line in enumerate(lines):
            result_lines.append(line)
            # 检测签名行（包含"你的AI教师"和日期）
            if '你的AI教师' in line and ('2026' in line or '202' in line):
                # 找到签名行，截断后面的所有内容
                break

        return '\n'.join(result_lines)

    def _extract_suggestions(self, summary: str) -> List[str]:
        """从总结中提取学习建议"""
        suggestions = []
        lines = summary.split('\n')
        in_suggestion_section = False

        for line in lines:
            line = line.strip()
            if '建议' in line or '学习' in line:
                in_suggestion_section = True
            if in_suggestion_section and line:
                # 匹配数字开头或者 - 开头的建议
                if line[0].isdigit() or line.startswith('-') or line.startswith('•'):
                    # 清理前缀
                    suggestion = line.lstrip('0123456789.-•、) ').strip()
                    if suggestion and len(suggestion) > 5:
                        suggestions.append(suggestion)

        return suggestions[:5]  # 最多返回5条建议


# 便捷函数
def get_parallel_tutor_service(db: Session) -> ParallelTutorService:
    """获取并行教学服务实例"""
    return ParallelTutorService(db)
