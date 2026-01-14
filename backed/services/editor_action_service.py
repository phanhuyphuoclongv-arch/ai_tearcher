"""
Editor Action Service
编辑器动作服务：定义AI可执行的编辑器操作协议
实现 AI 输出 -> 可执行动作 的转换
"""
import json
import re
from typing import List, Dict, Any, Optional, Literal
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum

from services.ai_service import AIService


class ActionType(str, Enum):
    """编辑器动作类型"""
    REPLACE = "replace"           # 替换内容
    INSERT = "insert"             # 插入内容
    DELETE = "delete"             # 删除内容
    INSERT_CITATION = "insertCitation"  # 插入引用
    INSERT_CHART = "insertChart"  # 插入图表
    UPDATE_BLOCK = "updateBlock"  # 更新块属性
    MOVE_BLOCK = "moveBlock"      # 移动块
    SPLIT_BLOCK = "splitBlock"    # 拆分块
    MERGE_BLOCKS = "mergeBlocks"  # 合并块


class ActionPosition(str, Enum):
    """动作位置"""
    BEFORE = "before"
    AFTER = "after"
    REPLACE = "replace"
    CURSOR = "cursor"
    START = "start"
    END = "end"


@dataclass
class DiffContent:
    """差异内容"""
    original: str
    modified: str

    def to_dict(self):
        return asdict(self)


@dataclass
class ActionMetadata:
    """动作元数据"""
    source: str = "ai"           # ai | user
    timestamp: float = field(default_factory=lambda: datetime.now().timestamp())
    description: str = ""
    agent: str = ""              # 执行的Agent名称
    confidence: float = 1.0      # 置信度

    def to_dict(self):
        return asdict(self)


@dataclass
class EditorAction:
    """
    统一的编辑器动作协议
    AI 输出的所有操作都转换为此格式，前端执行
    """
    id: str
    type: ActionType
    target_block_id: Optional[str] = None
    position: Optional[ActionPosition] = None
    content: Optional[str] = None
    citation: Optional[Dict[str, Any]] = None
    chart_spec: Optional[Dict[str, Any]] = None
    diff: Optional[DiffContent] = None
    metadata: Optional[ActionMetadata] = None

    # 额外参数
    block_type: Optional[str] = None  # paragraph, heading, code, etc.
    heading_level: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        result = {
            "id": self.id,
            "type": self.type.value if isinstance(self.type, ActionType) else self.type,
        }

        if self.target_block_id:
            result["targetBlockId"] = self.target_block_id
        if self.position:
            result["position"] = self.position.value if isinstance(self.position, ActionPosition) else self.position
        if self.content is not None:
            result["content"] = self.content
        if self.citation:
            result["citation"] = self.citation
        if self.chart_spec:
            result["chartSpec"] = self.chart_spec
        if self.diff:
            result["diff"] = self.diff.to_dict()
        if self.metadata:
            result["metadata"] = self.metadata.to_dict()
        if self.block_type:
            result["blockType"] = self.block_type
        if self.heading_level:
            result["headingLevel"] = self.heading_level

        return result


@dataclass
class ActionResult:
    """动作执行结果"""
    success: bool
    action_id: str
    message: str = ""
    affected_blocks: List[str] = field(default_factory=list)

    def to_dict(self):
        return asdict(self)


class EditorActionGenerator:
    """
    编辑器动作生成器
    将 AI 的自然语言输出转换为结构化的 EditorAction
    """

    def __init__(self, ai_service: AIService = None):
        self.ai_service = ai_service or AIService()
        self._action_counter = 0

    def _generate_action_id(self) -> str:
        """生成唯一的动作ID"""
        self._action_counter += 1
        return f"action_{datetime.now().strftime('%Y%m%d%H%M%S')}_{self._action_counter}"

    async def generate_rewrite_action(
        self,
        block_id: str,
        original_content: str,
        instruction: str,
        context: Dict[str, Any] = None
    ) -> EditorAction:
        """
        生成改写动作

        Args:
            block_id: 目标块ID
            original_content: 原始内容
            instruction: 改写指令（如：更学术化、更简洁、扩写等）
            context: 上下文信息（标题、受众、语气等）
        """
        context = context or {}

        prompt = f"""请根据以下指令改写文本内容。

原始内容：
{original_content}

改写指令：{instruction}

上下文信息：
- 文章标题：{context.get('title', '未知')}
- 目标受众：{context.get('audience', '通用')}
- 语气风格：{context.get('tone', '专业')}

请直接输出改写后的内容，不要包含任何解释或前缀。"""

        try:
            response, _ = self.ai_service.chat(prompt)
            modified_content = response.strip()

            return EditorAction(
                id=self._generate_action_id(),
                type=ActionType.REPLACE,
                target_block_id=block_id,
                position=ActionPosition.REPLACE,
                content=modified_content,
                diff=DiffContent(
                    original=original_content,
                    modified=modified_content
                ),
                metadata=ActionMetadata(
                    source="ai",
                    description=f"AI改写: {instruction}",
                    agent="RewriteAgent"
                )
            )
        except Exception as e:
            raise Exception(f"生成改写动作失败: {str(e)}")

    async def generate_expand_action(
        self,
        block_id: str,
        original_content: str,
        context: Dict[str, Any] = None
    ) -> EditorAction:
        """生成扩写动作"""
        return await self.generate_rewrite_action(
            block_id=block_id,
            original_content=original_content,
            instruction="扩写这段内容，增加更多细节、例子和解释，使内容更加丰富完整",
            context=context
        )

    async def generate_condense_action(
        self,
        block_id: str,
        original_content: str,
        context: Dict[str, Any] = None
    ) -> EditorAction:
        """生成精简动作"""
        return await self.generate_rewrite_action(
            block_id=block_id,
            original_content=original_content,
            instruction="精简这段内容，保留核心信息，删除冗余表达，使内容更加简洁有力",
            context=context
        )

    async def generate_academic_action(
        self,
        block_id: str,
        original_content: str,
        context: Dict[str, Any] = None
    ) -> EditorAction:
        """生成学术化动作"""
        return await self.generate_rewrite_action(
            block_id=block_id,
            original_content=original_content,
            instruction="将这段内容改写为学术论文风格，使用正式、客观的语言，避免口语化表达",
            context=context
        )

    async def generate_insert_action(
        self,
        target_block_id: str,
        position: ActionPosition,
        content: str,
        block_type: str = "paragraph",
        heading_level: int = None
    ) -> EditorAction:
        """生成插入动作"""
        return EditorAction(
            id=self._generate_action_id(),
            type=ActionType.INSERT,
            target_block_id=target_block_id,
            position=position,
            content=content,
            block_type=block_type,
            heading_level=heading_level,
            metadata=ActionMetadata(
                source="ai",
                description=f"插入{block_type}块",
                agent="InsertAgent"
            )
        )

    async def generate_citation_action(
        self,
        block_id: str,
        citation: Dict[str, Any],
        position: int = None
    ) -> EditorAction:
        """生成插入引用动作"""
        return EditorAction(
            id=self._generate_action_id(),
            type=ActionType.INSERT_CITATION,
            target_block_id=block_id,
            citation=citation,
            metadata=ActionMetadata(
                source="ai",
                description=f"插入引用: {citation.get('title', citation.get('source', '未知'))}",
                agent="CitationAgent"
            )
        )

    async def generate_chart_action(
        self,
        target_block_id: str,
        chart_spec: Dict[str, Any],
        position: ActionPosition = ActionPosition.AFTER
    ) -> EditorAction:
        """生成插入图表动作"""
        return EditorAction(
            id=self._generate_action_id(),
            type=ActionType.INSERT_CHART,
            target_block_id=target_block_id,
            position=position,
            chart_spec=chart_spec,
            block_type="chart",
            metadata=ActionMetadata(
                source="ai",
                description="插入图表",
                agent="ChartAgent"
            )
        )


class BlockAIAssistant:
    """
    块级AI助手
    为单个块提供AI辅助功能
    """

    def __init__(self, ai_service: AIService = None):
        self.ai_service = ai_service or AIService()
        self.action_generator = EditorActionGenerator(self.ai_service)

    async def ask_ai(
        self,
        block_id: str,
        block_content: str,
        user_prompt: str,
        context: Dict[str, Any] = None
    ) -> List[EditorAction]:
        """
        对块内容提问AI，返回可执行的动作列表

        Args:
            block_id: 块ID
            block_content: 块内容
            user_prompt: 用户提问/指令
            context: 上下文（标题、章节、引用等）
        """
        context = context or {}

        system_prompt = """你是一个专业的写作助手。用户会给你一段文本和一个指令，你需要：
1. 理解用户的意图
2. 对文本进行相应的修改
3. 以JSON格式返回修改方案

返回格式：
{
    "actions": [
        {
            "type": "replace|insert|delete",
            "content": "修改后的内容或要插入的内容",
            "description": "简短描述这个修改"
        }
    ],
    "explanation": "对修改的简要解释"
}

注意：
- 如果是改写/修改，使用 type: "replace"
- 如果是在后面添加内容，使用 type: "insert"
- 只返回JSON，不要其他内容"""

        user_message = f"""当前段落内容：
{block_content}

上下文信息：
- 文章标题：{context.get('title', '未知')}
- 当前章节：{context.get('section', '未知')}
- 目标受众：{context.get('audience', '通用')}
- 语气风格：{context.get('tone', '专业')}

用户指令：{user_prompt}

请分析并返回修改方案（JSON格式）。"""

        try:
            response, _ = self.ai_service.chat(
                user_message,
                system_prompt=system_prompt
            )

            # 解析JSON响应
            json_match = re.search(r'\{[\s\S]*\}', response)
            if not json_match:
                # 如果没有JSON，将整个响应作为替换内容
                return [EditorAction(
                    id=self.action_generator._generate_action_id(),
                    type=ActionType.REPLACE,
                    target_block_id=block_id,
                    position=ActionPosition.REPLACE,
                    content=response.strip(),
                    diff=DiffContent(
                        original=block_content,
                        modified=response.strip()
                    ),
                    metadata=ActionMetadata(
                        source="ai",
                        description=user_prompt[:50],
                        agent="BlockAIAssistant"
                    )
                )]

            data = json.loads(json_match.group())
            actions = []

            for action_data in data.get("actions", []):
                action_type = action_data.get("type", "replace")
                content = action_data.get("content", "")
                description = action_data.get("description", "")

                if action_type == "replace":
                    actions.append(EditorAction(
                        id=self.action_generator._generate_action_id(),
                        type=ActionType.REPLACE,
                        target_block_id=block_id,
                        position=ActionPosition.REPLACE,
                        content=content,
                        diff=DiffContent(
                            original=block_content,
                            modified=content
                        ),
                        metadata=ActionMetadata(
                            source="ai",
                            description=description,
                            agent="BlockAIAssistant"
                        )
                    ))
                elif action_type == "insert":
                    actions.append(EditorAction(
                        id=self.action_generator._generate_action_id(),
                        type=ActionType.INSERT,
                        target_block_id=block_id,
                        position=ActionPosition.AFTER,
                        content=content,
                        block_type="paragraph",
                        metadata=ActionMetadata(
                            source="ai",
                            description=description,
                            agent="BlockAIAssistant"
                        )
                    ))

            return actions if actions else [EditorAction(
                id=self.action_generator._generate_action_id(),
                type=ActionType.REPLACE,
                target_block_id=block_id,
                position=ActionPosition.REPLACE,
                content=block_content,
                metadata=ActionMetadata(
                    source="ai",
                    description="无需修改",
                    agent="BlockAIAssistant"
                )
            )]

        except Exception as e:
            raise Exception(f"AI处理失败: {str(e)}")
