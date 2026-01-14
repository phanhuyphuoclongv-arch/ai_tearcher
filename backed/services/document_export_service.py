"""
Document Export Service
文档导出服务：支持导出为 Word/PDF/LaTeX 格式
"""
import os
import re
import tempfile
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path


class DocumentExportService:
    """文档导出服务"""

    def __init__(self):
        self.temp_dir = Path(tempfile.gettempdir()) / "blog_exports"
        self.temp_dir.mkdir(exist_ok=True)

    def export_to_markdown(
        self,
        title: str,
        summary: str,
        blocks: List[Dict[str, Any]],
        citations: List[Dict[str, Any]],
        citation_style: str = "gbt7714"
    ) -> str:
        """导出为Markdown格式"""
        content = f"# {title}\n\n"

        if summary:
            content += f"> {summary}\n\n"

        # 处理内容块
        for block in blocks:
            block_type = block.get("type", "paragraph")
            block_content = block.get("content", "")

            if block_type == "heading":
                level = block.get("level", 2)
                content += f"{'#' * level} {block_content}\n\n"
            elif block_type == "paragraph":
                content += f"{block_content}\n\n"
            elif block_type == "code":
                lang = block.get("language", "")
                content += f"```{lang}\n{block_content}\n```\n\n"
            elif block_type == "quote":
                content += f"> {block_content}\n\n"
            elif block_type == "list":
                for item in block_content.split("\n"):
                    if item.strip():
                        content += f"- {item.strip()}\n"
                content += "\n"
            elif block_type == "data":
                # 数据表格
                content += f"**{block.get('title', '数据表格')}**\n\n"
                content += f"```csv\n{block_content}\n```\n\n"
            elif block_type == "chart":
                content += f"**{block.get('title', '图表')}**\n\n"
                content += f"[图表: {block.get('chartType', 'bar')}]\n\n"
                if block.get("description"):
                    content += f"_{block.get('description')}_\n\n"

            # 添加引用标记
            block_citations = block.get("citations", [])
            if block_citations:
                refs = []
                for cite in block_citations:
                    idx = self._get_citation_index(cite, citations)
                    if idx > 0:
                        refs.append(f"[{idx}]")
                if refs:
                    content = content.rstrip() + " " + "".join(refs) + "\n\n"

        # 添加参考文献
        if citations:
            content += "\n## 参考文献\n\n"
            for idx, cite in enumerate(citations, 1):
                formatted = self._format_citation(cite, citation_style)
                content += f"[{idx}] {formatted}\n\n"

        return content

    def export_to_latex(
        self,
        title: str,
        author: str,
        summary: str,
        blocks: List[Dict[str, Any]],
        citations: List[Dict[str, Any]],
        template: str = "article"
    ) -> str:
        """导出为LaTeX格式"""
        # LaTeX文档头
        latex = f"""\\documentclass[12pt,a4paper]{{{template}}}
\\usepackage[utf8]{{inputenc}}
\\usepackage[T1]{{fontenc}}
\\usepackage{{ctex}}
\\usepackage{{graphicx}}
\\usepackage{{hyperref}}
\\usepackage{{listings}}
\\usepackage{{xcolor}}
\\usepackage{{geometry}}
\\usepackage{{booktabs}}
\\usepackage{{amsmath}}

\\geometry{{margin=2.5cm}}

\\lstset{{
    basicstyle=\\ttfamily\\small,
    breaklines=true,
    frame=single,
    backgroundcolor=\\color{{gray!10}}
}}

\\title{{{self._escape_latex(title)}}}
\\author{{{self._escape_latex(author)}}}
\\date{{\\today}}

\\begin{{document}}

\\maketitle

"""

        # 摘要
        if summary:
            latex += f"""\\begin{{abstract}}
{self._escape_latex(summary)}
\\end{{abstract}}

"""

        # 处理内容块
        for block in blocks:
            block_type = block.get("type", "paragraph")
            block_content = block.get("content", "")

            if block_type == "heading":
                level = block.get("level", 2)
                section_cmd = self._get_latex_section(level)
                latex += f"\\{section_cmd}{{{self._escape_latex(block_content)}}}\n\n"
            elif block_type == "paragraph":
                latex += f"{self._escape_latex(block_content)}\n\n"
            elif block_type == "code":
                lang = block.get("language", "")
                latex += f"\\begin{{lstlisting}}[language={lang}]\n{block_content}\n\\end{{lstlisting}}\n\n"
            elif block_type == "quote":
                latex += f"\\begin{{quote}}\n{self._escape_latex(block_content)}\n\\end{{quote}}\n\n"
            elif block_type == "list":
                latex += "\\begin{itemize}\n"
                for item in block_content.split("\n"):
                    if item.strip():
                        latex += f"    \\item {self._escape_latex(item.strip())}\n"
                latex += "\\end{itemize}\n\n"
            elif block_type == "data":
                latex += f"\\textbf{{{self._escape_latex(block.get('title', '数据表格'))}}}\n\n"
                latex += self._csv_to_latex_table(block_content)
            elif block_type == "chart":
                latex += f"\\textbf{{{self._escape_latex(block.get('title', '图表'))}}}\n\n"
                latex += f"[图表占位符: {block.get('chartType', 'bar')}]\n\n"

            # 添加引用
            block_citations = block.get("citations", [])
            if block_citations:
                refs = []
                for cite in block_citations:
                    idx = self._get_citation_index(cite, citations)
                    if idx > 0:
                        refs.append(f"\\cite{{ref{idx}}}")
                if refs:
                    latex = latex.rstrip() + " " + "".join(refs) + "\n\n"

        # 参考文献
        if citations:
            latex += """\\begin{thebibliography}{99}

"""
            for idx, cite in enumerate(citations, 1):
                formatted = self._format_citation(cite, "gbt7714")
                latex += f"\\bibitem{{ref{idx}}} {self._escape_latex(formatted)}\n\n"

            latex += "\\end{thebibliography}\n\n"

        latex += "\\end{document}\n"

        return latex

    def export_to_html(
        self,
        title: str,
        summary: str,
        blocks: List[Dict[str, Any]],
        citations: List[Dict[str, Any]],
        include_styles: bool = True
    ) -> str:
        """导出为HTML格式（可用于转换为Word/PDF）"""
        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{self._escape_html(title)}</title>
"""

        if include_styles:
            html += """    <style>
        body {
            font-family: 'Microsoft YaHei', 'SimSun', serif;
            max-width: 800px;
            margin: 0 auto;
            padding: 40px 20px;
            line-height: 1.8;
            color: #333;
        }
        h1 { font-size: 28px; margin-bottom: 20px; }
        h2 { font-size: 22px; margin-top: 30px; }
        h3 { font-size: 18px; margin-top: 25px; }
        p { margin: 15px 0; text-indent: 2em; }
        blockquote {
            border-left: 4px solid #667eea;
            padding-left: 20px;
            margin: 20px 0;
            color: #666;
            font-style: italic;
        }
        pre {
            background: #f5f7fa;
            padding: 15px;
            border-radius: 6px;
            overflow-x: auto;
        }
        code { font-family: Consolas, Monaco, monospace; }
        .summary {
            background: #f0f4ff;
            padding: 15px 20px;
            border-radius: 8px;
            margin-bottom: 30px;
        }
        .citation-ref {
            color: #667eea;
            font-size: 12px;
            vertical-align: super;
        }
        .references {
            margin-top: 40px;
            padding-top: 20px;
            border-top: 2px solid #e4e7ed;
        }
        .references h2 { margin-top: 0; }
        .ref-item {
            margin: 10px 0;
            padding-left: 30px;
            text-indent: -30px;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
        }
        th, td {
            border: 1px solid #ddd;
            padding: 10px;
            text-align: left;
        }
        th { background: #f5f7fa; }
        .chart-placeholder {
            background: #f5f7fa;
            padding: 40px;
            text-align: center;
            border-radius: 8px;
            color: #909399;
        }
    </style>
"""

        html += f"""</head>
<body>
    <h1>{self._escape_html(title)}</h1>
"""

        if summary:
            html += f"""    <div class="summary">{self._escape_html(summary)}</div>
"""

        # 处理内容块
        for block in blocks:
            block_type = block.get("type", "paragraph")
            block_content = block.get("content", "")

            # 获取引用标记
            citation_refs = ""
            block_citations = block.get("citations", [])
            if block_citations:
                refs = []
                for cite in block_citations:
                    idx = self._get_citation_index(cite, citations)
                    if idx > 0:
                        refs.append(f'<sup class="citation-ref">[{idx}]</sup>')
                citation_refs = "".join(refs)

            if block_type == "heading":
                level = block.get("level", 2)
                html += f"    <h{level}>{self._escape_html(block_content)}</h{level}>\n"
            elif block_type == "paragraph":
                html += f"    <p>{self._escape_html(block_content)}{citation_refs}</p>\n"
            elif block_type == "code":
                html += f"    <pre><code>{self._escape_html(block_content)}</code></pre>\n"
            elif block_type == "quote":
                html += f"    <blockquote>{self._escape_html(block_content)}</blockquote>\n"
            elif block_type == "list":
                html += "    <ul>\n"
                for item in block_content.split("\n"):
                    if item.strip():
                        html += f"        <li>{self._escape_html(item.strip())}</li>\n"
                html += "    </ul>\n"
            elif block_type == "data":
                html += self._csv_to_html_table(block_content, block.get("title", ""))
            elif block_type == "chart":
                html += f"""    <div class="chart-placeholder">
        <strong>{self._escape_html(block.get('title', '图表'))}</strong><br>
        [图表类型: {block.get('chartType', 'bar')}]
    </div>
"""

        # 参考文献
        if citations:
            html += """    <div class="references">
        <h2>参考文献</h2>
"""
            for idx, cite in enumerate(citations, 1):
                formatted = self._format_citation(cite, "gbt7714")
                html += f'        <div class="ref-item">[{idx}] {self._escape_html(formatted)}</div>\n'
            html += "    </div>\n"

        html += """</body>
</html>
"""
        return html

    def _get_citation_index(self, cite: Dict, citations: List[Dict]) -> int:
        """获取引用在列表中的索引"""
        source = cite.get("source", "")
        for idx, c in enumerate(citations, 1):
            if c.get("source") == source:
                return idx
        return 0

    def _format_citation(self, cite: Dict, style: str) -> str:
        """格式化引用"""
        paper = cite.get("paper", cite)

        # 获取作者
        authors = paper.get("author", [])
        author_str = ""
        if authors:
            names = []
            for a in authors[:3]:
                if isinstance(a, str):
                    names.append(a)
                elif isinstance(a, dict):
                    name = a.get("family", "")
                    if a.get("given"):
                        name = f"{a.get('given', '')} {name}".strip()
                    names.append(name)
            author_str = ", ".join(names)
            if len(authors) > 3:
                author_str += " et al."

        # 获取年份
        year = ""
        issued = paper.get("issued")
        if issued:
            if isinstance(issued, dict):
                if issued.get("date-parts"):
                    year = str(issued["date-parts"][0][0])
                elif issued.get("year"):
                    year = str(issued["year"])

        title = paper.get("title", cite.get("source", "未知标题"))
        journal = paper.get("container-title", paper.get("container_title", ""))
        doi = paper.get("DOI", "")

        if style == "apa":
            return f"{author_str} ({year}). {title}. {journal}. {f'https://doi.org/{doi}' if doi else ''}"
        elif style == "ieee":
            return f'{author_str}, "{title}," {journal}, {year}. {f"DOI: {doi}" if doi else ""}'
        else:  # gbt7714
            return f"{author_str}. {title}[J]. {journal}, {year}. {f'DOI: {doi}' if doi else ''}"

    def _escape_latex(self, text: str) -> str:
        """转义LaTeX特殊字符"""
        if not text:
            return ""
        chars = {
            '&': r'\&',
            '%': r'\%',
            '$': r'\$',
            '#': r'\#',
            '_': r'\_',
            '{': r'\{',
            '}': r'\}',
            '~': r'\textasciitilde{}',
            '^': r'\textasciicircum{}',
            '\\': r'\textbackslash{}',
        }
        for char, replacement in chars.items():
            text = text.replace(char, replacement)
        return text

    def _escape_html(self, text: str) -> str:
        """转义HTML特殊字符"""
        if not text:
            return ""
        return (text
            .replace('&', '&amp;')
            .replace('<', '&lt;')
            .replace('>', '&gt;')
            .replace('"', '&quot;')
            .replace("'", '&#39;'))

    def _get_latex_section(self, level: int) -> str:
        """获取LaTeX章节命令"""
        sections = {
            1: "section",
            2: "subsection",
            3: "subsubsection",
            4: "paragraph",
            5: "subparagraph"
        }
        return sections.get(level, "paragraph")

    def _csv_to_latex_table(self, csv_content: str) -> str:
        """将CSV转换为LaTeX表格"""
        lines = csv_content.strip().split("\n")
        if not lines:
            return ""

        headers = lines[0].split(",")
        col_count = len(headers)

        latex = f"\\begin{{tabular}}{{{'|'.join(['c'] * col_count)}}}\n"
        latex += "\\toprule\n"
        latex += " & ".join([self._escape_latex(h.strip()) for h in headers]) + " \\\\\n"
        latex += "\\midrule\n"

        for line in lines[1:]:
            cells = line.split(",")
            latex += " & ".join([self._escape_latex(c.strip()) for c in cells]) + " \\\\\n"

        latex += "\\bottomrule\n"
        latex += "\\end{tabular}\n\n"

        return latex

    def _csv_to_html_table(self, csv_content: str, title: str = "") -> str:
        """将CSV转换为HTML表格"""
        lines = csv_content.strip().split("\n")
        if not lines:
            return ""

        html = ""
        if title:
            html += f"    <p><strong>{self._escape_html(title)}</strong></p>\n"

        html += "    <table>\n"

        # 表头
        headers = lines[0].split(",")
        html += "        <tr>\n"
        for h in headers:
            html += f"            <th>{self._escape_html(h.strip())}</th>\n"
        html += "        </tr>\n"

        # 数据行
        for line in lines[1:]:
            cells = line.split(",")
            html += "        <tr>\n"
            for c in cells:
                html += f"            <td>{self._escape_html(c.strip())}</td>\n"
            html += "        </tr>\n"

        html += "    </table>\n"

        return html
