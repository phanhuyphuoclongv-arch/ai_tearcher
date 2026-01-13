"""
Knowledge Graph API Router
知识图谱相关的API路由
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session
from typing import Optional, List, Dict, Any
from pydantic import BaseModel

from database import get_db
from models import User
from utils.auth import get_current_user
from config import settings
from services.knowledge_graph_service import (
    KnowledgeGraphService,
    get_knowledge_graph_service,
    EntityType,
    RelationType
)


router = APIRouter(prefix="/knowledge-graph", tags=["知识图谱"])


# ==================== 请求/响应模型 ====================

class ExtractRequest(BaseModel):
    """知识图谱抽取请求"""
    text: str
    domain: str = "人工智能"
    max_entities: int = 30


class MindmapRequest(BaseModel):
    """思维导图生成请求"""
    topic: str
    depth: int = 3
    domain: str = "人工智能"


class ExpandEntityRequest(BaseModel):
    """实体展开请求"""
    entity_name: str
    entity_type: str
    domain: str = "人工智能"


class GraphRAGRequest(BaseModel):
    """GraphRAG查询请求"""
    query: str
    course_id: Optional[int] = None


# ==================== 辅助函数 ====================

def check_knowledge_graph_enabled():
    """检查知识图谱功能是否启用"""
    if not getattr(settings, 'KNOWLEDGE_GRAPH_ENABLED', True):
        raise HTTPException(status_code=403, detail="知识图谱功能未启用")


# ==================== API端点 ====================

@router.post("/extract", summary="从文本抽取知识图谱")
async def extract_knowledge_graph(
    request: ExtractRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    从文本中抽取知识图谱

    - **text**: 输入文本（课程内容、文档等）
    - **domain**: 领域（默认：人工智能）
    - **max_entities**: 最大实体数量（默认30）

    返回ECharts格式的图谱数据
    """
    check_knowledge_graph_enabled()

    if not request.text or len(request.text.strip()) < 50:
        raise HTTPException(status_code=400, detail="文本内容太短，至少需要50个字符")

    try:
        kg_service = get_knowledge_graph_service(db)

        # 抽取知识图谱
        kg = await kg_service.extract_knowledge_graph(
            text=request.text,
            domain=request.domain,
            max_entities=request.max_entities
        )

        # 转换为ECharts格式
        echarts_data = kg_service.to_echarts_graph(kg)

        return {
            "success": True,
            "graph": echarts_data,
            "entity_count": len(kg.entities),
            "relation_count": len(kg.relations),
            "message": f"成功抽取 {len(kg.entities)} 个实体和 {len(kg.relations)} 条关系"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"知识图谱抽取失败: {str(e)}")


@router.post("/mindmap", summary="生成思维导图")
async def generate_mindmap(
    request: MindmapRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    生成思维导图

    - **topic**: 中心主题
    - **depth**: 层级深度（2-4，默认3）
    - **domain**: 领域（默认：人工智能）

    返回ECharts树图格式的数据
    """
    check_knowledge_graph_enabled()

    if not request.topic or len(request.topic.strip()) < 2:
        raise HTTPException(status_code=400, detail="请输入有效的主题")

    try:
        kg_service = get_knowledge_graph_service(db)

        # 生成思维导图
        mindmap = await kg_service.generate_mindmap(
            topic=request.topic,
            depth=request.depth,
            domain=request.domain
        )

        # 转换为ECharts树图格式
        echarts_tree = kg_service.to_echarts_tree(mindmap)
        echarts_radial = kg_service.to_echarts_radial_tree(mindmap)

        return {
            "success": True,
            "mindmap": mindmap,
            "echarts_tree": echarts_tree,
            "echarts_radial": echarts_radial,
            "message": f"成功生成 {request.topic} 的思维导图"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"思维导图生成失败: {str(e)}")


@router.get("/course/{course_id}", summary="获取课程知识图谱")
async def get_course_knowledge_graph(
    course_id: int,
    max_entities: int = Query(40, ge=10, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取/生成课程的知识图谱

    - **course_id**: 课程ID
    - **max_entities**: 最大实体数量（10-100，默认40）
    """
    check_knowledge_graph_enabled()

    try:
        kg_service = get_knowledge_graph_service(db)

        # 从课程文档生成知识图谱
        kg = await kg_service.generate_from_course(
            course_id=course_id,
            max_entities=max_entities
        )

        if not kg.entities:
            return {
                "success": False,
                "graph": {"nodes": [], "links": [], "categories": []},
                "entity_count": 0,
                "relation_count": 0,
                "message": "该课程暂无文档数据，无法生成知识图谱"
            }

        # 转换为ECharts格式
        echarts_data = kg_service.to_echarts_graph(kg)

        return {
            "success": True,
            "graph": echarts_data,
            "entity_count": len(kg.entities),
            "relation_count": len(kg.relations),
            "message": f"成功生成课程知识图谱"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取课程知识图谱失败: {str(e)}")


@router.post("/expand", summary="展开实体详情")
async def expand_entity(
    request: ExpandEntityRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    展开实体，获取详细信息

    - **entity_name**: 实体名称
    - **entity_type**: 实体类型
    - **domain**: 领域
    """
    check_knowledge_graph_enabled()

    try:
        kg_service = get_knowledge_graph_service(db)

        detail = await kg_service.expand_entity(
            entity_name=request.entity_name,
            entity_type=request.entity_type,
            domain=request.domain
        )

        return {
            "success": True,
            "entity_name": request.entity_name,
            "detail": detail,
            "message": "获取实体详情成功"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"展开实体失败: {str(e)}")


@router.get("", summary="获取知识图谱")
async def get_knowledge_graph(
    course_id: Optional[int] = Query(None, description="课程ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取知识图谱（兼容旧API）

    - **course_id**: 课程ID（可选）
    """
    check_knowledge_graph_enabled()

    try:
        print(f"[KG API] 获取知识图谱，course_id: {course_id}")
        kg_service = get_knowledge_graph_service(db)

        if course_id:
            print(f"[KG API] 开始生成课程知识图谱...")
            kg = await kg_service.generate_from_course(course_id=course_id)
            print(f"[KG API] 生成完成，实体数: {len(kg.entities)}, 关系数: {len(kg.relations)}")
        else:
            # 返回空图谱
            return {
                "nodes": [],
                "edges": [],
                "message": "请选择课程或提供文本内容"
            }

        echarts_data = kg_service.to_echarts_graph(kg)

        return {
            "nodes": echarts_data.get("nodes", []),
            "edges": echarts_data.get("links", []),
            "categories": echarts_data.get("categories", []),
            "typeLabels": echarts_data.get("typeLabels", {}),
            "relationLabels": echarts_data.get("relationLabels", {})
        }

    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        print(f"[KG API ERROR] 获取知识图谱失败: {str(e)}")
        print(f"[KG API ERROR] 详细错误:\n{error_detail}")
        raise HTTPException(status_code=500, detail=f"获取知识图谱失败: {str(e)}")


@router.get("/search", summary="搜索知识图谱实体")
async def search_entities(
    query: str = Query(..., min_length=1, description="搜索关键词"),
    course_id: Optional[int] = Query(None, description="课程ID"),
    limit: int = Query(10, ge=1, le=50, description="返回数量"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    搜索知识图谱中的实体

    - **query**: 搜索关键词
    - **course_id**: 课程ID（可选）
    - **limit**: 返回数量（1-50，默认10）
    """
    check_knowledge_graph_enabled()

    # 简单实现：基于关键词匹配
    # 实际应用中可以使用向量搜索或全文搜索
    try:
        kg_service = get_knowledge_graph_service(db)

        if course_id:
            kg = await kg_service.generate_from_course(course_id=course_id)
        else:
            return []

        # 过滤匹配的实体
        query_lower = query.lower()
        matched = [
            {
                "id": e.id,
                "name": e.name,
                "type": e.type,
                "description": e.description,
                "importance": e.importance
            }
            for e in kg.entities
            if query_lower in e.name.lower() or query_lower in e.description.lower()
        ][:limit]

        return matched

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")


@router.post("/query", summary="GraphRAG智能查询")
async def graph_rag_query(
    request: GraphRAGRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    基于知识图谱的智能问答（GraphRAG）

    - **query**: 查询问题
    - **course_id**: 课程ID（可选）
    """
    check_knowledge_graph_enabled()

    if not request.query or len(request.query.strip()) < 2:
        raise HTTPException(status_code=400, detail="请输入有效的问题")

    try:
        from services.ai_service import AIService
        ai_service = AIService()

        # 构建上下文
        context = ""
        if request.course_id:
            kg_service = get_knowledge_graph_service(db)
            kg = await kg_service.generate_from_course(course_id=request.course_id)

            if kg.entities:
                # 构建知识图谱上下文
                entities_text = "\n".join([
                    f"- {e.name}({e.type}): {e.description}"
                    for e in kg.entities[:20]
                ])
                relations_text = "\n".join([
                    f"- {r.source} --[{r.type}]--> {r.target}"
                    for r in kg.relations[:30]
                ])
                context = f"""
知识图谱实体：
{entities_text}

知识图谱关系：
{relations_text}
"""

        # 调用AI回答
        prompt = f"""基于以下知识图谱信息回答问题。

{context if context else "（暂无知识图谱上下文）"}

问题：{request.query}

请给出准确、专业的回答。如果知识图谱中有相关信息，请引用。"""

        answer = await ai_service.chat_async(
            question=prompt,
            system_prompt="你是一位专业的AI助教，擅长基于知识图谱回答问题。"
        )

        return {
            "success": True,
            "query": request.query,
            "answer": answer,
            "has_context": bool(context)
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")


@router.get("/types", summary="获取实体和关系类型")
async def get_types(
    current_user: User = Depends(get_current_user)
):
    """
    获取所有实体类型和关系类型

    用于前端显示图例
    """
    kg_service = KnowledgeGraphService(None)

    return {
        "entity_types": [
            {"value": t.value, "label": kg_service.TYPE_LABELS.get(t.value, t.value),
             "color": kg_service.TYPE_COLORS.get(t.value, "#999")}
            for t in EntityType
        ],
        "relation_types": [
            {"value": t.value, "label": kg_service.RELATION_LABELS.get(t.value, t.value),
             "color": kg_service.RELATION_COLORS.get(t.value, "#999")}
            for t in RelationType
        ]
    }
