"""
Concept Map API Router
概念地图相关的API路由
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Path
from sqlalchemy.orm import Session
from sqlalchemy import inspect, text
from typing import Optional
from uuid import uuid4
from datetime import datetime

from database import get_db
from models import User
from schemas.concept_map import (
    RebuildConceptMapRequest,
    RebuildConceptMapResponse,
    ConceptMapGraphResponse,
    ConceptNodeDetailResponse
)
from services.concept_map_service import ConceptMapService
from utils.auth import get_current_user
from config import settings


router = APIRouter(prefix="/concept-map", tags=["概念地图"])


def check_concept_map_feature_enabled():
    """检查概念地图功能是否启用"""
    if not getattr(settings, 'CONCEPT_MAP_ENABLED', True):
        raise HTTPException(status_code=403, detail="概念地图功能未启用")


@router.post("/rebuild", response_model=RebuildConceptMapResponse, summary="重建概念地图")
async def rebuild_concept_map(
    request: RebuildConceptMapRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    重建概念地图

    - **course_id**: 课程ID（可选，用于限定范围）
    - **chapter_id**: 章节ID（可选，用于限定范围）
    - **max_nodes**: 最大节点数量（默认20，范围5-50）
    - **strategy**: 构建策略（目前仅支持cooccur）

    返回：
    - **nodes_count**: 节点数量
    - **edges_count**: 边数量
    - **trace_id**: 追踪ID
    """
    check_concept_map_feature_enabled()

    try:
        concept_map_service = ConceptMapService(db)
        nodes_count, edges_count, trace_id = concept_map_service.rebuild_concept_map(
            course_id=request.course_id,
            chapter_id=request.chapter_id,
            max_nodes=request.max_nodes,
            strategy=request.strategy
        )

        return RebuildConceptMapResponse(
            nodes_count=nodes_count,
            edges_count=edges_count,
            trace_id=trace_id,
            message=f"概念地图重建成功：{nodes_count}个节点，{edges_count}条边"
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"重建概念地图失败: {str(e)}")


@router.get("", response_model=ConceptMapGraphResponse, summary="获取概念地图")
async def get_concept_map(
    course_id: Optional[int] = Query(None, description="课程ID"),
    chapter_id: Optional[int] = Query(None, description="章节ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取概念地图图结构

    - **course_id**: 课程ID（可选，用于限定范围）
    - **chapter_id**: 章节ID（可选，用于限定范围）

    返回：
    - **nodes**: 节点列表（id, name, frequency, importance）
    - **edges**: 边列表（source_id, target_id, weight, cooccur_count）
    - **trace_id**: 追踪ID
    """
    check_concept_map_feature_enabled()

    try:
        concept_map_service = ConceptMapService(db)
        nodes, edges, trace_id = concept_map_service.get_concept_map_graph(
            course_id=course_id,
            chapter_id=chapter_id
        )

        return ConceptMapGraphResponse(
            nodes=nodes,
            edges=edges,
            trace_id=trace_id,
            message="获取概念地图成功"
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取概念地图失败: {str(e)}")


@router.get("/node/{node_id}", response_model=ConceptNodeDetailResponse, summary="获取节点详情")
async def get_node_detail(
    node_id: int = Path(..., description="节点ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取概念节点详情（使用LLM生成）

    - **node_id**: 节点ID

    返回：
    - **id**: 节点ID
    - **name**: 概念名称
    - **definition**: 概念定义
    - **misconceptions**: 常见误区列表
    - **example_questions**: 示例问题列表
    - **citations**: 引用来源列表
    - **trace_id**: 追踪ID
    """
    check_concept_map_feature_enabled()

    try:
        concept_map_service = ConceptMapService(db)
        node_detail, trace_id = concept_map_service.get_node_detail(node_id)

        return ConceptNodeDetailResponse(
            **node_detail,
            trace_id=trace_id,
            message="获取节点详情成功"
        )

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取节点详情失败: {str(e)}")


def _pick_col(cols, candidates):
    """从真实表字段中挑选一个可用列名"""
    for c in candidates:
        if c in cols:
            return c
    return None


@router.post("/seed-sample", summary="生成示例数据（仅用于演示/测试）")
async def seed_sample_chunks(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    生成示例 chunk 数据用于演示概念地图功能

    注意：此接口仅在 SEED_ENABLED=true 时可用
    """
    if not settings.SEED_ENABLED:
        raise HTTPException(status_code=403, detail="SEED_ENABLED is false")

    check_concept_map_feature_enabled()

    try:
        # 反射 document_chunk 表结构
        insp = inspect(db.bind)
        tables = insp.get_table_names()
        if "document_chunk" not in tables:
            raise HTTPException(
                status_code=500,
                detail="document_chunk table not found (migration missing?)"
            )

        cols = [c["name"] for c in insp.get_columns("document_chunk")]

        # 尝试找到常见字段名（兼容不同实现）
        col_content = _pick_col(cols, ["content", "text", "chunk_text", "chunk_content", "snippet"])
        col_source = _pick_col(cols, ["source", "doc_name", "document_name", "file_name"])
        col_page = _pick_col(cols, ["page", "page_number"])
        col_index = _pick_col(cols, ["chunk_index", "idx", "index"])
        col_meta = _pick_col(cols, ["metadata_json", "metadata", "meta_json"])
        col_trace = _pick_col(cols, ["trace_id", "trace"])
        col_created = _pick_col(cols, ["created_at", "create_time", "created_time"])
        col_doc_id = _pick_col(cols, ["doc_id"])
        col_chunk_id = _pick_col(cols, ["chunk_id"])

        if not col_content:
            raise HTTPException(
                status_code=500,
                detail=f"document_chunk missing content column. Existing columns: {cols}"
            )

        # 如果表里已经有数据，就不要重复插入
        existing_count = db.execute(text("SELECT COUNT(1) FROM document_chunk")).scalar() or 0
        if existing_count > 0:
            return {
                "inserted": 0,
                "message": f"document_chunk already has data: {existing_count} rows"
            }

        now = datetime.utcnow()
        trace = str(uuid4())

        # 示例 chunk（12条，足够建图）
        samples = [
            ("sample_rag.md", 1, "RAG（检索增强生成）= Retriever + LLM。通过检索外部知识作为证据，降低幻觉。典型链路：query rewrite→检索→重排→压缩→生成→引用。"),
            ("sample_embedding.md", 1, "Embedding 将文本映射到向量空间，用于语义相似度检索。向量检索擅长语义匹配，但对精确关键词/符号可能不如 BM25。"),
            ("sample_vector_db.md", 1, "向量数据库存储 embedding 并支持近似最近邻检索（ANN）。常见能力：metadata 过滤、topK、混合检索。"),
            ("sample_bm25.md", 2, "BM25 是关键词检索算法，基于词频与逆文档频率。混合检索（BM25+向量）常用于提升召回与精确度。"),
            ("sample_rerank.md", 2, "Rerank（重排）对 topK 候选证据二次排序，可用 cross-encoder 或 LLM 打分，把真正相关的证据排到前面。"),
            ("sample_chunking.md", 2, "Chunk 策略影响 RAG：太短信息不足，太长噪声多。常用：按段落+滑窗重叠，并保存来源、页码、章节等 metadata。"),
            ("sample_faithfulness.md", 3, "Faithfulness（忠实度）衡量答案是否被引用证据支持。可用 proxy：答案句子与证据片段一致性、引用覆盖关键断言。"),
            ("sample_eval.md", 3, "RAG 评测指标：hit@k/Recall@k（检索命中）、citation_rate（引用率）、latency（延迟）、faithfulness（忠实度）。"),
            ("sample_injection.md", 4, "Prompt Injection：文档/用户输入含恶意指令如忽略系统。防护：过滤注入模式、对检索片段加安全前缀、答案必须基于证据。"),
            ("sample_agent.md", 4, "Agent 能规划并调用工具完成任务：识别意图→检索→出题→批改→更新学习画像→推荐复习路径。"),
            ("sample_langgraph.md", 5, "LangGraph 适合把 Agent 做成状态机：节点=步骤，边=条件流转，支持可追踪、可恢复、可测试。"),
            ("sample_memory.md", 5, "Memory 不只是聊天记录，更是可控长期记忆：薄弱点、掌握度、偏好、错题。用于个性化推荐与复习计划。"),
        ]

        inserted = 0
        for i, (src, page, content) in enumerate(samples):
            row = {}

            # 必填：内容
            row[col_content] = content

            # 必填字段 - 直接使用已知的列名（不依赖反射）
            row["doc_id"] = 0  # 虚拟文档ID
            row["chunk_id"] = i  # 使用索引作为chunk_id
            row["source_name"] = src  # 文件名

            # 可选：来源/页码/索引/元数据/trace/时间
            if col_source: row[col_source] = src
            if col_page: row[col_page] = page
            if col_index: row[col_index] = i
            if col_trace: row[col_trace] = trace
            if col_created: row[col_created] = now

            if col_meta:
                # 兼容 JSON/Text：统一存字符串最稳
                row[col_meta] = f'{{"seed":true,"topic":"agentic_rag","source":"{src}"}}'

            # 动态拼 INSERT
            col_names = list(row.keys())
            placeholders = [f":{c}" for c in col_names]
            sql = f"INSERT INTO document_chunk ({', '.join(col_names)}) VALUES ({', '.join(placeholders)})"
            db.execute(text(sql), row)
            inserted += 1

        db.commit()
        return {
            "inserted": inserted,
            "trace_id": trace,
            "message": f"成功插入 {inserted} 条示例数据，现在可以重建概念地图了"
        }

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"生成示例数据失败: {str(e)}")
