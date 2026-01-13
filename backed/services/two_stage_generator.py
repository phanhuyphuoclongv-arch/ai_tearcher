"""
Two-Stage Generator Service
两段式生成器：初稿生成 + 自检补全
"""
import json
import re
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict

from services.ai_service import AIService, normalize_llm_output
from services.question_classifier import (
    QuestionClassifier, QuestionType, AnswerDepth,
    ClassificationResult, get_question_classifier
)
from services.answer_templates import (
    AnswerTemplate, AnswerTemplateManager, ChecklistItem,
    get_template_manager
)


@dataclass
class StructuredAnswer:
    """结构化回答"""
    question_type: str
    depth: str
    tldr: str
    basic: Dict[str, Any]
    advanced: Dict[str, Any]
    pitfalls: List[Dict[str, str]]
    examples: Dict[str, Any]
    applications: List[str]
    exercises: List[Dict[str, str]]
    citations: List[Dict[str, Any]]
    further_reading: List[str]
    raw_content: str  # 原始Markdown内容


class TwoStageGenerator:
    """
    两段式生成器

    流程：
    1. 第一阶段：根据模板生成初稿
    2. 第二阶段：自检补全，确保覆盖清单完整
    """

    def __init__(self):
        self.ai_service = AIService()
        self.classifier = get_question_classifier()
        self.template_manager = get_template_manager()

    async def generate(
        self,
        question: str,
        user_level: str = "intermediate",
        user_purpose: str = "learning",
        depth: Optional[AnswerDepth] = None,
        rag_context: str = "",
        enable_review: bool = True
    ) -> StructuredAnswer:
        """
        生成结构化回答

        Args:
            question: 用户问题
            user_level: 用户水平
            user_purpose: 学习目的
            depth: 回答深度（可选，自动判断）
            rag_context: RAG检索上下文
            enable_review: 是否启用自检补全

        Returns:
            StructuredAnswer: 结构化回答
        """
        # Step 1: 问题分类
        classification = self.classifier.classify(question, user_level, user_purpose)

        # 使用指定深度或自动判断的深度
        actual_depth = depth or classification.suggested_depth

        # Step 2: 获取模板
        template = self.template_manager.get_template(classification.template_name)
        if not template:
            template = self.template_manager.get_template("general_answer")

        # Step 3: 构建提示词
        prompt = self.template_manager.build_prompt(
            template=template,
            question=question,
            depth=actual_depth,
            user_level=user_level,
            user_purpose=user_purpose,
            rag_context=rag_context
        )

        # Step 4: 第一阶段 - 生成初稿
        draft = await self._generate_draft(prompt, classification, actual_depth)

        # Step 5: 第二阶段 - 自检补全（可选）
        if enable_review and actual_depth != AnswerDepth.BRIEF:
            final_content = await self._review_and_complete(
                draft, question, template, actual_depth, user_level
            )
        else:
            final_content = draft

        # Step 6: 解析为结构化格式
        structured = self._parse_to_structured(
            final_content, classification, actual_depth, rag_context
        )

        return structured

    async def _generate_draft(
        self,
        prompt: str,
        classification: ClassificationResult,
        depth: AnswerDepth
    ) -> str:
        """第一阶段：生成初稿"""
        system_prompt = f"""你是一位专业的AI教学助手，擅长{self._get_expertise(classification.question_type)}。

请按照给定的结构模板回答问题，确保：
1. 内容准确、专业
2. 结构清晰、层次分明
3. 语言{self._get_language_style(depth)}
4. 使用Markdown格式

回答深度要求：{self._get_depth_description(depth)}"""

        response = await self.ai_service.chat_async(
            question=prompt,
            system_prompt=system_prompt
        )

        return normalize_llm_output(response)

    async def _review_and_complete(
        self,
        draft: str,
        question: str,
        template: AnswerTemplate,
        depth: AnswerDepth,
        user_level: str
    ) -> str:
        """第二阶段：自检补全"""
        # 获取需要覆盖的清单
        checklist = self.template_manager.get_checklist_for_depth(template, depth)
        checklist_text = "\n".join([
            f"□ {item.name}: {item.description}"
            for item in checklist
        ])

        review_prompt = f"""你是一位严格的教学质量审核员。请检查以下回答是否完整。

原始问题：{question}

当前回答：
{draft}

---

检查清单（必须覆盖的内容）：
{checklist_text}

请执行以下任务：
1. 逐项检查清单，标记已覆盖(✓)和未覆盖(✗)的项目
2. 对于未覆盖的项目，补充相应内容
3. 输出完整的、补全后的回答

注意：
- 保持原有内容的优点
- 只补充缺失的部分，不要重复已有内容
- 保持Markdown格式
- 用户水平：{user_level}

请直接输出补全后的完整回答（不需要输出检查过程）："""

        system_prompt = "你是教学质量审核专家，负责确保回答的完整性和准确性。"

        response = await self.ai_service.chat_async(
            question=review_prompt,
            system_prompt=system_prompt
        )

        return normalize_llm_output(response)

    def _parse_to_structured(
        self,
        content: str,
        classification: ClassificationResult,
        depth: AnswerDepth,
        rag_context: str
    ) -> StructuredAnswer:
        """解析为结构化格式"""
        # 提取各部分内容
        sections = self._extract_sections(content)

        # 构建结构化回答
        return StructuredAnswer(
            question_type=classification.question_type.value,
            depth=depth.value,
            tldr=sections.get("tldr", self._extract_first_paragraph(content)),
            basic={
                "intuition": sections.get("intuition", ""),
                "analogy": sections.get("analogy", ""),
                "definition": sections.get("definition", "")
            },
            advanced={
                "components": sections.get("components", []),
                "workflow": sections.get("workflow", ""),
                "formula": sections.get("formula", "")
            },
            pitfalls=sections.get("pitfalls", []),
            examples={
                "text_example": sections.get("example", ""),
                "code_snippet": sections.get("code", "")
            },
            applications=sections.get("applications", []),
            exercises=sections.get("exercises", []),
            citations=self._extract_citations(rag_context) if rag_context else [],
            further_reading=sections.get("further_reading", []),
            raw_content=content
        )

    def _extract_sections(self, content: str) -> Dict[str, Any]:
        """从Markdown内容中提取各部分"""
        sections = {}

        # 提取一句话总结
        tldr_match = re.search(
            r'(?:一句话总结|TL;DR|总结)[：:]\s*(.+?)(?:\n|$)',
            content, re.IGNORECASE
        )
        if tldr_match:
            sections["tldr"] = tldr_match.group(1).strip()

        # 提取直觉理解
        intuition_match = re.search(
            r'(?:直觉理解|类比)[：:\s]*\n?([\s\S]+?)(?=\n##|\n\*\*|$)',
            content
        )
        if intuition_match:
            sections["intuition"] = intuition_match.group(1).strip()

        # 提取定义
        def_match = re.search(
            r'(?:正式定义|定义)[：:\s]*\n?([\s\S]+?)(?=\n##|\n\*\*|$)',
            content
        )
        if def_match:
            sections["definition"] = def_match.group(1).strip()

        # 提取公式
        formula_match = re.search(
            r'(?:数学公式|公式)[：:\s]*\n?([\s\S]+?)(?=\n##|\n\*\*|$)',
            content
        )
        if formula_match:
            sections["formula"] = formula_match.group(1).strip()

        # 提取代码
        code_match = re.search(r'```[\w]*\n([\s\S]+?)```', content)
        if code_match:
            sections["code"] = code_match.group(1).strip()

        # 提取常见误区
        pitfalls = []
        pitfall_section = re.search(
            r'(?:常见误区|易错点)[：:\s]*\n?([\s\S]+?)(?=\n##|\n\*\*[^*]|$)',
            content
        )
        if pitfall_section:
            pitfall_items = re.findall(
                r'[❌✗×]\s*(?:误区\d*[：:])?\s*(.+?)\n[✓✅√]\s*(?:正解[：:])?\s*(.+?)(?=\n|$)',
                pitfall_section.group(1)
            )
            for mistake, correction in pitfall_items:
                pitfalls.append({
                    "mistake": mistake.strip(),
                    "correction": correction.strip()
                })
        sections["pitfalls"] = pitfalls

        # 提取应用场景
        apps_match = re.search(
            r'(?:应用场景|应用)[：:\s]*\n?([\s\S]+?)(?=\n##|\n\*\*[^*]|$)',
            content
        )
        if apps_match:
            apps = re.findall(r'[-•]\s*(.+)', apps_match.group(1))
            sections["applications"] = [app.strip() for app in apps]

        # 提取练习题
        exercises = []
        exercise_section = re.search(
            r'(?:练习题|思考题)[：:\s]*\n?([\s\S]+?)(?=\n##|\n\*\*[^*]|$)',
            content
        )
        if exercise_section:
            exercise_items = re.findall(
                r'\d+[.、]\s*(?:\[.+?\])?\s*(.+?)(?:\n|$)',
                exercise_section.group(1)
            )
            for q in exercise_items:
                exercises.append({
                    "question": q.strip(),
                    "hint": ""
                })
        sections["exercises"] = exercises

        return sections

    def _extract_first_paragraph(self, content: str) -> str:
        """提取第一段作为摘要"""
        # 跳过标题，找第一段正文
        lines = content.split('\n')
        for line in lines:
            line = line.strip()
            if line and not line.startswith('#') and not line.startswith('*'):
                return line[:200]
        return content[:200]

    def _extract_citations(self, rag_context: str) -> List[Dict[str, Any]]:
        """从RAG上下文提取引用"""
        citations = []
        # 简单解析，实际应用中可能需要更复杂的逻辑
        if "来源:" in rag_context or "Source:" in rag_context:
            sources = re.findall(r'(?:来源|Source)[：:]\s*(.+)', rag_context)
            for i, source in enumerate(sources):
                citations.append({
                    "id": i + 1,
                    "source": source.strip(),
                    "relevance": 0.8
                })
        return citations

    def _get_expertise(self, question_type: QuestionType) -> str:
        """获取专业领域描述"""
        expertise_map = {
            QuestionType.CONCEPT: "概念解释和知识传授",
            QuestionType.COMPARISON: "对比分析和决策建议",
            QuestionType.PROCEDURE: "流程指导和操作说明",
            QuestionType.CODE: "代码编写和技术实现",
            QuestionType.PROBLEM: "题目讲解和错题分析",
            QuestionType.INTERVIEW: "面试辅导和答辩准备",
            QuestionType.GENERAL: "综合知识问答"
        }
        return expertise_map.get(question_type, "综合知识问答")

    def _get_language_style(self, depth: AnswerDepth) -> str:
        """获取语言风格描述"""
        style_map = {
            AnswerDepth.BRIEF: "简洁明了",
            AnswerDepth.STANDARD: "清晰详细",
            AnswerDepth.DEEP: "全面深入、学术严谨"
        }
        return style_map.get(depth, "清晰详细")

    def _get_depth_description(self, depth: AnswerDepth) -> str:
        """获取深度描述"""
        desc_map = {
            AnswerDepth.BRIEF: "简洁模式（200-400字），只覆盖核心要点",
            AnswerDepth.STANDARD: "标准模式（500-800字），覆盖主要内容",
            AnswerDepth.DEEP: "深度模式（1000-2000字），全面覆盖所有要点，包括误区、练习题等"
        }
        return desc_map.get(depth, "标准模式")


# 全局生成器实例
_generator = None

def get_two_stage_generator() -> TwoStageGenerator:
    """获取两段式生成器单例"""
    global _generator
    if _generator is None:
        _generator = TwoStageGenerator()
    return _generator
