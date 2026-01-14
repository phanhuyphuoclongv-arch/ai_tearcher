"""
Document Export API Router
文档导出相关的API路由
"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from typing import List, Dict, Any, Optional
from pydantic import BaseModel

from models import User
from utils.auth import get_current_user
from services.document_export_service import DocumentExportService

router = APIRouter(prefix="/export", tags=["文档导出"])


# ==================== 请求模型 ====================

class ExportRequest(BaseModel):
    """导出请求"""
    title: str
    author: str = ""
    summary: str = ""
    blocks: List[Dict[str, Any]]
    citations: List[Dict[str, Any]] = []
    citation_style: str = "gbt7714"


class LaTeXExportRequest(ExportRequest):
    """LaTeX导出请求"""
    template: str = "article"  # article, report, book


# ==================== API 端点 ====================

@router.post("/markdown", summary="导出为Markdown")
async def export_markdown(
    request: ExportRequest,
    current_user: User = Depends(get_current_user)
):
    """
    导出文档为Markdown格式

    返回Markdown文本内容
    """
    try:
        print(f"[导出] Markdown导出请求: title={request.title}, blocks={len(request.blocks)}, citations={len(request.citations)}")
        service = DocumentExportService()
        content = service.export_to_markdown(
            title=request.title,
            summary=request.summary,
            blocks=request.blocks,
            citations=request.citations,
            citation_style=request.citation_style
        )
        print(f"[导出] Markdown生成成功, 长度={len(content)}")

        # 使用URL编码处理文件名中的特殊字符
        from urllib.parse import quote
        safe_filename = quote(request.title, safe='')

        return Response(
            content=content.encode('utf-8'),
            media_type="text/markdown; charset=utf-8",
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{safe_filename}.md"
            }
        )
    except Exception as e:
        import traceback
        print(f"[导出] Markdown导出失败: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"导出Markdown失败: {str(e)}")


@router.post("/latex", summary="导出为LaTeX")
async def export_latex(
    request: LaTeXExportRequest,
    current_user: User = Depends(get_current_user)
):
    """
    导出文档为LaTeX格式

    返回.tex文件内容
    """
    try:
        print(f"[导出] LaTeX导出请求: title={request.title}, blocks={len(request.blocks)}")
        service = DocumentExportService()
        content = service.export_to_latex(
            title=request.title,
            author=request.author,
            summary=request.summary,
            blocks=request.blocks,
            citations=request.citations,
            template=request.template
        )
        print(f"[导出] LaTeX生成成功, 长度={len(content)}")

        from urllib.parse import quote
        safe_filename = quote(request.title, safe='')

        return Response(
            content=content.encode('utf-8'),
            media_type="application/x-latex; charset=utf-8",
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{safe_filename}.tex"
            }
        )
    except Exception as e:
        import traceback
        print(f"[导出] LaTeX导出失败: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"导出LaTeX失败: {str(e)}")


@router.post("/html", summary="导出为HTML")
async def export_html(
    request: ExportRequest,
    current_user: User = Depends(get_current_user)
):
    """
    导出文档为HTML格式

    返回完整的HTML文档
    """
    try:
        print(f"[导出] HTML导出请求: title={request.title}, blocks={len(request.blocks)}")
        service = DocumentExportService()
        content = service.export_to_html(
            title=request.title,
            summary=request.summary,
            blocks=request.blocks,
            citations=request.citations,
            include_styles=True
        )
        print(f"[导出] HTML生成成功, 长度={len(content)}")

        from urllib.parse import quote
        safe_filename = quote(request.title, safe='')

        return Response(
            content=content.encode('utf-8'),
            media_type="text/html; charset=utf-8",
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{safe_filename}.html"
            }
        )
    except Exception as e:
        import traceback
        print(f"[导出] HTML导出失败: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"导出HTML失败: {str(e)}")


@router.post("/word", summary="导出为Word文档")
async def export_word(
    request: ExportRequest,
    current_user: User = Depends(get_current_user)
):
    """
    导出文档为Word格式(.docx)

    通过HTML转换生成Word文档
    """
    try:
        print(f"[导出] Word导出请求: title={request.title}, blocks={len(request.blocks)}")
        from urllib.parse import quote
        safe_filename = quote(request.title, safe='')

        service = DocumentExportService()

        # 先生成HTML
        html_content = service.export_to_html(
            title=request.title,
            summary=request.summary,
            blocks=request.blocks,
            citations=request.citations,
            include_styles=True
        )

        # 尝试使用python-docx生成真正的Word文档
        try:
            from docx import Document
            from docx.shared import Inches, Pt
            from docx.enum.text import WD_ALIGN_PARAGRAPH
            import io

            doc = Document()

            # 添加标题
            title_para = doc.add_heading(request.title, 0)
            title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

            # 添加摘要
            if request.summary:
                doc.add_paragraph()
                summary_para = doc.add_paragraph(request.summary)
                summary_para.style = 'Quote'

            # 处理内容块
            for block in request.blocks:
                block_type = block.get("type", "paragraph")
                content = block.get("content", "") or ""

                if block_type == "heading":
                    level = min(block.get("level", 2), 9)  # Word最多支持9级标题
                    doc.add_heading(content, level)
                elif block_type == "paragraph":
                    if content:
                        para = doc.add_paragraph(content)
                        para.paragraph_format.first_line_indent = Pt(24)
                elif block_type == "code":
                    if content:
                        code_para = doc.add_paragraph(content)
                        code_para.style = 'No Spacing'
                elif block_type == "quote":
                    if content:
                        quote_para = doc.add_paragraph(content)
                        quote_para.style = 'Quote'
                elif block_type == "list":
                    if content:
                        for item in content.split("\n"):
                            if item.strip():
                                doc.add_paragraph(item.strip(), style='List Bullet')

            # 添加参考文献
            if request.citations:
                doc.add_heading("参考文献", 1)
                for idx, cite in enumerate(request.citations, 1):
                    paper = cite.get("paper", cite)
                    title = paper.get("title", cite.get("source", "未知"))
                    doc.add_paragraph(f"[{idx}] {title}")

            # 保存到内存
            buffer = io.BytesIO()
            doc.save(buffer)
            buffer.seek(0)

            print(f"[导出] Word生成成功")

            return Response(
                content=buffer.getvalue(),
                media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                headers={
                    "Content-Disposition": f"attachment; filename*=UTF-8''{safe_filename}.docx"
                }
            )

        except ImportError as ie:
            print(f"[导出] python-docx未安装，使用HTML格式: {ie}")
            # 如果没有python-docx，返回HTML格式（可用Word打开）
            return Response(
                content=html_content.encode('utf-8'),
                media_type="application/msword",
                headers={
                    "Content-Disposition": f"attachment; filename*=UTF-8''{safe_filename}.doc"
                }
            )

    except Exception as e:
        import traceback
        print(f"[导出] Word导出失败: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"导出Word失败: {str(e)}")


@router.get("/formats", summary="获取支持的导出格式")
async def get_export_formats():
    """获取支持的导出格式列表"""
    return {
        "formats": [
            {
                "id": "markdown",
                "name": "Markdown",
                "extension": ".md",
                "description": "通用Markdown格式，适合博客发布"
            },
            {
                "id": "html",
                "name": "HTML",
                "extension": ".html",
                "description": "网页格式，可直接在浏览器查看"
            },
            {
                "id": "word",
                "name": "Word文档",
                "extension": ".docx",
                "description": "Microsoft Word格式，适合编辑和打印"
            },
            {
                "id": "latex",
                "name": "LaTeX",
                "extension": ".tex",
                "description": "学术论文格式，适合期刊投稿"
            }
        ],
        "citation_styles": [
            {"id": "gbt7714", "name": "GB/T 7714", "description": "中国国家标准"},
            {"id": "apa", "name": "APA 7th", "description": "美国心理学会格式"},
            {"id": "ieee", "name": "IEEE", "description": "电气电子工程师学会格式"}
        ],
        "latex_templates": [
            {"id": "article", "name": "Article", "description": "标准文章模板"},
            {"id": "report", "name": "Report", "description": "报告模板"},
            {"id": "book", "name": "Book", "description": "书籍模板"}
        ]
    }
