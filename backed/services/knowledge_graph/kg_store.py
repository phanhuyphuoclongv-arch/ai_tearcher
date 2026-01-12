"""
Knowledge Graph Store - 知识图谱存储服务
负责知识图谱的持久化存储和查询
"""
import logging
import uuid
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from .kg_builder import Entity, Relation, EntityType, RelationType

logger = logging.getLogger(__name__)


class KnowledgeGraphStore:
    """
    知识图谱存储服务

    负责将抽取的实体和关系存储到数据库，并提供查询接口
    """

    def __init__(self, db: Session):
        """
        初始化存储服务

        Args:
            db: 数据库Session
        """
        self.db = db

    def save_entities(
        self,
        entities: List[Entity],
        course_id: Optional[int] = None,
        chapter_id: Optional[int] = None
    ) -> Dict[str, int]:
        """
        保存实体到数据库

        Args:
            entities: 实体列表
            course_id: 课程ID
            chapter_id: 章节ID

        Returns:
            实体名称到数据库ID的映射
        """
        from models import ConceptNode

        entity_id_map = {}

        for entity in entities:
            # 检查是否已存在
            existing = self.db.query(ConceptNode).filter(
                ConceptNode.name == entity.name,
                ConceptNode.course_id == course_id
            ).first()

            if existing:
                entity_id_map[entity.name] = existing.id
                # 更新描述（如果有新的）
                if entity.description and not existing.description:
                    existing.description = entity.description
            else:
                # 创建新节点
                node = ConceptNode(
                    name=entity.name,
                    entity_type=entity.type.value,
                    description=entity.description,
                    frequency=1,
                    importance=0.5,
                    course_id=course_id,
                    chapter_id=chapter_id
                )
                self.db.add(node)
                self.db.flush()
                entity_id_map[entity.name] = node.id

        self.db.commit()
        logger.info(f"Saved {len(entity_id_map)} entities")
        return entity_id_map

    def save_relations(
        self,
        relations: List[Relation],
        entity_id_map: Dict[str, int]
    ) -> int:
        """
        保存关系到数据库

        Args:
            relations: 关系列表
            entity_id_map: 实体名称到ID的映射

        Returns:
            保存的关系数量
        """
        from models import ConceptEdge

        saved_count = 0

        for relation in relations:
            source_id = entity_id_map.get(relation.source_name)
            target_id = entity_id_map.get(relation.target_name)

            if not source_id or not target_id:
                continue

            # 检查是否已存在
            existing = self.db.query(ConceptEdge).filter(
                ConceptEdge.source_id == source_id,
                ConceptEdge.target_id == target_id
            ).first()

            if existing:
                # 更新权重
                existing.weight = min(1.0, existing.weight + 0.1)
                existing.cooccur_count += 1
            else:
                edge = ConceptEdge(
                    source_id=source_id,
                    target_id=target_id,
                    relation_type=relation.relation_type.value,
                    weight=relation.weight,
                    cooccur_count=1,
                    description=relation.description
                )
                self.db.add(edge)
                saved_count += 1

        self.db.commit()
        logger.info(f"Saved {saved_count} relations")
        return saved_count

    def get_entity_by_name(
        self,
        name: str,
        course_id: Optional[int] = None
    ) -> Optional[Dict[str, Any]]:
        """根据名称获取实体"""
        from models import ConceptNode

        query = self.db.query(ConceptNode).filter(
            ConceptNode.name.ilike(f"%{name}%")
        )
        if course_id:
            query = query.filter(ConceptNode.course_id == course_id)

        node = query.first()
        if node:
            return {
                "id": node.id,
                "name": node.name,
                "type": node.entity_type,
                "description": node.description,
                "importance": node.importance
            }
        return None

    def get_related_entities(
        self,
        entity_id: int,
        hops: int = 1,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """
        获取相关实体（多跳查询）

        Args:
            entity_id: 实体ID
            hops: 跳数（1表示直接相关，2表示间接相关）
            limit: 返回数量限制

        Returns:
            相关实体列表
        """
        from models import ConceptNode, ConceptEdge

        related_ids = set()
        current_ids = {entity_id}

        for _ in range(hops):
            # 查找当前层的相关节点
            edges = self.db.query(ConceptEdge).filter(
                or_(
                    ConceptEdge.source_id.in_(current_ids),
                    ConceptEdge.target_id.in_(current_ids)
                )
            ).all()

            next_ids = set()
            for edge in edges:
                if edge.source_id not in current_ids:
                    next_ids.add(edge.source_id)
                if edge.target_id not in current_ids:
                    next_ids.add(edge.target_id)

            related_ids.update(next_ids)
            current_ids = next_ids

            if not current_ids:
                break

        # 排除原始实体
        related_ids.discard(entity_id)

        if not related_ids:
            return []

        # 获取实体详情
        nodes = self.db.query(ConceptNode).filter(
            ConceptNode.id.in_(list(related_ids)[:limit])
        ).all()

        return [
            {
                "id": n.id,
                "name": n.name,
                "type": n.entity_type,
                "description": n.description,
                "importance": n.importance
            }
            for n in nodes
        ]

    def find_path(
        self,
        source_id: int,
        target_id: int,
        max_depth: int = 3
    ) -> Optional[List[Dict[str, Any]]]:
        """
        查找两个实体之间的路径

        Args:
            source_id: 源实体ID
            target_id: 目标实体ID
            max_depth: 最大搜索深度

        Returns:
            路径（实体和关系列表）
        """
        from models import ConceptNode, ConceptEdge
        from collections import deque

        if source_id == target_id:
            return []

        # BFS查找路径
        queue = deque([(source_id, [source_id])])
        visited = {source_id}

        while queue:
            current_id, path = queue.popleft()

            if len(path) > max_depth:
                continue

            # 获取相邻节点
            edges = self.db.query(ConceptEdge).filter(
                or_(
                    ConceptEdge.source_id == current_id,
                    ConceptEdge.target_id == current_id
                )
            ).all()

            for edge in edges:
                next_id = edge.target_id if edge.source_id == current_id else edge.source_id

                if next_id == target_id:
                    # 找到路径
                    full_path = path + [next_id]
                    return self._build_path_result(full_path)

                if next_id not in visited:
                    visited.add(next_id)
                    queue.append((next_id, path + [next_id]))

        return None

    def _build_path_result(self, path_ids: List[int]) -> List[Dict[str, Any]]:
        """构建路径结果"""
        from models import ConceptNode, ConceptEdge

        result = []
        nodes = {n.id: n for n in self.db.query(ConceptNode).filter(
            ConceptNode.id.in_(path_ids)
        ).all()}

        for i, node_id in enumerate(path_ids):
            node = nodes.get(node_id)
            if node:
                result.append({
                    "type": "entity",
                    "id": node.id,
                    "name": node.name
                })

            if i < len(path_ids) - 1:
                # 查找边
                edge = self.db.query(ConceptEdge).filter(
                    or_(
                        and_(ConceptEdge.source_id == path_ids[i],
                             ConceptEdge.target_id == path_ids[i + 1]),
                        and_(ConceptEdge.source_id == path_ids[i + 1],
                             ConceptEdge.target_id == path_ids[i])
                    )
                ).first()

                if edge:
                    result.append({
                        "type": "relation",
                        "relation_type": edge.relation_type,
                        "weight": edge.weight
                    })

        return result

    def get_subgraph(
        self,
        center_id: int,
        radius: int = 2,
        max_nodes: int = 50
    ) -> Dict[str, Any]:
        """
        获取以某实体为中心的子图

        Args:
            center_id: 中心实体ID
            radius: 半径（跳数）
            max_nodes: 最大节点数

        Returns:
            子图（节点和边）
        """
        from models import ConceptNode, ConceptEdge

        # 收集节点
        node_ids = {center_id}
        current_layer = {center_id}

        for _ in range(radius):
            edges = self.db.query(ConceptEdge).filter(
                or_(
                    ConceptEdge.source_id.in_(current_layer),
                    ConceptEdge.target_id.in_(current_layer)
                )
            ).all()

            next_layer = set()
            for edge in edges:
                next_layer.add(edge.source_id)
                next_layer.add(edge.target_id)

            next_layer -= node_ids
            node_ids.update(next_layer)
            current_layer = next_layer

            if len(node_ids) >= max_nodes:
                break

        # 获取节点
        nodes = self.db.query(ConceptNode).filter(
            ConceptNode.id.in_(list(node_ids)[:max_nodes])
        ).all()

        node_ids = {n.id for n in nodes}

        # 获取边
        edges = self.db.query(ConceptEdge).filter(
            and_(
                ConceptEdge.source_id.in_(node_ids),
                ConceptEdge.target_id.in_(node_ids)
            )
        ).all()

        return {
            "nodes": [
                {
                    "id": n.id,
                    "name": n.name,
                    "type": n.entity_type,
                    "importance": n.importance
                }
                for n in nodes
            ],
            "edges": [
                {
                    "source": e.source_id,
                    "target": e.target_id,
                    "type": e.relation_type,
                    "weight": e.weight
                }
                for e in edges
            ]
        }

    def search_entities(
        self,
        query: str,
        course_id: Optional[int] = None,
        entity_type: Optional[str] = None,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """搜索实体"""
        from models import ConceptNode

        q = self.db.query(ConceptNode).filter(
            ConceptNode.name.ilike(f"%{query}%")
        )

        if course_id:
            q = q.filter(ConceptNode.course_id == course_id)
        if entity_type:
            q = q.filter(ConceptNode.entity_type == entity_type)

        nodes = q.order_by(ConceptNode.importance.desc()).limit(limit).all()

        return [
            {
                "id": n.id,
                "name": n.name,
                "type": n.entity_type,
                "description": n.description,
                "importance": n.importance
            }
            for n in nodes
        ]


def get_kg_store(db: Session) -> KnowledgeGraphStore:
    """获取知识图谱存储服务实例"""
    return KnowledgeGraphStore(db)
