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


class ParallelTutorService:
    """多Agent并行教学服务"""

    def __init__(self, db: Session):
        self.db = db
        self.ai_service = AIService()
        self.rag_service = get_enhanced_rag_service(db)
        self.timeout = 60  # 超时时间（秒）

    async def orchestrate(
        self,
        user_input: str,
        course_id: Optional[int] = None,
        difficulty: str = "medium",
        question_count: int = 3
    ) -> TutorResult:
        """
        编排器主流程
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
            # 1. RAG检索
            rag_result = await self.rag_service.query(
                question=f"请详细讲解{topic}",
                course_id=course_id,
                use_rerank=True,
                top_k=5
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
5. 如果有公式，请用LaTeX格式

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

请生成教学总结："""

            response, _ = await self.ai_service.chat_async(
                question=prompt,
                system_prompt="你是一位经验丰富的AI助教，擅长整合知识和练习，帮助学生高效学习。"
            )

            return response

        except Exception as e:
            return f"教学整合失败：{str(e)}"


# 便捷函数
def get_parallel_tutor_service(db: Session) -> ParallelTutorService:
    """获取并行教学服务实例"""
    return ParallelTutorService(db)
