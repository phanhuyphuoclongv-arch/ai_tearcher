"""
Paper Search API Router
论文搜索相关的API路由
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from pydantic import BaseModel

from database import get_db
from models import User
from utils.auth import get_current_user
from services.paper_search_service import (
    get_paper_search_service, PaperResult, UnifiedPaperSearchService
)

router = APIRouter(prefix="/papers", tags=["论文搜索"])


# ==================== 请求/响应模型 ====================

class PaperSearchRequest(BaseModel):
    """论文搜索请求"""
    query: str
    limit: int = 10
    sources: Optional[List[str]] = None  # ['semantic_scholar', 'openalex', 'crossref', 'arxiv']
    year_from: Optional[int] = None
    year_to: Optional[int] = None
    open_access_only: bool = False
    min_citations: int = 0


class ClaimCitationRequest(BaseModel):
    """为声明查找引用请求"""
    claim: str
    limit: int = 5


class FormatCitationRequest(BaseModel):
    """格式化引用请求"""
    papers: List[Dict[str, Any]]
    style: str = "apa"  # apa, ieee, gbt7714, bibtex


class PaperResponse(BaseModel):
    """论文响应"""
    id: str
    title: str
    author: List[Dict[str, str]]
    issued: Optional[Dict[str, Any]] = None
    container_title: str = ""
    DOI: str = ""
    URL: str = ""
    abstract: str = ""
    source: str = ""
    citation_count: int = 0
    is_open_access: bool = False
    pdf_url: str = ""
    arxiv_id: str = ""
    relevance_score: float = 0.0
    matched_snippet: str = ""

    class Config:
        from_attributes = True


class SearchResponse(BaseModel):
    """搜索响应"""
    papers: List[Dict[str, Any]]
    total: int
    query: str
    sources_used: List[str]


# ==================== API 端点 ====================

@router.post("/search", response_model=SearchResponse, summary="搜索论文")
async def search_papers(
    request: PaperSearchRequest,
    current_user: User = Depends(get_current_user)
):
    """
    并行搜索多个学术数据源

    - **query**: 搜索关键词
    - **limit**: 每个数据源返回数量
    - **sources**: 数据源列表 (semantic_scholar/openalex/crossref/arxiv)
    - **year_from**: 起始年份
    - **year_to**: 结束年份
    - **open_access_only**: 仅开放获取
    - **min_citations**: 最小引用数
    """
    try:
        service = get_paper_search_service()
        papers = await service.search(
            query=request.query,
            limit=request.limit,
            sources=request.sources,
            year_from=request.year_from,
            year_to=request.year_to,
            open_access_only=request.open_access_only,
            min_citations=request.min_citations
        )

        sources_used = request.sources or ['semantic_scholar', 'openalex', 'arxiv']

        return SearchResponse(
            papers=[p.to_dict() for p in papers],
            total=len(papers),
            query=request.query,
            sources_used=sources_used
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")


@router.post("/find-citations", summary="为段落/声明查找引用")
async def find_citations_for_claim(
    request: ClaimCitationRequest,
    current_user: User = Depends(get_current_user)
):
    """
    为特定声明或段落查找相关论文引用

    - **claim**: 需要引用支持的声明/段落
    - **limit**: 返回数量
    """
    try:
        service = get_paper_search_service()
        papers = await service.find_citations_for_claim(
            claim=request.claim,
            limit=request.limit
        )

        return {
            "papers": [p.to_dict() for p in papers],
            "total": len(papers),
            "claim": request.claim
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"查找引用失败: {str(e)}")


@router.post("/format", summary="格式化引用")
async def format_citations(
    request: FormatCitationRequest,
    current_user: User = Depends(get_current_user)
):
    """
    将论文列表格式化为指定引用格式

    - **papers**: 论文列表 (CSL-JSON格式)
    - **style**: 引用格式 (apa/ieee/gbt7714/bibtex)
    """
    try:
        from services.paper_search_service import (
            PaperResult, CSLAuthor, CSLDate, CitationFormatter
        )

        formatter = CitationFormatter()
        formatted = []

        for paper_dict in request.papers:
            # 重建 PaperResult 对象
            authors = []
            for a in paper_dict.get("author", []):
                if isinstance(a, dict):
                    authors.append(CSLAuthor(
                        family=a.get("family", ""),
                        given=a.get("given", "")
                    ))

            issued = None
            issued_data = paper_dict.get("issued")
            if issued_data:
                if isinstance(issued_data, dict) and "date-parts" in issued_data:
                    parts = issued_data["date-parts"][0] if issued_data["date-parts"] else []
                    issued = CSLDate(
                        year=parts[0] if len(parts) > 0 else None,
                        month=parts[1] if len(parts) > 1 else None
                    )

            paper = PaperResult(
                id=paper_dict.get("id", ""),
                title=paper_dict.get("title", ""),
                author=authors,
                issued=issued,
                container_title=paper_dict.get("container-title", ""),
                volume=paper_dict.get("volume", ""),
                issue=paper_dict.get("issue", ""),
                page=paper_dict.get("page", ""),
                DOI=paper_dict.get("DOI", ""),
                URL=paper_dict.get("URL", ""),
                abstract=paper_dict.get("abstract", ""),
                source=paper_dict.get("source", ""),
                arxiv_id=paper_dict.get("arxiv_id", "")
            )

            if request.style == "apa":
                formatted.append(formatter.format_apa(paper))
            elif request.style == "ieee":
                formatted.append(formatter.format_ieee(paper))
            elif request.style == "gbt7714":
                formatted.append(formatter.format_gbt7714(paper))
            elif request.style == "bibtex":
                formatted.append(formatter.format_bibtex(paper))
            else:
                formatted.append(formatter.format_apa(paper))

        return {
            "formatted": formatted,
            "style": request.style,
            "count": len(formatted)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"格式化失败: {str(e)}")


@router.post("/export-bibtex", summary="导出BibTeX")
async def export_bibtex(
    papers: List[Dict[str, Any]] = Body(...),
    current_user: User = Depends(get_current_user)
):
    """导出论文列表为BibTeX格式"""
    try:
        from services.paper_search_service import (
            PaperResult, CSLAuthor, CSLDate, CitationFormatter
        )

        formatter = CitationFormatter()
        bibtex_entries = []

        for paper_dict in papers:
            authors = []
            for a in paper_dict.get("author", []):
                if isinstance(a, dict):
                    authors.append(CSLAuthor(
                        family=a.get("family", ""),
                        given=a.get("given", "")
                    ))

            issued = None
            issued_data = paper_dict.get("issued")
            if issued_data and isinstance(issued_data, dict):
                if "date-parts" in issued_data and issued_data["date-parts"]:
                    parts = issued_data["date-parts"][0]
                    issued = CSLDate(year=parts[0] if parts else None)

            paper = PaperResult(
                id=paper_dict.get("id", ""),
                title=paper_dict.get("title", ""),
                author=authors,
                issued=issued,
                container_title=paper_dict.get("container-title", ""),
                volume=paper_dict.get("volume", ""),
                issue=paper_dict.get("issue", ""),
                page=paper_dict.get("page", ""),
                DOI=paper_dict.get("DOI", ""),
                arxiv_id=paper_dict.get("arxiv_id", "")
            )

            bibtex_entries.append(formatter.format_bibtex(paper))

        return {
            "bibtex": "\n\n".join(bibtex_entries),
            "count": len(bibtex_entries)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"导出失败: {str(e)}")


@router.get("/doi/{doi:path}", summary="通过DOI获取论文")
async def get_paper_by_doi(
    doi: str,
    current_user: User = Depends(get_current_user)
):
    """通过DOI获取论文元数据"""
    try:
        service = get_paper_search_service()
        paper = await service.crossref_client.get_by_doi(doi)

        if not paper:
            raise HTTPException(status_code=404, detail="未找到该DOI对应的论文")

        return {"paper": paper.to_dict()}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")


@router.get("/citation-styles", summary="获取支持的引用格式")
async def get_citation_styles():
    """获取所有支持的引用格式"""
    return {
        "styles": [
            {"id": "apa", "name": "APA 7th Edition", "description": "美国心理学会格式"},
            {"id": "ieee", "name": "IEEE", "description": "电气电子工程师学会格式"},
            {"id": "gbt7714", "name": "GB/T 7714-2015", "description": "中国国家标准"},
            {"id": "bibtex", "name": "BibTeX", "description": "LaTeX引用格式"}
        ]
    }


# ==================== Citation Workflow API ====================

class ParagraphCitationRequest(BaseModel):
    """为段落查找引用请求"""
    paragraph: str
    paragraph_index: int = 0
    limit: int = 3


class DocumentCitationRequest(BaseModel):
    """文档引用处理请求"""
    paragraphs: List[str]
    citation_style: str = "gbt7714"
    papers_per_claim: int = 3
    auto_insert: bool = True


class AnalyzeParagraphRequest(BaseModel):
    """分析段落引用状态请求"""
    paragraphs: List[str]


@router.post("/workflow/find-for-paragraph", summary="为段落查找引用（一键找引用）")
async def find_citations_for_paragraph(
    request: ParagraphCitationRequest,
    current_user: User = Depends(get_current_user)
):
    """
    为单个段落查找引用候选（一键找引用功能）

    - **paragraph**: 段落文本
    - **paragraph_index**: 段落索引
    - **limit**: 返回数量（默认3篇）
    """
    try:
        from services.citation_agent_service import CitationWorkflow

        workflow = CitationWorkflow()
        candidates = await workflow.find_citations_for_paragraph(
            paragraph=request.paragraph,
            paragraph_index=request.paragraph_index,
            limit=request.limit
        )

        return {
            "candidates": [
                {
                    "paper": c.paper.to_dict(),
                    "match_score": c.match_score,
                    "evidence_snippet": c.evidence_snippet,
                    "claim_text": c.claim.text
                }
                for c in candidates
            ],
            "total": len(candidates),
            "paragraph_index": request.paragraph_index
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"查找引用失败: {str(e)}")


@router.post("/workflow/process-document", summary="处理文档引用")
async def process_document_citations(
    request: DocumentCitationRequest,
    current_user: User = Depends(get_current_user)
):
    """
    处理整个文档，自动添加引用

    - **paragraphs**: 段落列表
    - **citation_style**: 引用格式 (apa/ieee/gbt7714)
    - **papers_per_claim**: 每个声明搜索的论文数
    - **auto_insert**: 是否自动插入引用
    """
    try:
        from services.citation_agent_service import CitationWorkflow

        workflow = CitationWorkflow()
        result = await workflow.process_document(
            paragraphs=request.paragraphs,
            citation_style=request.citation_style,
            papers_per_claim=request.papers_per_claim,
            auto_insert=request.auto_insert
        )

        return {
            "modified_paragraphs": result.modified_paragraphs,
            "references": result.references,
            "citations": [
                {
                    "paragraph_index": c.paragraph_index,
                    "position": c.position,
                    "citation_number": c.citation_number,
                    "paper": c.paper.to_dict()
                }
                for c in result.citations
            ],
            "paragraph_analyses": [
                {
                    "index": a.index,
                    "citation_status": a.citation_status,
                    "citation_count": a.citation_count,
                    "claims_count": len(a.claims),
                    "needs_citation_count": sum(1 for c in a.claims if c.needs_citation)
                }
                for a in result.paragraph_analyses
            ],
            "quality_metrics": result.quality_metrics,
            "papers_used": [p.to_dict() for p in result.papers_used]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"处理文档失败: {str(e)}")


@router.post("/workflow/analyze-paragraphs", summary="分析段落引用状态")
async def analyze_paragraphs(
    request: AnalyzeParagraphRequest,
    current_user: User = Depends(get_current_user)
):
    """
    分析段落的引用状态（用于Evidence Rail显示）

    - **paragraphs**: 段落列表
    """
    try:
        from services.citation_agent_service import CitationWorkflow

        workflow = CitationWorkflow()
        analyses = await workflow.reviewer.review_document(
            paragraphs=request.paragraphs,
            existing_citations=[]
        )

        return {
            "analyses": [
                {
                    "index": a.index,
                    "citation_status": a.citation_status,
                    "citation_count": a.citation_count,
                    "claims": [
                        {
                            "text": c.text[:100] + "..." if len(c.text) > 100 else c.text,
                            "claim_type": c.claim_type,
                            "needs_citation": c.needs_citation,
                            "confidence": c.confidence
                        }
                        for c in a.claims
                    ]
                }
                for a in analyses
            ],
            "summary": {
                "total_paragraphs": len(analyses),
                "needs_citation": sum(1 for a in analyses if a.citation_status == "needs_citation"),
                "sufficient": sum(1 for a in analyses if a.citation_status == "sufficient"),
                "opinion": sum(1 for a in analyses if a.citation_status == "opinion")
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")
