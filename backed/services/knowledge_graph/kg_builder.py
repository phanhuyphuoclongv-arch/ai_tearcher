"""
Knowledge Graph Builder - 知识图谱构建器
使用LLM进行命名实体识别(NER)和关系抽取
对应课程第8章：自然语言处理
"""
import logging
import json
import uuid
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class EntityType(str, Enum):
    """实体类型"""
    CONCEPT = "concept"      # 核心概念
    TERM = "term"            # 专业术语
    FORMULA = "formula"      # 公式或算法
    EXAMPLE = "example"      # 示例或案例
    PERSON = "person"        # 人物
    TOOL = "tool"            # 工具或技术
    METHOD = "method"        # 方法或流程


class RelationType(str, Enum):
    """关系类型"""
    CONTAINS = "contains"           # A包含B
    DEPENDS_ON = "depends_on"       # A依赖B
    PREREQUISITE = "prerequisite"   # A是B的前置条件
    RELATED_TO = "related_to"       # A与B相关
    IS_EXAMPLE_OF = "is_example_of" # A是B的示例
    IMPLEMENTS = "implements"       # A实现B
    EXTENDS = "extends"             # A扩展B
    USES = "uses"                   # A使用B


@dataclass
class Entity:
    """知识实体"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    type: EntityType = EntityType.CONCEPT
    description: str = ""
    properties: Dict[str, Any] = field(default_factory=dict)
    source_text: str = ""  # 来源文本片段

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type.value,
            "description": self.description,
            "properties": self.properties,
            "source_text": self.source_text
        }


@dataclass
class Relation:
    """实体关系"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    source_id: str = ""
    target_id: str = ""
    source_name: str = ""
    target_name: str = ""
    relation_type: RelationType = RelationType.RELATED_TO
    weight: float = 1.0
    description: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "source_id": self.source_id,
            "target_id": self.target_id,
            "source_name": self.source_name,
            "target_name": self.target_name,
            "relation_type": self.relation_type.value,
            "weight": self.weight,
            "description": self.description
        }


class KnowledgeGraphBuilder:
    """
    知识图谱构建器

    使用LLM从文档中抽取知识图谱：
    1. 命名实体识别 (NER) - 识别概念、术语、公式等
    2. 关系抽取 - 识别实体间的关系
    """

    def __init__(self, db: Session):
        """
        初始化知识图谱构建器

        Args:
            db: 数据库Session
        """
        self.db = db
        from services.ai_service import AIService
        self.ai_service = AIService()

    async def extract_entities(
        self,
        text: str,
        domain: str = "计算机科学"
    ) -> List[Entity]:
        """
        从文本中抽取实体 (NER)

        Args:
            text: 输入文本
            domain: 领域上下文

        Returns:
            List[Entity]: 抽取的实体列表
        """
        trace_id = str(uuid.uuid4())
        logger.info(f"[{trace_id}] Extracting entities from text ({len(text)} chars)")

        # 文本过长时分块处理
        max_chunk_size = 2000
        if len(text) > max_chunk_size:
            return await self._extract_entities_chunked(text, domain, max_chunk_size)

        prompt = self._build_ner_prompt(text, domain)

        try:
            from services.ai_service import normalize_llm_output
            response, _ = self.ai_service.chat(prompt)
            response = normalize_llm_output(response)

            entities = self._parse_entities_response(response)
            logger.info(f"[{trace_id}] Extracted {len(entities)} entities")
            return entities

        except Exception as e:
            logger.error(f"[{trace_id}] Entity extraction error: {e}")
            return []

    async def extract_relations(
        self,
        text: str,
        entities: List[Entity]
    ) -> List[Relation]:
        """
        抽取实体间关系

        Args:
            text: 输入文本
            entities: 已识别的实体列表

        Returns:
            List[Relation]: 抽取的关系列表
        """
        trace_id = str(uuid.uuid4())
        logger.info(f"[{trace_id}] Extracting relations for {len(entities)} entities")

        if len(entities) < 2:
            return []

        prompt = self._build_relation_prompt(text, entities)

        try:
            from services.ai_service import normalize_llm_output
            response, _ = self.ai_service.chat(prompt)
            response = normalize_llm_output(response)

            relations = self._parse_relations_response(response, entities)
            logger.info(f"[{trace_id}] Extracted {len(relations)} relations")
            return relations

        except Exception as e:
            logger.error(f"[{trace_id}] Relation extraction error: {e}")
            return []

    async def build_graph_from_text(
        self,
        text: str,
        domain: str = "计算机科学"
    ) -> Tuple[List[Entity], List[Relation]]:
        """
        从文本构建知识图谱

        Args:
            text: 输入文本
            domain: 领域上下文

        Returns:
            (entities, relations): 实体和关系列表
        """
        # Step 1: 抽取实体
        entities = await self.extract_entities(text, domain)

        if not entities:
            return [], []

        # Step 2: 抽取关系
        relations = await self.extract_relations(text, entities)

        return entities, relations

    async def build_graph_from_documents(
        self,
        documents: List[str],
        course_id: Optional[int] = None,
        domain: str = "计算机科学"
    ) -> Dict[str, Any]:
        """
        从文档列表构建知识图谱

        Args:
            documents: 文档文本列表
            course_id: 课程ID
            domain: 领域上下文

        Returns:
            构建结果统计
        """
        all_entities = []
        all_relations = []

        for doc in documents:
            entities, relations = await self.build_graph_from_text(doc, domain)
            all_entities.extend(entities)
            all_relations.extend(relations)

        # 去重实体（按名称）
        unique_entities = self._deduplicate_entities(all_entities)

        # 更新关系中的实体ID
        relations = self._update_relation_ids(all_relations, unique_entities)

        return {
            "entity_count": len(unique_entities),
            "relation_count": len(relations),
            "entities": [e.to_dict() for e in unique_entities],
            "relations": [r.to_dict() for r in relations]
        }

    # ==================== 私有方法 ====================

    def _build_ner_prompt(self, text: str, domain: str) -> str:
        """构建NER提示词"""
        return f"""你是一位{domain}领域的知识抽取专家。

请从以下文本中抽取知识实体。

实体类型说明：
- concept: 核心概念（如：向量检索、神经网络、RAG）
- term: 专业术语（如：embedding、attention、tokenization）
- formula: 公式或算法（如：softmax、交叉熵、反向传播）
- example: 具体示例或案例
- tool: 工具或技术（如：PyTorch、LangChain）
- method: 方法或流程（如：微调、预训练）

文本内容：
{text}

请以JSON格式输出实体列表（确保是有效的JSON）：
{{
    "entities": [
        {{
            "name": "实体名称",
            "type": "concept|term|formula|example|tool|method",
            "description": "简短描述（1-2句话）"
        }}
    ]
}}

要求：
1. 只抽取文本中明确提到的实体
2. 每个实体的名称要简洁准确
3. 描述要基于文本内容
4. 最多抽取15个最重要的实体"""

    def _build_relation_prompt(self, text: str, entities: List[Entity]) -> str:
        """构建关系抽取提示词"""
        entity_names = [e.name for e in entities]

        return f"""你是一位知识图谱专家，请分析以下实体之间的关系。

已识别的实体：
{', '.join(entity_names)}

原文：
{text[:1500]}

关系类型说明：
- contains: A包含B（如：深度学习 contains 神经网络）
- depends_on: A依赖B（如：BERT depends_on Transformer）
- prerequisite: A是B的前置知识（如：线性代数 prerequisite 神经网络）
- related_to: A与B相关
- is_example_of: A是B的示例
- implements: A实现B
- uses: A使用B

请以JSON格式输出关系列表：
{{
    "relations": [
        {{
            "source": "源实体名称",
            "target": "目标实体名称",
            "type": "关系类型",
            "description": "关系描述（可选）"
        }}
    ]
}}

要求：
1. 只输出文本中有依据的关系
2. source和target必须是上面列出的实体
3. 关系要有明确的方向性
4. 最多输出20个最重要的关系"""

    def _parse_entities_response(self, response: str) -> List[Entity]:
        """解析实体抽取响应"""
        try:
            response_clean = self._clean_json(response)
            data = json.loads(response_clean)

            entities = []
            for item in data.get("entities", []):
                entity_type = self._parse_entity_type(item.get("type", "concept"))
                entities.append(Entity(
                    name=item.get("name", ""),
                    type=entity_type,
                    description=item.get("description", "")
                ))

            return entities

        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse entities JSON: {e}")
            return []

    def _parse_relations_response(
        self,
        response: str,
        entities: List[Entity]
    ) -> List[Relation]:
        """解析关系抽取响应"""
        # 构建实体名称到ID的映射
        name_to_entity = {e.name.lower(): e for e in entities}

        try:
            response_clean = self._clean_json(response)
            data = json.loads(response_clean)

            relations = []
            for item in data.get("relations", []):
                source_name = item.get("source", "").lower()
                target_name = item.get("target", "").lower()

                source_entity = name_to_entity.get(source_name)
                target_entity = name_to_entity.get(target_name)

                if source_entity and target_entity:
                    relation_type = self._parse_relation_type(item.get("type", "related_to"))
                    relations.append(Relation(
                        source_id=source_entity.id,
                        target_id=target_entity.id,
                        source_name=source_entity.name,
                        target_name=target_entity.name,
                        relation_type=relation_type,
                        description=item.get("description", "")
                    ))

            return relations

        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse relations JSON: {e}")
            return []

    def _parse_entity_type(self, type_str: str) -> EntityType:
        """解析实体类型"""
        type_mapping = {
            "concept": EntityType.CONCEPT,
            "term": EntityType.TERM,
            "formula": EntityType.FORMULA,
            "example": EntityType.EXAMPLE,
            "person": EntityType.PERSON,
            "tool": EntityType.TOOL,
            "method": EntityType.METHOD
        }
        return type_mapping.get(type_str.lower(), EntityType.CONCEPT)

    def _parse_relation_type(self, type_str: str) -> RelationType:
        """解析关系类型"""
        type_mapping = {
            "contains": RelationType.CONTAINS,
            "depends_on": RelationType.DEPENDS_ON,
            "prerequisite": RelationType.PREREQUISITE,
            "related_to": RelationType.RELATED_TO,
            "is_example_of": RelationType.IS_EXAMPLE_OF,
            "implements": RelationType.IMPLEMENTS,
            "extends": RelationType.EXTENDS,
            "uses": RelationType.USES
        }
        return type_mapping.get(type_str.lower(), RelationType.RELATED_TO)

    async def _extract_entities_chunked(
        self,
        text: str,
        domain: str,
        chunk_size: int
    ) -> List[Entity]:
        """分块抽取实体"""
        chunks = [text[i:i+chunk_size] for i in range(0, len(text), chunk_size)]
        all_entities = []

        for chunk in chunks:
            prompt = self._build_ner_prompt(chunk, domain)
            try:
                from services.ai_service import normalize_llm_output
                response, _ = self.ai_service.chat(prompt)
                response = normalize_llm_output(response)
                entities = self._parse_entities_response(response)
                all_entities.extend(entities)
            except Exception as e:
                logger.warning(f"Chunk entity extraction error: {e}")

        return self._deduplicate_entities(all_entities)

    def _deduplicate_entities(self, entities: List[Entity]) -> List[Entity]:
        """实体去重"""
        seen = {}
        for entity in entities:
            key = entity.name.lower()
            if key not in seen:
                seen[key] = entity
        return list(seen.values())

    def _update_relation_ids(
        self,
        relations: List[Relation],
        entities: List[Entity]
    ) -> List[Relation]:
        """更新关系中的实体ID"""
        name_to_id = {e.name.lower(): e.id for e in entities}
        updated = []

        for rel in relations:
            source_id = name_to_id.get(rel.source_name.lower())
            target_id = name_to_id.get(rel.target_name.lower())
            if source_id and target_id:
                rel.source_id = source_id
                rel.target_id = target_id
                updated.append(rel)

        return updated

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


def get_kg_builder(db: Session) -> KnowledgeGraphBuilder:
    """获取知识图谱构建器实例"""
    return KnowledgeGraphBuilder(db)
