"""
Answer Templates System
回答模板系统：为不同类型的问题提供结构化的回答模板和覆盖清单
"""
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from enum import Enum

from services.question_classifier import QuestionType, AnswerDepth


@dataclass
class ChecklistItem:
    """覆盖清单项"""
    key: str              # 唯一标识
    name: str             # 显示名称
    description: str      # 描述
    required: bool = True # 是否必须
    depth_required: AnswerDepth = AnswerDepth.BRIEF  # 最低深度要求


@dataclass
class AnswerTemplate:
    """回答模板"""
    name: str
    question_type: QuestionType
    description: str
    checklist: List[ChecklistItem]
    prompt_template: str
    output_structure: Dict[str, Any]


class AnswerTemplateManager:
    """
    回答模板管理器

    管理所有问题类型的回答模板和覆盖清单
    """

    def __init__(self):
        self._templates = self._init_templates()

    def _init_templates(self) -> Dict[str, AnswerTemplate]:
        """初始化所有模板"""
        templates = {}

        # 1. 概念解释模板
        templates["concept_explanation"] = AnswerTemplate(
            name="概念解释模板",
            question_type=QuestionType.CONCEPT,
            description="用于解释概念、原理、定义类问题",
            checklist=[
                ChecklistItem("tldr", "一句话总结", "用一句话概括核心要点", True, AnswerDepth.BRIEF),
                ChecklistItem("intuition", "直觉理解", "用类比或生活化例子解释", True, AnswerDepth.BRIEF),
                ChecklistItem("definition", "正式定义", "给出准确的学术定义", True, AnswerDepth.STANDARD),
                ChecklistItem("components", "核心组件", "列出主要组成部分或结构", True, AnswerDepth.STANDARD),
                ChecklistItem("formula", "数学公式", "相关的数学表达式", False, AnswerDepth.DEEP),
                ChecklistItem("workflow", "工作流程", "描述运作过程", True, AnswerDepth.STANDARD),
                ChecklistItem("applications", "应用场景", "实际应用案例", True, AnswerDepth.STANDARD),
                ChecklistItem("pitfalls", "常见误区", "易错点和注意事项", True, AnswerDepth.DEEP),
                ChecklistItem("comparison", "概念对比", "与相关概念的区别", False, AnswerDepth.DEEP),
                ChecklistItem("exercises", "练习题", "思考题或练习", False, AnswerDepth.DEEP),
            ],
            prompt_template="""请详细解释"{question}"这个概念。

请按以下结构组织回答：

1. **一句话总结 (TL;DR)**
   用一句话概括这个概念的核心要点。

2. **直觉理解**
   用类比或生活化的例子帮助理解。

3. **正式定义**
   给出准确的学术定义。

4. **核心组件/结构**
   列出主要组成部分。

5. **工作原理/流程**
   描述它是如何运作的。

{formula_section}

6. **应用场景**
   列举实际应用案例。

{pitfalls_section}

{comparison_section}

{exercises_section}

请确保回答{depth_instruction}。
{user_level_instruction}
""",
            output_structure={
                "tldr": "string",
                "basic": {
                    "intuition": "string",
                    "analogy": "string",
                    "definition": "string"
                },
                "advanced": {
                    "components": ["string"],
                    "workflow": "string",
                    "formula": "string (optional)"
                },
                "pitfalls": [{"mistake": "string", "correction": "string"}],
                "applications": ["string"],
                "exercises": [{"question": "string", "hint": "string"}]
            }
        )

        # 2. 对比分析模板
        templates["comparison_analysis"] = AnswerTemplate(
            name="对比分析模板",
            question_type=QuestionType.COMPARISON,
            description="用于对比两个或多个概念、方法、工具",
            checklist=[
                ChecklistItem("conclusion", "结论先行", "先给出推荐或结论", True, AnswerDepth.BRIEF),
                ChecklistItem("table", "对比表格", "多维度对比表", True, AnswerDepth.BRIEF),
                ChecklistItem("differences", "核心差异", "深入解释主要区别", True, AnswerDepth.STANDARD),
                ChecklistItem("scenarios", "适用场景", "各自适合什么情况", True, AnswerDepth.STANDARD),
                ChecklistItem("pros_cons", "优缺点", "各自的优势和劣势", True, AnswerDepth.STANDARD),
                ChecklistItem("examples", "实际案例", "具体使用案例", False, AnswerDepth.DEEP),
                ChecklistItem("pitfalls", "选择误区", "常见的错误选择", False, AnswerDepth.DEEP),
            ],
            prompt_template="""请对比分析"{question}"。

请按以下结构组织回答：

1. **结论先行**
   直接给出推荐或总结性结论。

2. **对比表格**
   从以下维度进行对比：
   | 维度 | A | B |
   |------|---|---|
   | 原理 | | |
   | 性能 | | |
   | 适用场景 | | |
   | 优点 | | |
   | 缺点 | | |

3. **核心差异深度解释**
   详细解释最关键的几个区别。

4. **选择建议**
   什么情况下选择A，什么情况下选择B。

{examples_section}

{pitfalls_section}

请确保回答{depth_instruction}。
""",
            output_structure={
                "conclusion": "string",
                "comparison_table": {
                    "dimensions": ["string"],
                    "items": [{"name": "string", "values": ["string"]}]
                },
                "key_differences": [{"aspect": "string", "explanation": "string"}],
                "recommendations": [{"scenario": "string", "choice": "string", "reason": "string"}],
                "pitfalls": ["string"]
            }
        )

        # 3. 步骤/流程模板
        templates["procedure_guide"] = AnswerTemplate(
            name="步骤流程模板",
            question_type=QuestionType.PROCEDURE,
            description="用于解答如何做、步骤、流程类问题",
            checklist=[
                ChecklistItem("overview", "流程概览", "整体流程图或步骤列表", True, AnswerDepth.BRIEF),
                ChecklistItem("steps", "详细步骤", "每步的详细说明", True, AnswerDepth.STANDARD),
                ChecklistItem("params", "关键参数", "重要的配置或参数", True, AnswerDepth.STANDARD),
                ChecklistItem("tips", "最佳实践", "技巧和建议", True, AnswerDepth.STANDARD),
                ChecklistItem("troubleshooting", "常见问题", "问题及解决方案", True, AnswerDepth.DEEP),
                ChecklistItem("code", "示例代码", "代码示例", False, AnswerDepth.DEEP),
                ChecklistItem("checklist", "检查清单", "完成后的检查项", False, AnswerDepth.DEEP),
            ],
            prompt_template="""请详细说明"{question}"的步骤和流程。

请按以下结构组织回答：

1. **流程概览**
   用流程图或编号列表展示整体步骤。

2. **详细步骤**
   逐步详细说明每个步骤：
   - 步骤1: ...
   - 步骤2: ...

3. **关键参数/配置**
   列出重要的参数和推荐值。

4. **最佳实践**
   分享技巧和建议。

{troubleshooting_section}

{code_section}

{checklist_section}

请确保回答{depth_instruction}。
""",
            output_structure={
                "overview": "string",
                "steps": [{"number": "int", "title": "string", "description": "string", "tips": "string"}],
                "parameters": [{"name": "string", "description": "string", "recommended": "string"}],
                "best_practices": ["string"],
                "troubleshooting": [{"problem": "string", "solution": "string"}],
                "code_example": "string",
                "checklist": ["string"]
            }
        )

        # 4. 代码实现模板
        templates["code_implementation"] = AnswerTemplate(
            name="代码实现模板",
            question_type=QuestionType.CODE,
            description="用于代码编写、实现类问题",
            checklist=[
                ChecklistItem("approach", "实现思路", "代码设计思路", True, AnswerDepth.BRIEF),
                ChecklistItem("code", "完整代码", "带注释的完整代码", True, AnswerDepth.STANDARD),
                ChecklistItem("explanation", "关键解释", "核心代码段解释", True, AnswerDepth.STANDARD),
                ChecklistItem("usage", "使用示例", "如何调用和使用", True, AnswerDepth.STANDARD),
                ChecklistItem("bugs", "常见问题", "易错点和bug", True, AnswerDepth.DEEP),
                ChecklistItem("optimization", "优化建议", "性能优化方向", False, AnswerDepth.DEEP),
                ChecklistItem("extensions", "扩展方向", "后续改进思路", False, AnswerDepth.DEEP),
            ],
            prompt_template="""请帮我实现"{question}"。

请按以下结构组织回答：

1. **实现思路**
   简要说明设计思路和方法选择。

2. **完整代码**
   提供带详细注释的完整代码。

3. **关键部分解释**
   解释核心代码段的作用。

4. **使用示例**
   展示如何调用和使用。

{bugs_section}

{optimization_section}

{extensions_section}

请确保代码{depth_instruction}。
""",
            output_structure={
                "approach": "string",
                "code": "string",
                "key_explanations": [{"line_range": "string", "explanation": "string"}],
                "usage_example": "string",
                "common_bugs": [{"bug": "string", "fix": "string"}],
                "optimizations": ["string"],
                "extensions": ["string"]
            }
        )

        # 5. 题目讲解模板
        templates["problem_solving"] = AnswerTemplate(
            name="题目讲解模板",
            question_type=QuestionType.PROBLEM,
            description="用于题目解答、错题分析",
            checklist=[
                ChecklistItem("answer", "正确答案", "答案及简要理由", True, AnswerDepth.BRIEF),
                ChecklistItem("knowledge", "考查知识点", "题目涉及的知识点", True, AnswerDepth.BRIEF),
                ChecklistItem("solution", "解题思路", "详细的解题过程", True, AnswerDepth.STANDARD),
                ChecklistItem("options", "选项分析", "每个选项的分析", True, AnswerDepth.STANDARD),
                ChecklistItem("traps", "易错陷阱", "题目中的陷阱", True, AnswerDepth.DEEP),
                ChecklistItem("review", "知识回顾", "相关知识点复习", False, AnswerDepth.DEEP),
                ChecklistItem("similar", "类似题目", "变形题或类似题", False, AnswerDepth.DEEP),
            ],
            prompt_template="""请帮我分析这道题目："{question}"

请按以下结构组织回答：

1. **正确答案**
   给出答案及简要理由。

2. **考查知识点**
   列出这道题涉及的知识点。

3. **详细解题思路**
   一步步展示解题过程。

4. **选项分析**（如果是选择题）
   分析每个选项为什么对/错。

{traps_section}

{review_section}

{similar_section}

请确保讲解{depth_instruction}。
""",
            output_structure={
                "answer": {"value": "string", "brief_reason": "string"},
                "knowledge_points": ["string"],
                "solution_steps": [{"step": "int", "description": "string"}],
                "option_analysis": [{"option": "string", "correct": "bool", "reason": "string"}],
                "traps": ["string"],
                "knowledge_review": "string",
                "similar_problems": [{"problem": "string", "key_difference": "string"}]
            }
        )

        # 6. 面试/答辩模板
        templates["interview_preparation"] = AnswerTemplate(
            name="面试答辩模板",
            question_type=QuestionType.INTERVIEW,
            description="用于面试准备、答辩指导",
            checklist=[
                ChecklistItem("framework", "答案框架", "30秒/1分钟/3分钟版本", True, AnswerDepth.BRIEF),
                ChecklistItem("key_points", "得分要点", "必须提到的关键点", True, AnswerDepth.STANDARD),
                ChecklistItem("followups", "追问应对", "可能的追问及回答", True, AnswerDepth.STANDARD),
                ChecklistItem("highlights", "加分表达", "亮点和加分项", True, AnswerDepth.DEEP),
                ChecklistItem("taboos", "禁忌事项", "不能说的话", True, AnswerDepth.DEEP),
                ChecklistItem("mock", "模拟问答", "完整的问答示例", False, AnswerDepth.DEEP),
            ],
            prompt_template="""请帮我准备这个面试/答辩问题："{question}"

请按以下结构组织回答：

1. **标准答案框架**
   - 30秒版本（电梯演讲）
   - 1分钟版本（标准回答）
   - 3分钟版本（深入展开）

2. **关键得分点**
   必须提到的要点。

3. **可能的追问及应对**
   面试官可能追问什么，如何回答。

{highlights_section}

{taboos_section}

{mock_section}

请确保回答{depth_instruction}，适合{interview_type}场景。
""",
            output_structure={
                "answer_versions": {
                    "30s": "string",
                    "1min": "string",
                    "3min": "string"
                },
                "key_points": ["string"],
                "followup_qa": [{"question": "string", "answer": "string"}],
                "highlights": ["string"],
                "taboos": ["string"],
                "mock_dialogue": [{"role": "string", "content": "string"}]
            }
        )

        # 7. 通用回答模板
        templates["general_answer"] = AnswerTemplate(
            name="通用回答模板",
            question_type=QuestionType.GENERAL,
            description="用于一般性问题",
            checklist=[
                ChecklistItem("summary", "核心回答", "直接回答问题", True, AnswerDepth.BRIEF),
                ChecklistItem("details", "详细说明", "展开解释", True, AnswerDepth.STANDARD),
                ChecklistItem("examples", "举例说明", "具体例子", False, AnswerDepth.STANDARD),
                ChecklistItem("tips", "补充建议", "额外的建议", False, AnswerDepth.DEEP),
            ],
            prompt_template="""请回答："{question}"

请按以下结构组织回答：

1. **核心回答**
   直接回答问题的核心。

2. **详细说明**
   展开解释。

{examples_section}

{tips_section}

请确保回答{depth_instruction}。
""",
            output_structure={
                "summary": "string",
                "details": "string",
                "examples": ["string"],
                "tips": ["string"]
            }
        )

        return templates

    def get_template(self, template_name: str) -> Optional[AnswerTemplate]:
        """获取指定模板"""
        return self._templates.get(template_name)

    def get_template_by_type(self, question_type: QuestionType) -> Optional[AnswerTemplate]:
        """根据问题类型获取模板"""
        type_to_template = {
            QuestionType.CONCEPT: "concept_explanation",
            QuestionType.COMPARISON: "comparison_analysis",
            QuestionType.PROCEDURE: "procedure_guide",
            QuestionType.CODE: "code_implementation",
            QuestionType.PROBLEM: "problem_solving",
            QuestionType.INTERVIEW: "interview_preparation",
            QuestionType.GENERAL: "general_answer"
        }
        template_name = type_to_template.get(question_type, "general_answer")
        return self._templates.get(template_name)

    def get_checklist_for_depth(
        self,
        template: AnswerTemplate,
        depth: AnswerDepth
    ) -> List[ChecklistItem]:
        """获取指定深度下需要覆盖的清单项"""
        depth_order = {
            AnswerDepth.BRIEF: 0,
            AnswerDepth.STANDARD: 1,
            AnswerDepth.DEEP: 2
        }
        current_depth = depth_order[depth]

        return [
            item for item in template.checklist
            if depth_order[item.depth_required] <= current_depth
        ]

    def build_prompt(
        self,
        template: AnswerTemplate,
        question: str,
        depth: AnswerDepth,
        user_level: str = "intermediate",
        user_purpose: str = "learning",
        rag_context: str = ""
    ) -> str:
        """构建完整的提示词"""
        # 深度指令
        depth_instructions = {
            AnswerDepth.BRIEF: "简洁明了，控制在200-400字",
            AnswerDepth.STANDARD: "详细但不冗长，控制在500-800字",
            AnswerDepth.DEEP: "全面深入，可以1000-2000字，覆盖所有要点"
        }

        # 用户水平指令
        level_instructions = {
            "beginner": "请使用通俗易懂的语言，多用类比和生活化例子，避免过多专业术语。",
            "intermediate": "可以使用专业术语，但要解释清楚关键概念。",
            "advanced": "可以直接使用专业术语，可以包含公式推导和前沿内容。"
        }

        # 获取需要覆盖的清单项
        checklist = self.get_checklist_for_depth(template, depth)

        # 构建可选部分
        optional_sections = {
            "formula_section": "5. **数学公式**\n   给出相关的数学表达式。\n" if depth == AnswerDepth.DEEP else "",
            "pitfalls_section": "7. **常见误区**\n   指出学习者容易犯的错误。\n" if depth != AnswerDepth.BRIEF else "",
            "comparison_section": "8. **与相关概念的区别**\n   对比相似概念。\n" if depth == AnswerDepth.DEEP else "",
            "exercises_section": "9. **练习题**\n   给出1-2道思考题。\n" if depth == AnswerDepth.DEEP else "",
            "examples_section": "5. **实际案例**\n   给出具体的使用案例。\n" if depth != AnswerDepth.BRIEF else "",
            "troubleshooting_section": "5. **常见问题及解决方案**\n   列出可能遇到的问题。\n" if depth != AnswerDepth.BRIEF else "",
            "code_section": "6. **示例代码**\n   提供可运行的代码示例。\n" if depth == AnswerDepth.DEEP else "",
            "checklist_section": "7. **完成检查清单**\n   □ 检查项1\n   □ 检查项2\n" if depth == AnswerDepth.DEEP else "",
            "bugs_section": "5. **常见Bug和注意事项**\n   列出易错点。\n" if depth != AnswerDepth.BRIEF else "",
            "optimization_section": "6. **优化建议**\n   性能优化方向。\n" if depth == AnswerDepth.DEEP else "",
            "extensions_section": "7. **扩展方向**\n   后续改进思路。\n" if depth == AnswerDepth.DEEP else "",
            "traps_section": "5. **易错陷阱**\n   题目中的陷阱分析。\n" if depth != AnswerDepth.BRIEF else "",
            "review_section": "6. **知识点回顾**\n   相关知识复习。\n" if depth == AnswerDepth.DEEP else "",
            "similar_section": "7. **类似题目**\n   变形题练习。\n" if depth == AnswerDepth.DEEP else "",
            "highlights_section": "4. **加分表达**\n   亮点和加分项。\n" if depth != AnswerDepth.BRIEF else "",
            "taboos_section": "5. **禁忌事项**\n   不能说的话。\n" if depth != AnswerDepth.BRIEF else "",
            "mock_section": "6. **模拟问答**\n   完整的问答示例。\n" if depth == AnswerDepth.DEEP else "",
            "tips_section": "4. **补充建议**\n   额外的建议。\n" if depth != AnswerDepth.BRIEF else "",
        }

        # 填充模板
        prompt = template.prompt_template.format(
            question=question,
            depth_instruction=depth_instructions[depth],
            user_level_instruction=level_instructions.get(user_level, ""),
            interview_type="面试" if user_purpose == "interview" else "答辩",
            **optional_sections
        )

        # 添加RAG上下文
        if rag_context:
            prompt = f"""参考以下相关资料：
{rag_context}

---

{prompt}

请在回答中适当引用上述资料。"""

        return prompt


# 全局模板管理器实例
_template_manager = None

def get_template_manager() -> AnswerTemplateManager:
    """获取模板管理器单例"""
    global _template_manager
    if _template_manager is None:
        _template_manager = AnswerTemplateManager()
    return _template_manager
