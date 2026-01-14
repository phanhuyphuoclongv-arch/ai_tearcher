"""
Knowledge Graph Service
知识图谱生成服务：从文本中抽取实体和关系，生成思维导图
"""
import json
import re
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
from sqlalchemy.orm import Session

from services.ai_service import AIService, normalize_llm_output
from models import DocumentChunk

# 配置日志
logger = logging.getLogger(__name__)


class EntityType(str, Enum):
    """实体类型"""
    CONCEPT = "concept"          # 核心概念
    TERM = "term"                # 专业术语
    ALGORITHM = "algorithm"      # 算法
    MODEL = "model"              # 模型
    TOOL = "tool"                # 工具框架
    APPLICATION = "application"  # 应用场景
    PERSON = "person"            # 人物
    THEORY = "theory"            # 理论
    DATASET = "dataset"          # 数据集


class RelationType(str, Enum):
    """关系类型"""
    CONTAINS = "contains"           # 包含
    IS_A = "is_a"                   # 是一种
    DEPENDS_ON = "depends_on"       # 依赖
    PREREQUISITE = "prerequisite"   # 前置知识
    RELATED_TO = "related_to"       # 相关
    USED_FOR = "used_for"           # 用于
    INSTANCE_OF = "instance_of"     # 是...的实例
    EVOLVED_FROM = "evolved_from"   # 演化自
    IMPROVES = "improves"           # 改进
    PART_OF = "part_of"             # 属于


@dataclass
class Entity:
    """知识实体"""
    id: str
    name: str
    type: str
    description: str = ""
    importance: int = 5  # 1-10，用于节点大小
    properties: Dict = None

    def __post_init__(self):
        if self.properties is None:
            self.properties = {}


@dataclass
class Relation:
    """实体关系"""
    source: str      # 源实体ID
    target: str      # 目标实体ID
    type: str
    weight: float = 1.0
    description: str = ""


@dataclass
class KnowledgeGraph:
    """知识图谱"""
    entities: List[Entity]
    relations: List[Relation]
    metadata: Dict = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class KnowledgeGraphService:
    """
    知识图谱生成服务

    功能：
    1. 从文本中抽取实体和关系
    2. 生成思维导图结构
    3. 转换为前端可视化格式（ECharts）
    """

    # 实体类型颜色映射
    TYPE_COLORS = {
        EntityType.CONCEPT.value: "#5470c6",
        EntityType.TERM.value: "#91cc75",
        EntityType.ALGORITHM.value: "#fac858",
        EntityType.MODEL.value: "#ee6666",
        EntityType.TOOL.value: "#73c0de",
        EntityType.APPLICATION.value: "#3ba272",
        EntityType.PERSON.value: "#fc8452",
        EntityType.THEORY.value: "#9a60b4",
        EntityType.DATASET.value: "#ea7ccc"
    }

    # 关系类型颜色映射
    RELATION_COLORS = {
        RelationType.CONTAINS.value: "#5470c6",
        RelationType.IS_A.value: "#91cc75",
        RelationType.DEPENDS_ON.value: "#ee6666",
        RelationType.PREREQUISITE.value: "#fac858",
        RelationType.RELATED_TO.value: "#999999",
        RelationType.USED_FOR.value: "#73c0de",
        RelationType.INSTANCE_OF.value: "#3ba272",
        RelationType.EVOLVED_FROM.value: "#9a60b4",
        RelationType.IMPROVES.value: "#ea7ccc",
        RelationType.PART_OF.value: "#fc8452"
    }

    # 实体类型中文标签
    TYPE_LABELS = {
        EntityType.CONCEPT.value: "概念",
        EntityType.TERM.value: "术语",
        EntityType.ALGORITHM.value: "算法",
        EntityType.MODEL.value: "模型",
        EntityType.TOOL.value: "工具",
        EntityType.APPLICATION.value: "应用",
        EntityType.PERSON.value: "人物",
        EntityType.THEORY.value: "理论",
        EntityType.DATASET.value: "数据集"
    }

    # 关系类型中文标签
    RELATION_LABELS = {
        RelationType.CONTAINS.value: "包含",
        RelationType.IS_A.value: "是一种",
        RelationType.DEPENDS_ON.value: "依赖",
        RelationType.PREREQUISITE.value: "前置",
        RelationType.RELATED_TO.value: "相关",
        RelationType.USED_FOR.value: "用于",
        RelationType.INSTANCE_OF.value: "实例",
        RelationType.EVOLVED_FROM.value: "演化自",
        RelationType.IMPROVES.value: "改进",
        RelationType.PART_OF.value: "属于"
    }

    def __init__(self, db: Session):
        self.db = db
        self.ai_service = AIService()

    async def extract_knowledge_graph(
        self,
        text: str,
        domain: str = "人工智能",
        max_entities: int = 30
    ) -> KnowledgeGraph:
        """
        从文本中抽取知识图谱

        Args:
            text: 输入文本（课程内容、文档等）
            domain: 领域
            max_entities: 最大实体数量

        Returns:
            KnowledgeGraph: 知识图谱对象
        """
        # 限制文本长度，避免超出token限制
        text_truncated = text[:6000] if len(text) > 6000 else text

        prompt = f"""你是一位{domain}领域的知识图谱专家。请从以下文本中抽取知识实体和它们之间的关系。

## 文本内容
{text_truncated}

## 实体类型说明
- concept: 核心概念（如：机器学习、深度学习、监督学习）
- algorithm: 算法方法（如：反向传播、梯度下降、Adam优化器）
- model: 模型架构（如：CNN、Transformer、BERT、GPT）
- term: 专业术语（如：过拟合、正则化、dropout、损失函数）
- tool: 工具框架（如：PyTorch、TensorFlow、Scikit-learn）
- application: 应用场景（如：图像识别、自然语言处理、推荐系统）
- dataset: 数据集（如：ImageNet、MNIST、COCO）
- person: 人物（如：Geoffrey Hinton、Yann LeCun）
- theory: 理论（如：信息论、概率论、统计学习理论）

## 关系类型说明
- contains: A包含B（深度学习 contains CNN）
- is_a: B是A的一种（CNN is_a 神经网络）
- depends_on: A依赖B（Transformer depends_on 注意力机制）
- prerequisite: A是B的前置知识（线性代数 prerequisite 神经网络）
- used_for: A用于B（CNN used_for 图像识别）
- instance_of: A是B的实例（ResNet instance_of CNN）
- evolved_from: A演化自B（GPT evolved_from Transformer）
- improves: A改进B（ResNet improves VGG）
- related_to: A和B相关（过拟合 related_to 正则化）
- part_of: A属于B

## 抽取要求
1. 准确识别实体的类型，优先抽取核心概念
2. 为每个实体提供简短描述（20字以内）
3. 评估实体的重要性（1-10分，10分最重要）
4. 实体数量控制在15-20个以内（不要超过20个）
5. 关系要有意义，避免过于宽泛的related_to
6. 确保所有关系的source和target都在entities中存在

## 输出格式（JSON）
{{
    "entities": [
        {{
            "id": "e1",
            "name": "实体名称",
            "type": "concept",
            "description": "简短描述（20字内）",
            "importance": 8
        }}
    ],
    "relations": [
        {{
            "source": "e1",
            "target": "e2",
            "type": "contains",
            "description": "关系描述（可选）"
        }}
    ]
}}

只输出JSON，不要其他内容。"""

        try:
            logger.info(f"开始抽取知识图谱，领域: {domain}, 文本长度: {len(text)}")
            print(f"[KG DEBUG] 开始抽取知识图谱，领域: {domain}, 文本长度: {len(text)}")

            response = await self.ai_service.chat_async(
                question=prompt,
                system_prompt="你是知识图谱抽取专家，擅长从文本中识别实体和关系。只输出有效的JSON格式数据，不要包含任何其他内容。"
            )

            print(f"[KG DEBUG] AI原始返回类型: {type(response)}")
            print(f"[KG DEBUG] AI原始返回内容: {str(response)[:500]}")

            # 处理返回值（可能是元组）
            if isinstance(response, tuple):
                print(f"[KG DEBUG] 检测到元组，长度: {len(response)}")
                response = response[0]
                print(f"[KG DEBUG] 提取后类型: {type(response)}")

            response = normalize_llm_output(response)
            print(f"[KG DEBUG] normalize后类型: {type(response)}")
            print(f"[KG DEBUG] normalize后内容（前500字符）: {response[:500] if response else 'None'}")
            logger.info(f"AI返回原始响应（前500字符）: {response[:500] if response else 'None'}")

            # 解析JSON
            data = self._parse_json_response(response)
            logger.info(f"解析后的数据: entities={len(data.get('entities', []))}, relations={len(data.get('relations', []))}")

            if not data.get("entities"):
                logger.warning(f"未能解析到实体，原始响应: {response[:1000]}")

            entities = [Entity(**e) for e in data.get("entities", [])]
            relations = [Relation(**r) for r in data.get("relations", [])]

            # 验证关系的有效性
            entity_ids = {e.id for e in entities}
            valid_relations = [
                r for r in relations
                if r.source in entity_ids and r.target in entity_ids
            ]

            logger.info(f"知识图谱抽取完成: {len(entities)}个实体, {len(valid_relations)}条关系")

            return KnowledgeGraph(
                entities=entities,
                relations=valid_relations,
                metadata={"domain": domain, "source": "llm_extraction"}
            )
        except json.JSONDecodeError as e:
            logger.error(f"JSON解析失败: {e}")
            return KnowledgeGraph(entities=[], relations=[])
        except Exception as e:
            logger.error(f"抽取知识图谱失败: {e}", exc_info=True)
            return KnowledgeGraph(entities=[], relations=[])

    async def generate_mindmap(
        self,
        topic: str,
        depth: int = 3,
        domain: str = "人工智能"
    ) -> Dict:
        """
        生成思维导图

        Args:
            topic: 中心主题
            depth: 层级深度（2-4）
            domain: 领域

        Returns:
            Dict: 思维导图树形结构
        """
        depth = max(2, min(4, depth))  # 限制深度2-4

        prompt = f"""你是一位教育专家，擅长将复杂知识结构化为清晰的思维导图。

## 任务
为"{topic}"生成一个{depth}层深度的思维导图。

## 领域
{domain}

## 节点类型说明（必须为每个节点指定nodeType）
- concept: 概念（绿色）- 核心概念、基本概念
- definition: 定义（深蓝色）- 定义、解释
- formula: 公式（金色）- 公式、方程、表达式
- theorem: 定理（黄绿色）- 定理、定律、原理
- method: 解题套路（粉红色）- 方法、步骤、技巧
- pitfall: 易错点（红色）- 易错点、注意事项、常见错误
- question_type: 题型（青色）- 题型分类、考点
- example: 例题（紫色）- 例子、案例、示例
- summary: 总结（蓝色）- 总结、归纳
- tip: 提示（橙色）- 提示、建议、技巧

## 生成要求
1. 第一层：4-6个主要分支，代表核心维度
2. 第二层：每个分支下2-4个子节点
3. 第三层（如需要）：更细节的知识点
4. 节点名称简洁（2-10个字为宜）
5. **每个节点必须包含nodeType字段**，根据内容性质选择合适的类型
6. 结构要逻辑清晰，便于记忆
7. 覆盖主题的核心知识点

## 分支设计建议
对于技术概念，可以从以下维度展开：
- 定义/是什么 (nodeType: definition)
- 原理/怎么工作 (nodeType: concept)
- 类型/有哪些 (nodeType: concept)
- 公式/表达式 (nodeType: formula)
- 应用/用在哪 (nodeType: example)
- 易错点 (nodeType: pitfall)
- 解题方法 (nodeType: method)

## 输出格式（JSON，ECharts树图格式）
{{
    "name": "{topic}",
    "nodeType": "concept",
    "children": [
        {{
            "name": "基本概念",
            "nodeType": "definition",
            "children": [
                {{"name": "定义1", "nodeType": "definition"}},
                {{"name": "定义2", "nodeType": "definition"}}
            ]
        }},
        {{
            "name": "核心公式",
            "nodeType": "formula",
            "children": [
                {{"name": "公式1", "nodeType": "formula"}},
                {{"name": "公式2", "nodeType": "formula"}}
            ]
        }},
        {{
            "name": "解题方法",
            "nodeType": "method",
            "children": [
                {{"name": "方法1", "nodeType": "method"}},
                {{"name": "易错点", "nodeType": "pitfall"}}
            ]
        }},
        {{
            "name": "典型例题",
            "nodeType": "example",
            "children": [
                {{"name": "例题1", "nodeType": "example"}},
                {{"name": "例题2", "nodeType": "example"}}
            ]
        }}
    ]
}}

只输出JSON，不要其他内容。"""

        try:
            logger.info(f"开始生成思维导图，主题: {topic}, 深度: {depth}")

            response = await self.ai_service.chat_async(
                question=prompt,
                system_prompt="你是思维导图专家，擅长将知识结构化。只输出有效的JSON格式数据，不要包含任何其他内容。"
            )

            # 处理返回值（可能是元组）
            if isinstance(response, tuple):
                response = response[0]

            response = normalize_llm_output(response)

            result = self._parse_json_response(response)
            logger.info(f"思维导图生成完成，主题: {topic}")
            return result
        except json.JSONDecodeError as e:
            logger.error(f"思维导图JSON解析失败: {e}")
            return {"name": topic, "children": []}
        except Exception as e:
            logger.error(f"生成思维导图失败: {e}", exc_info=True)
            return {"name": topic, "children": []}

    async def generate_from_course(
        self,
        course_id: int,
        max_entities: int = 40
    ) -> KnowledgeGraph:
        """
        从课程文档生成知识图谱

        Args:
            course_id: 课程ID
            max_entities: 最大实体数量

        Returns:
            KnowledgeGraph: 知识图谱
        """
        from models import Course

        print(f"[KG DEBUG] generate_from_course 开始，course_id: {course_id}")

        try:
            # 获取课程信息
            course = self.db.query(Course).filter(Course.id == course_id).first()
            if not course:
                logger.warning(f"课程不存在: {course_id}")
                print(f"[KG DEBUG] 课程不存在: {course_id}")
                return KnowledgeGraph(entities=[], relations=[])

            domain = course.title  # Course模型使用title字段而不是name
            logger.info(f"开始为课程生成知识图谱: {domain} (ID: {course_id})")
            print(f"[KG DEBUG] 课程名称: {domain}")

            # 获取课程相关的文档chunks
            chunks = self.db.query(DocumentChunk).filter(
                DocumentChunk.course_id == course_id
            ).limit(20).all()

            if chunks:
                # 有文档数据，从文档内容生成
                combined_text = "\n\n".join([chunk.content for chunk in chunks])
                logger.info(f"从 {len(chunks)} 个文档块生成知识图谱")
                print(f"[KG DEBUG] 从 {len(chunks)} 个文档块生成")
                return await self.extract_knowledge_graph(
                    text=combined_text,
                    domain=domain,
                    max_entities=max_entities
                )
            else:
                # 没有文档数据，基于课程名称直接生成
                logger.info(f"课程无文档数据，基于课程名称生成知识图谱: {domain}")
                print(f"[KG DEBUG] 无文档数据，基于主题生成")
                return await self._generate_kg_from_topic(
                    topic=domain,
                    max_entities=max_entities
                )
        except Exception as e:
            logger.error(f"generate_from_course 失败: {e}", exc_info=True)
            print(f"[KG DEBUG ERROR] generate_from_course 失败: {e}")
            return KnowledgeGraph(entities=[], relations=[])

    async def _generate_kg_from_topic(
        self,
        topic: str,
        max_entities: int = 30
    ) -> KnowledgeGraph:
        """
        基于主题直接生成知识图谱（无需文档）

        Args:
            topic: 主题名称
            max_entities: 最大实体数量

        Returns:
            KnowledgeGraph: 知识图谱
        """
        prompt = f"""你是一位知识图谱专家。请为"{topic}"这个主题生成一个知识图谱。

## 任务
为"{topic}"生成包含核心概念、相关技术、应用场景等的知识图谱。

## 实体类型说明
- concept: 核心概念
- algorithm: 算法方法
- model: 模型架构
- term: 专业术语
- tool: 工具框架
- application: 应用场景
- dataset: 数据集
- person: 人物
- theory: 理论

## 关系类型说明
- contains: A包含B
- is_a: B是A的一种
- depends_on: A依赖B
- prerequisite: A是B的前置知识
- used_for: A用于B
- instance_of: A是B的实例
- evolved_from: A演化自B
- improves: A改进B
- related_to: A和B相关
- part_of: A属于B

## 生成要求
1. 生成15-20个核心实体（不要超过20个）
2. 实体之间要有合理的关系连接
3. 覆盖该主题的核心知识点
4. 为每个实体提供简短描述（20字以内）
5. 评估实体的重要性（1-10分）

## 输出格式（JSON）
{{
    "entities": [
        {{
            "id": "e1",
            "name": "实体名称",
            "type": "concept",
            "description": "简短描述",
            "importance": 8
        }}
    ],
    "relations": [
        {{
            "source": "e1",
            "target": "e2",
            "type": "contains"
        }}
    ]
}}

只输出JSON，不要其他内容。"""

        try:
            logger.info(f"基于主题生成知识图谱: {topic}")

            response = await self.ai_service.chat_async(
                question=prompt,
                system_prompt="你是知识图谱专家，擅长构建知识体系。只输出有效的JSON格式数据。"
            )

            # 处理返回值（可能是元组）
            if isinstance(response, tuple):
                response = response[0]

            response = normalize_llm_output(response)

            data = self._parse_json_response(response)

            entities = [Entity(**e) for e in data.get("entities", [])]
            relations = [Relation(**r) for r in data.get("relations", [])]

            # 验证关系的有效性
            entity_ids = {e.id for e in entities}
            valid_relations = [
                r for r in relations
                if r.source in entity_ids and r.target in entity_ids
            ]

            logger.info(f"知识图谱生成完成: {len(entities)}个实体, {len(valid_relations)}条关系")

            return KnowledgeGraph(
                entities=entities,
                relations=valid_relations,
                metadata={"domain": topic, "source": "topic_generation"}
            )
        except Exception as e:
            logger.error(f"基于主题生成知识图谱失败: {e}", exc_info=True)
            return KnowledgeGraph(entities=[], relations=[])

    def _parse_json_response(self, response: str) -> Dict:
        """解析LLM返回的JSON"""
        if not response:
            logger.warning("响应为空")
            return {}

        # 清理可能的markdown标记
        json_str = response.strip()
        logger.debug(f"原始响应长度: {len(json_str)}")

        # 移除markdown代码块标记
        if json_str.startswith("```"):
            lines = json_str.split("\n")
            # 找到第一个和最后一个```
            start_idx = 0
            end_idx = len(lines)
            for i, line in enumerate(lines):
                if line.strip().startswith("```") and i == 0:
                    start_idx = 1
                elif line.strip().startswith("```") and i > 0:
                    end_idx = i
                    break
            json_str = "\n".join(lines[start_idx:end_idx])
            logger.debug(f"移除markdown后长度: {len(json_str)}")

        # 尝试解析JSON
        try:
            result = json.loads(json_str)
            logger.debug(f"JSON解析成功: {type(result)}")
            return result
        except json.JSONDecodeError as e:
            logger.warning(f"直接解析失败: {e}, 尝试提取JSON对象")
            # 尝试提取JSON对象
            match = re.search(r'\{[\s\S]*\}', json_str)
            if match:
                try:
                    result = json.loads(match.group())
                    logger.debug(f"提取JSON成功: {type(result)}")
                    return result
                except json.JSONDecodeError as e2:
                    logger.error(f"提取的JSON解析失败: {e2}")
                    logger.error(f"提取的内容: {match.group()[:500]}")
            else:
                logger.error(f"未找到JSON对象，原始内容: {json_str[:500]}")
            return {}

    def to_echarts_graph(self, kg: KnowledgeGraph) -> Dict:
        """
        转换为ECharts关系图格式

        Args:
            kg: 知识图谱对象

        Returns:
            Dict: ECharts图表配置数据
        """
        # 构建节点
        nodes = []
        for entity in kg.entities:
            nodes.append({
                "id": entity.id,
                "name": entity.name,
                "symbolSize": entity.importance * 5 + 20,  # 25-70
                "category": entity.type,
                "itemStyle": {
                    "color": self.TYPE_COLORS.get(entity.type, "#999")
                },
                "label": {
                    "show": True
                },
                "description": entity.description,
                "type": entity.type,
                "importance": entity.importance
            })

        # 构建边
        links = []
        for relation in kg.relations:
            links.append({
                "source": relation.source,
                "target": relation.target,
                "value": relation.type,
                "lineStyle": {
                    "color": self.RELATION_COLORS.get(relation.type, "#999"),
                    "width": relation.weight * 2,
                    "curveness": 0.2
                },
                "label": {
                    "show": True,
                    "formatter": self.RELATION_LABELS.get(relation.type, relation.type)
                },
                "relationType": relation.type,
                "description": relation.description
            })

        # 构建类别
        categories = [
            {"name": t.value, "itemStyle": {"color": self.TYPE_COLORS.get(t.value)}}
            for t in EntityType
        ]

        return {
            "nodes": nodes,
            "links": links,
            "categories": categories,
            "typeLabels": self.TYPE_LABELS,
            "relationLabels": self.RELATION_LABELS
        }

    def to_echarts_tree(self, mindmap_data: Dict) -> Dict:
        """
        转换为ECharts树图配置

        Args:
            mindmap_data: 思维导图树形数据

        Returns:
            Dict: ECharts树图配置
        """
        # 为节点添加样式
        def add_style(node, depth=0):
            colors = ["#5470c6", "#91cc75", "#fac858", "#ee6666", "#73c0de"]
            node["itemStyle"] = {
                "color": colors[depth % len(colors)],
                "borderColor": colors[depth % len(colors)]
            }
            node["label"] = {
                "fontSize": max(14 - depth * 2, 10)
            }
            if "children" in node:
                for child in node["children"]:
                    add_style(child, depth + 1)
            return node

        styled_data = add_style(mindmap_data.copy())

        return {
            "type": "tree",
            "data": [styled_data],
            "top": "5%",
            "left": "15%",
            "bottom": "5%",
            "right": "15%",
            "symbolSize": 12,
            "orient": "LR",  # 从左到右
            "label": {
                "position": "left",
                "verticalAlign": "middle",
                "align": "right",
                "fontSize": 14
            },
            "leaves": {
                "label": {
                    "position": "right",
                    "verticalAlign": "middle",
                    "align": "left"
                }
            },
            "expandAndCollapse": True,
            "initialTreeDepth": 3,
            "animationDuration": 550,
            "animationDurationUpdate": 750
        }

    def to_echarts_radial_tree(self, mindmap_data: Dict) -> Dict:
        """
        转换为ECharts径向树图配置（放射状思维导图）

        Args:
            mindmap_data: 思维导图树形数据

        Returns:
            Dict: ECharts径向树图配置
        """
        return {
            "type": "tree",
            "data": [mindmap_data],
            "top": "10%",
            "left": "10%",
            "bottom": "10%",
            "right": "10%",
            "symbolSize": 10,
            "layout": "radial",
            "label": {
                "fontSize": 12,
                "rotate": 0
            },
            "expandAndCollapse": True,
            "initialTreeDepth": 2,
            "animationDuration": 550,
            "animationDurationUpdate": 750
        }

    async def expand_entity(
        self,
        entity_name: str,
        entity_type: str,
        domain: str = "人工智能"
    ) -> Dict:
        """
        展开实体，获取更多相关信息

        Args:
            entity_name: 实体名称
            entity_type: 实体类型
            domain: 领域

        Returns:
            Dict: 实体详细信息
        """
        prompt = f"""请详细介绍"{entity_name}"这个{self.TYPE_LABELS.get(entity_type, entity_type)}。

领域：{domain}

请以JSON格式输出：
{{
    "definition": "定义（50字内）",
    "key_points": ["要点1", "要点2", "要点3"],
    "examples": ["示例1", "示例2"],
    "related_concepts": ["相关概念1", "相关概念2", "相关概念3"],
    "learning_tips": "学习建议（50字内）"
}}

只输出JSON，不要其他内容。"""

        try:
            response = await self.ai_service.chat_async(
                question=prompt,
                system_prompt="你是知识讲解专家，只输出JSON格式数据。"
            )

            # 处理返回值（可能是元组）
            if isinstance(response, tuple):
                response = response[0]

            response = normalize_llm_output(response)
            return self._parse_json_response(response)
        except Exception as e:
            print(f"展开实体失败: {e}")
            return {
                "definition": f"{entity_name}的定义",
                "key_points": [],
                "examples": [],
                "related_concepts": [],
                "learning_tips": ""
            }

    async def generate_learning_path(
        self,
        kg: KnowledgeGraph,
        target_entity: str
    ) -> List[str]:
        """
        基于知识图谱生成学习路径

        Args:
            kg: 知识图谱
            target_entity: 目标实体ID

        Returns:
            List[str]: 学习路径（实体ID列表）
        """
        # 找到目标实体
        target = None
        for e in kg.entities:
            if e.id == target_entity:
                target = e
                break

        if not target:
            return []

        # 找到所有前置知识
        prerequisites = []
        for r in kg.relations:
            if r.target == target_entity and r.type == RelationType.PREREQUISITE.value:
                prerequisites.append(r.source)
            if r.source == target_entity and r.type == RelationType.DEPENDS_ON.value:
                prerequisites.append(r.target)

        # 按重要性排序
        entity_map = {e.id: e for e in kg.entities}
        prerequisites.sort(
            key=lambda x: entity_map.get(x, Entity(id=x, name="", type="")).importance,
            reverse=True
        )

        # 构建学习路径
        path = prerequisites + [target_entity]
        return path


# 全局服务获取函数
def get_knowledge_graph_service(db: Session) -> KnowledgeGraphService:
    """获取知识图谱服务实例"""
    return KnowledgeGraphService(db)
