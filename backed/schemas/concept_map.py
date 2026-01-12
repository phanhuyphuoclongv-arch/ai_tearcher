"""
Concept Map Schemas
概念地图相关的请求/响应模型
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


class RebuildConceptMapRequest(BaseModel):
    """重建概念地图请求"""
    course_id: Optional[int] = Field(None, description="课程ID（可选）")
    chapter_id: Optional[int] = Field(None, description="章节ID（可选）")
    max_nodes: int = Field(20, ge=10, le=200, description="最大节点数量")
    strategy: str = Field("cooccur", description="构建策略：cooccur（共现）")

    class Config:
        json_schema_extra = {
            "example": {
                "course_id": 1,
                "chapter_id": None,
                "max_nodes": 20,
                "strategy": "cooccur"
            }
        }


class RebuildConceptMapResponse(BaseModel):
    """重建概念地图响应"""
    nodes_count: int = Field(..., description="节点数量")
    edges_count: int = Field(..., description="边数量")
    trace_id: str = Field(..., description="追踪ID")
    message: str = Field(..., description="响应消息")


class ConceptNodeSchema(BaseModel):
    """概念节点"""
    id: int = Field(..., description="节点ID")
    name: str = Field(..., description="概念名称")
    frequency: int = Field(..., description="出现频率")
    importance: float = Field(..., description="重要性得分")


class ConceptEdgeSchema(BaseModel):
    """概念边"""
    source_id: int = Field(..., description="源节点ID")
    target_id: int = Field(..., description="目标节点ID")
    weight: float = Field(..., description="边权重")
    cooccur_count: int = Field(..., description="共现次数")


class ConceptMapGraphResponse(BaseModel):
    """概念地图图结构响应"""
    nodes: List[ConceptNodeSchema] = Field(..., description="节点列表")
    edges: List[ConceptEdgeSchema] = Field(..., description="边列表")
    trace_id: str = Field(..., description="追踪ID")
    message: str = Field(..., description="响应消息")


class CitationSchema(BaseModel):
    """引用来源"""
    doc_id: int = Field(..., description="文档ID")
    source: str = Field(..., description="来源文档名称")
    page: Optional[int] = Field(None, description="页码")
    snippet: str = Field(..., description="引用片段")
    score: float = Field(..., description="相关度得分")


class ConceptNodeDetailResponse(BaseModel):
    """概念节点详情响应"""
    id: int = Field(..., description="节点ID")
    name: str = Field(..., description="概念名称")
    definition: str = Field(..., description="概念定义")
    misconceptions: List[str] = Field(..., description="常见误区")
    example_questions: List[str] = Field(..., description="示例问题")
    citations: List[CitationSchema] = Field(..., description="引用来源")
    trace_id: str = Field(..., description="追踪ID")
    message: str = Field(..., description="响应消息")
