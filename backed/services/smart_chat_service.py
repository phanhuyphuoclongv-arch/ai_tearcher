"""
Smart Chat Service
智能对话服务：整合问题分类、模板系统、两段式生成、用户画像
"""
import json
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
from sqlalchemy.orm import Session

from services.ai_service import AIService
from services.question_classifier import (
    QuestionClassifier, QuestionType, AnswerDepth,
    ClassificationResult, get_question_classifier
)
from services.answer_templates import (
    AnswerTemplateManager, get_template_manager
)
from services.two_stage_generator import (
    TwoStageGenerator, StructuredAnswer, get_two_stage_generator
)
from services.user_profile_service import (
    UserProfileService, UserProfile, UserLevel, LearningPurpose,
    get_user_profile_service
)


@dataclass
class SmartChatResponse:
    """智能对话响应"""
    # 基础信息
    question: str
    question_type: str
    depth: str
    confidence: float

    # 结构化内容
    tldr: str
    basic: Dict[str, Any]
    advanced: Dict[str, Any]
    pitfalls: List[Dict[str, str]]
    examples: Dict[str, Any]
    applications: List[str]
    exercises: List[Dict[str, str]]
    citations: List[Dict[str, Any]]
    further_reading: List[str]

    # 原始内容
    raw_content: str

    # 元数据
    user_level: str
    user_purpose: str
    processing_time: float
    has_rag_context: bool

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return asdict(self)

    def to_frontend_format(self) -> Dict[str, Any]:
        """转换为前端展示格式"""
        return {
            "type": "structured",
            "question_type": self.question_type,
            "depth": self.depth,
            "sections": [
                {
                    "id": "tldr",
                    "title": "一句话总结",
                    "icon": "Bulb",
                    "content": self.tldr,
                    "collapsed": False
                },
                {
                    "id": "basic",
                    "title": "基础理解",
                    "icon": "Reading",
                    "content": self.basic,
                    "collapsed": False
                },
                {
                    "id": "advanced",
                    "title": "进阶详解",
                    "icon": "DataAnalysis",
                    "content": self.advanced,
                    "collapsed": True
                },
                {
                    "id": "pitfalls",
                    "title": "常见误区",
                    "icon": "Warning",
                    "content": self.pitfalls,
                    "collapsed": True
                },
                {
                    "id": "examples",
                    "title": "示例",
                    "icon": "Document",
                    "content": self.examples,
                    "collapsed": True
                },
                {
                    "id": "exercises",
                    "title": "练习题",
                    "icon": "Edit",
                    "content": self.exercises,
                    "collapsed": True
                }
            ],
            "citations": self.citations,
            "raw_content": self.raw_content,
            "meta": {
                "confidence": self.confidence,
                "processing_time": self.processing_time,
                "has_rag": self.has_rag_context
            }
        }


class SmartChatService:
    """
    智能对话服务

    整合所有模块，提供完整的智能对话功能：
    1. 问题分类
    2. 用户画像适配
    3. RAG检索（可选）
    4. 两段式生成
    5. 结构化输出
    """

    def __init__(self, db: Session = None):
        self.db = db
        self.ai_service = AIService()
        self.classifier = get_question_classifier()
        self.template_manager = get_template_manager()
        self.generator = get_two_stage_generator()
        self.profile_service = get_user_profile_service(db)

    async def chat(
        self,
        question: str,
        user_id: int,
        depth: Optional[str] = None,
        enable_rag: bool = True,
        enable_review: bool = True,
        course_id: Optional[int] = None,
        session_id: Optional[str] = None
    ) -> SmartChatResponse:
        """
        智能对话主入口

        Args:
            question: 用户问题
            user_id: 用户ID
            depth: 回答深度 (brief/standard/deep)，None则自动判断
            enable_rag: 是否启用RAG检索
            enable_review: 是否启用自检补全
            course_id: 课程ID（用于RAG）
            session_id: 会话ID

        Returns:
            SmartChatResponse: 智能对话响应
        """
        import time
        start_time = time.time()

        # 1. 获取用户画像
        profile = self.profile_service.get_profile(user_id)
        personalization = self.profile_service.get_personalization_hints(user_id)

        # 2. 问题分类
        classification = self.classifier.classify(
            question,
            user_level=profile.level.value,
            user_purpose=profile.purpose.value
        )

        # 3. 确定回答深度
        if depth:
            actual_depth = AnswerDepth(depth)
        else:
            actual_depth = classification.suggested_depth
            # 根据用户画像调整
            if profile.purpose in [LearningPurpose.DEFENSE, LearningPurpose.INTERVIEW]:
                actual_depth = AnswerDepth.DEEP

        # 4. RAG检索（如果启用）
        rag_context = ""
        if enable_rag and course_id:
            rag_context = await self._get_rag_context(question, course_id)

        # 5. 两段式生成
        structured_answer = await self.generator.generate(
            question=question,
            user_level=profile.level.value,
            user_purpose=profile.purpose.value,
            depth=actual_depth,
            rag_context=rag_context,
            enable_review=enable_review
        )

        # 6. 记录交互
        topic = self._extract_topic(question)
        self.profile_service.record_interaction(user_id, topic)

        # 7. 构建响应
        processing_time = time.time() - start_time

        response = SmartChatResponse(
            question=question,
            question_type=classification.question_type.value,
            depth=actual_depth.value,
            confidence=classification.confidence,
            tldr=structured_answer.tldr,
            basic=structured_answer.basic,
            advanced=structured_answer.advanced,
            pitfalls=structured_answer.pitfalls,
            examples=structured_answer.examples,
            applications=structured_answer.applications,
            exercises=structured_answer.exercises,
            citations=structured_answer.citations,
            further_reading=structured_answer.further_reading,
            raw_content=structured_answer.raw_content,
            user_level=profile.level.value,
            user_purpose=profile.purpose.value,
            processing_time=processing_time,
            has_rag_context=bool(rag_context)
        )

        return response

    async def quick_chat(
        self,
        question: str,
        user_id: int = 0
    ) -> str:
        """
        快速对话（简化版，返回纯文本）

        用于不需要结构化输出的场景
        """
        response = await self.chat(
            question=question,
            user_id=user_id,
            depth="standard",
            enable_rag=False,
            enable_review=False
        )
        return response.raw_content

    async def _get_rag_context(
        self,
        question: str,
        course_id: int
    ) -> str:
        """获取RAG检索上下文"""
        try:
            from services.enhanced_rag_service import EnhancedRAGService
            rag_service = EnhancedRAGService(self.db, self.ai_service)
            result = await rag_service.retrieve_and_generate(
                query=question,
                course_id=course_id,
                top_k=3
            )
            if result and result.get("contexts"):
                contexts = result["contexts"]
                context_text = "\n\n".join([
                    f"来源: {ctx.get('source', '未知')}\n{ctx.get('content', '')}"
                    for ctx in contexts[:3]
                ])
                return context_text
        except Exception as e:
            print(f"RAG检索失败: {e}")
        return ""

    def _extract_topic(self, question: str) -> str:
        """从问题中提取主题"""
        # 简单实现：提取关键词
        import re
        # 移除常见疑问词
        cleaned = re.sub(
            r'(什么是|解释|介绍|如何|怎么|为什么|请问|帮我|告诉我)',
            '',
            question
        )
        # 取前20个字符作为主题
        topic = cleaned.strip()[:20]
        return topic if topic else question[:20]

    def get_question_types(self) -> List[Dict[str, str]]:
        """获取所有问题类型"""
        return [
            {"value": "concept", "label": "概念解释", "description": "解释概念、原理、定义"},
            {"value": "comparison", "label": "对比分析", "description": "对比两个或多个概念"},
            {"value": "procedure", "label": "步骤流程", "description": "如何做、步骤、方法"},
            {"value": "code", "label": "代码实现", "description": "编写代码、实现功能"},
            {"value": "problem", "label": "题目讲解", "description": "解答题目、错题分析"},
            {"value": "interview", "label": "面试答辩", "description": "面试准备、答辩指导"},
            {"value": "general", "label": "通用问答", "description": "一般性问题"}
        ]

    def get_depth_options(self) -> List[Dict[str, str]]:
        """获取深度选项"""
        return [
            {"value": "brief", "label": "简洁", "description": "200-400字，核心要点"},
            {"value": "standard", "label": "标准", "description": "500-800字，详细解释"},
            {"value": "deep", "label": "深度", "description": "1000-2000字，全面覆盖"}
        ]

    async def update_user_profile(
        self,
        user_id: int,
        updates: Dict[str, Any]
    ) -> Dict[str, Any]:
        """更新用户画像"""
        profile = self.profile_service.update_profile(user_id, updates)
        return profile.to_dict()

    def get_user_profile(self, user_id: int) -> Dict[str, Any]:
        """获取用户画像"""
        profile = self.profile_service.get_profile(user_id)
        return profile.to_dict()


# 全局服务获取函数
def get_smart_chat_service(db: Session = None) -> SmartChatService:
    """获取智能对话服务实例"""
    return SmartChatService(db)
