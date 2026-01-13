"""
Question Classifier Service
问题分类器：自动识别问题类型并选择对应的回答模板
"""
import re
from enum import Enum
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass


class QuestionType(str, Enum):
    """问题类型枚举"""
    CONCEPT = "concept"           # 概念解释
    COMPARISON = "comparison"     # 对比分析
    PROCEDURE = "procedure"       # 步骤/流程
    CODE = "code"                 # 代码/实现
    PROBLEM = "problem"           # 题目讲解/错题复盘
    INTERVIEW = "interview"       # 面试/答辩
    GENERAL = "general"           # 通用问答


class AnswerDepth(str, Enum):
    """回答深度枚举"""
    BRIEF = "brief"       # 简洁模式: 200-400字
    STANDARD = "standard" # 标准模式: 500-800字
    DEEP = "deep"         # 深度模式: 1000-2000字


@dataclass
class ClassificationResult:
    """分类结果"""
    question_type: QuestionType
    confidence: float
    matched_keywords: List[str]
    suggested_depth: AnswerDepth
    template_name: str


class QuestionClassifier:
    """
    问题分类器

    功能：
    1. 自动识别问题类型
    2. 推荐回答深度
    3. 选择对应的回答模板
    """

    # 问题类型关键词映射
    TYPE_KEYWORDS = {
        QuestionType.CONCEPT: {
            "primary": ["什么是", "解释", "介绍", "原理", "概念", "定义", "含义", "是什么"],
            "secondary": ["理解", "本质", "核心", "基础", "入门", "简述"],
            "weight": 1.0
        },
        QuestionType.COMPARISON: {
            "primary": ["区别", "对比", "比较", "vs", "VS", "和.*的区别", "哪个更好", "优缺点"],
            "secondary": ["不同", "差异", "相比", "选择", "还是"],
            "weight": 1.2  # 对比类优先级稍高
        },
        QuestionType.PROCEDURE: {
            "primary": ["怎么", "如何", "步骤", "流程", "方法", "过程", "怎样"],
            "secondary": ["实现", "操作", "配置", "设置", "搭建", "部署"],
            "weight": 1.0
        },
        QuestionType.CODE: {
            "primary": ["代码", "实现", "写一个", "编写", "编程"],
            "secondary": ["PyTorch", "TensorFlow", "Python", "Java", "函数", "类", "模块"],
            "weight": 1.1
        },
        QuestionType.PROBLEM: {
            "primary": ["这道题", "错在哪", "为什么选", "解析", "答案", "解答"],
            "secondary": ["错题", "选择题", "填空题", "计算题", "证明", "推导"],
            "weight": 1.3  # 题目类优先级最高
        },
        QuestionType.INTERVIEW: {
            "primary": ["面试", "答辩", "怎么回答", "如何准备", "面试题"],
            "secondary": ["简历", "自我介绍", "项目介绍", "追问", "HR"],
            "weight": 1.2
        }
    }

    # 深度判断关键词
    DEPTH_KEYWORDS = {
        AnswerDepth.BRIEF: ["简单说", "快速", "简要", "一句话", "简述", "概括"],
        AnswerDepth.DEEP: ["详细", "深入", "全面", "完整", "系统", "彻底", "答辩", "面试"]
    }

    def __init__(self):
        self._compile_patterns()

    def _compile_patterns(self):
        """预编译正则表达式"""
        self._type_patterns = {}
        for qtype, keywords in self.TYPE_KEYWORDS.items():
            patterns = []
            for kw in keywords["primary"] + keywords["secondary"]:
                patterns.append(re.compile(kw, re.IGNORECASE))
            self._type_patterns[qtype] = patterns

    def classify(
        self,
        question: str,
        user_level: str = "intermediate",
        user_purpose: str = "learning"
    ) -> ClassificationResult:
        """
        对问题进行分类

        Args:
            question: 用户问题
            user_level: 用户水平 (beginner/intermediate/advanced)
            user_purpose: 学习目的 (learning/exam/interview/defense/research)

        Returns:
            ClassificationResult: 分类结果
        """
        # 计算各类型得分
        scores = {}
        matched_keywords = {}

        for qtype, keywords in self.TYPE_KEYWORDS.items():
            score = 0.0
            matches = []

            # 主要关键词匹配 (权重1.0)
            for kw in keywords["primary"]:
                if re.search(kw, question, re.IGNORECASE):
                    score += 1.0
                    matches.append(kw)

            # 次要关键词匹配 (权重0.5)
            for kw in keywords["secondary"]:
                if re.search(kw, question, re.IGNORECASE):
                    score += 0.5
                    matches.append(kw)

            # 应用类型权重
            score *= keywords["weight"]
            scores[qtype] = score
            matched_keywords[qtype] = matches

        # 选择得分最高的类型
        if max(scores.values()) > 0:
            best_type = max(scores, key=scores.get)
            confidence = min(scores[best_type] / 3.0, 1.0)  # 归一化置信度
        else:
            best_type = QuestionType.GENERAL
            confidence = 0.5
            matched_keywords[best_type] = []

        # 确定回答深度
        suggested_depth = self._determine_depth(question, user_level, user_purpose)

        # 获取模板名称
        template_name = self._get_template_name(best_type)

        return ClassificationResult(
            question_type=best_type,
            confidence=confidence,
            matched_keywords=matched_keywords.get(best_type, []),
            suggested_depth=suggested_depth,
            template_name=template_name
        )

    def _determine_depth(
        self,
        question: str,
        user_level: str,
        user_purpose: str
    ) -> AnswerDepth:
        """确定回答深度"""
        # 检查问题中的深度关键词
        for kw in self.DEPTH_KEYWORDS[AnswerDepth.BRIEF]:
            if kw in question:
                return AnswerDepth.BRIEF

        for kw in self.DEPTH_KEYWORDS[AnswerDepth.DEEP]:
            if kw in question:
                return AnswerDepth.DEEP

        # 根据用户目的判断
        if user_purpose in ["defense", "interview", "research"]:
            return AnswerDepth.DEEP

        if user_purpose == "exam":
            return AnswerDepth.STANDARD

        # 根据用户水平判断
        if user_level == "advanced":
            return AnswerDepth.STANDARD
        elif user_level == "beginner":
            return AnswerDepth.STANDARD  # 初学者也需要详细解释

        return AnswerDepth.STANDARD

    def _get_template_name(self, qtype: QuestionType) -> str:
        """获取模板名称"""
        template_map = {
            QuestionType.CONCEPT: "concept_explanation",
            QuestionType.COMPARISON: "comparison_analysis",
            QuestionType.PROCEDURE: "procedure_guide",
            QuestionType.CODE: "code_implementation",
            QuestionType.PROBLEM: "problem_solving",
            QuestionType.INTERVIEW: "interview_preparation",
            QuestionType.GENERAL: "general_answer"
        }
        return template_map.get(qtype, "general_answer")


# 全局分类器实例
_classifier = None

def get_question_classifier() -> QuestionClassifier:
    """获取问题分类器单例"""
    global _classifier
    if _classifier is None:
        _classifier = QuestionClassifier()
    return _classifier
