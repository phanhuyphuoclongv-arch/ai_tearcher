"""
Paper Search Service
外部论文检索服务：整合 Semantic Scholar、OpenAlex、Crossref、arXiv
"""
import asyncio
import aiohttp
import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
import json


@dataclass
class CSLAuthor:
    """CSL-JSON 作者格式"""
    family: str  # 姓
    given: str   # 名

    def to_dict(self):
        return {"family": self.family, "given": self.given}


@dataclass
class CSLDate:
    """CSL-JSON 日期格式"""
    year: int
    month: Optional[int] = None
    day: Optional[int] = None

    def to_dict(self):
        parts = [[self.year]]
        if self.month:
            parts[0].append(self.month)
            if self.day:
                parts[0].append(self.day)
        return {"date-parts": parts}


@dataclass
class PaperResult:
    """统一的论文结果格式 (CSL-JSON 兼容)"""
    id: str                          # 唯一标识
    type: str = "article-journal"    # CSL类型
    title: str = ""
    author: List[CSLAuthor] = None
    issued: CSLDate = None           # 发表日期
    container_title: str = ""        # 期刊/会议名
    volume: str = ""
    issue: str = ""
    page: str = ""
    DOI: str = ""
    URL: str = ""
    abstract: str = ""

    # 扩展字段（非CSL标准）
    source: str = ""                 # 数据来源: semantic_scholar/openalex/crossref/arxiv
    citation_count: int = 0
    is_open_access: bool = False
    pdf_url: str = ""
    arxiv_id: str = ""
    semantic_scholar_id: str = ""
    openalex_id: str = ""
    relevance_score: float = 0.0     # 相关性得分
    matched_snippet: str = ""        # 匹配的摘要片段

    def __post_init__(self):
        if self.author is None:
            self.author = []

    def to_csl_json(self) -> Dict[str, Any]:
        """转换为标准 CSL-JSON 格式"""
        csl = {
            "id": self.id,
            "type": self.type,
            "title": self.title,
            "author": [a.to_dict() if isinstance(a, CSLAuthor) else a for a in self.author],
            "container-title": self.container_title,
        }

        if self.issued:
            csl["issued"] = self.issued.to_dict() if isinstance(self.issued, CSLDate) else self.issued
        if self.DOI:
            csl["DOI"] = self.DOI
        if self.URL:
            csl["URL"] = self.URL
        if self.volume:
            csl["volume"] = self.volume
        if self.issue:
            csl["issue"] = self.issue
        if self.page:
            csl["page"] = self.page
        if self.abstract:
            csl["abstract"] = self.abstract

        return csl

    def to_dict(self) -> Dict[str, Any]:
        """转换为完整字典（包含扩展字段）"""
        result = self.to_csl_json()
        result.update({
            "source": self.source,
            "citation_count": self.citation_count,
            "is_open_access": self.is_open_access,
            "pdf_url": self.pdf_url,
            "arxiv_id": self.arxiv_id,
            "semantic_scholar_id": self.semantic_scholar_id,
            "openalex_id": self.openalex_id,
            "relevance_score": self.relevance_score,
            "matched_snippet": self.matched_snippet,
        })
        return result


class SemanticScholarClient:
    """Semantic Scholar API 客户端"""

    BASE_URL = "https://api.semanticscholar.org/graph/v1"

    def __init__(self, api_key: str = None):
        self.api_key = api_key
        self.headers = {}
        if api_key:
            self.headers["x-api-key"] = api_key

    async def search(
        self,
        query: str,
        limit: int = 10,
        year_from: int = None,
        year_to: int = None,
        fields_of_study: List[str] = None,
        open_access_only: bool = False
    ) -> List[PaperResult]:
        """搜索论文"""
        params = {
            "query": query,
            "limit": limit,
            "fields": "paperId,title,abstract,authors,year,venue,citationCount,isOpenAccess,openAccessPdf,externalIds"
        }

        if year_from:
            params["year"] = f"{year_from}-" if not year_to else f"{year_from}-{year_to}"
        elif year_to:
            params["year"] = f"-{year_to}"

        if fields_of_study:
            params["fieldsOfStudy"] = ",".join(fields_of_study)
        if open_access_only:
            params["openAccessPdf"] = ""

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.BASE_URL}/paper/search",
                    params=params,
                    headers=self.headers,
                    timeout=aiohttp.ClientTimeout(total=30)  # 增加到30秒
                ) as resp:
                    if resp.status != 200:
                        print(f"[SemanticScholar] Error: {resp.status}")
                        return []

                    data = await resp.json()
                    return self._parse_results(data.get("data", []), query)
        except asyncio.TimeoutError:
            print(f"[SemanticScholar] Timeout after 30s")
            return []
        except Exception as e:
            print(f"[SemanticScholar] Exception: {e}")
            return []

    def _parse_results(self, data: List[Dict], query: str) -> List[PaperResult]:
        """解析搜索结果"""
        results = []
        for item in data:
            authors = []
            for author in item.get("authors", []):
                name = author.get("name", "")
                parts = name.rsplit(" ", 1)
                if len(parts) == 2:
                    authors.append(CSLAuthor(family=parts[1], given=parts[0]))
                else:
                    authors.append(CSLAuthor(family=name, given=""))

            year = item.get("year")
            issued = CSLDate(year=year) if year else None

            external_ids = item.get("externalIds", {}) or {}
            doi = external_ids.get("DOI", "")
            arxiv_id = external_ids.get("ArXiv", "")

            pdf_info = item.get("openAccessPdf") or {}
            pdf_url = pdf_info.get("url", "") if isinstance(pdf_info, dict) else ""

            abstract = item.get("abstract", "") or ""
            matched_snippet = self._extract_snippet(abstract, query)

            results.append(PaperResult(
                id=f"s2:{item.get('paperId', '')}",
                title=item.get("title", ""),
                author=authors,
                issued=issued,
                container_title=item.get("venue", ""),
                DOI=doi,
                abstract=abstract,
                source="semantic_scholar",
                citation_count=item.get("citationCount", 0) or 0,
                is_open_access=item.get("isOpenAccess", False),
                pdf_url=pdf_url,
                arxiv_id=arxiv_id,
                semantic_scholar_id=item.get("paperId", ""),
                matched_snippet=matched_snippet,
                relevance_score=0.8  # S2 搜索结果默认较高相关性
            ))

        return results

    def _extract_snippet(self, text: str, query: str, max_len: int = 200) -> str:
        """提取包含查询词的摘要片段"""
        if not text:
            return ""

        query_words = query.lower().split()
        text_lower = text.lower()

        # 找到第一个匹配词的位置
        best_pos = len(text)
        for word in query_words:
            pos = text_lower.find(word)
            if pos != -1 and pos < best_pos:
                best_pos = pos

        if best_pos == len(text):
            return text[:max_len] + "..." if len(text) > max_len else text

        # 提取片段
        start = max(0, best_pos - 50)
        end = min(len(text), start + max_len)
        snippet = text[start:end]

        if start > 0:
            snippet = "..." + snippet
        if end < len(text):
            snippet = snippet + "..."

        return snippet


class OpenAlexClient:
    """OpenAlex API 客户端"""

    BASE_URL = "https://api.openalex.org"

    def __init__(self, email: str = None):
        self.email = email
        self.headers = {}
        if email:
            self.headers["User-Agent"] = f"mailto:{email}"

    async def search(
        self,
        query: str,
        limit: int = 10,
        year_from: int = None,
        year_to: int = None,
        open_access_only: bool = False
    ) -> List[PaperResult]:
        """搜索论文"""
        params = {
            "search": query,
            "per_page": limit,
            "select": "id,title,abstract_inverted_index,authorships,publication_year,primary_location,cited_by_count,open_access,doi"
        }

        filters = []
        if year_from:
            filters.append(f"publication_year:>={year_from}")
        if year_to:
            filters.append(f"publication_year:<={year_to}")
        if open_access_only:
            filters.append("open_access.is_oa:true")

        if filters:
            params["filter"] = ",".join(filters)

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.BASE_URL}/works",
                    params=params,
                    headers=self.headers,
                    timeout=aiohttp.ClientTimeout(total=30)  # 增加到30秒
                ) as resp:
                    if resp.status != 200:
                        print(f"[OpenAlex] Error: {resp.status}")
                        return []

                    data = await resp.json()
                    return self._parse_results(data.get("results", []), query)
        except asyncio.TimeoutError:
            print(f"[OpenAlex] Timeout after 30s")
            return []
        except Exception as e:
            print(f"[OpenAlex] Exception: {e}")
            return []

    def _parse_results(self, data: List[Dict], query: str) -> List[PaperResult]:
        """解析搜索结果"""
        results = []
        for item in data:
            # 解析作者
            authors = []
            for authorship in item.get("authorships", []):
                author_info = authorship.get("author", {})
                name = author_info.get("display_name", "")
                parts = name.rsplit(" ", 1)
                if len(parts) == 2:
                    authors.append(CSLAuthor(family=parts[1], given=parts[0]))
                else:
                    authors.append(CSLAuthor(family=name, given=""))

            # 解析年份
            year = item.get("publication_year")
            issued = CSLDate(year=year) if year else None

            # 解析期刊/会议
            location = item.get("primary_location") or {}
            source_info = location.get("source") or {}
            venue = source_info.get("display_name", "")

            # 解析DOI
            doi = item.get("doi", "") or ""
            if doi.startswith("https://doi.org/"):
                doi = doi.replace("https://doi.org/", "")

            # 解析摘要（OpenAlex 使用倒排索引）
            abstract = self._reconstruct_abstract(item.get("abstract_inverted_index"))
            matched_snippet = self._extract_snippet(abstract, query)

            # 解析开放获取
            oa_info = item.get("open_access") or {}
            is_oa = oa_info.get("is_oa", False)
            pdf_url = oa_info.get("oa_url", "") or ""

            # 提取 OpenAlex ID
            openalex_id = item.get("id", "")
            if openalex_id.startswith("https://openalex.org/"):
                openalex_id = openalex_id.replace("https://openalex.org/", "")

            results.append(PaperResult(
                id=f"oa:{openalex_id}",
                title=item.get("title", "") or "",
                author=authors,
                issued=issued,
                container_title=venue,
                DOI=doi,
                abstract=abstract,
                source="openalex",
                citation_count=item.get("cited_by_count", 0) or 0,
                is_open_access=is_oa,
                pdf_url=pdf_url,
                openalex_id=openalex_id,
                matched_snippet=matched_snippet,
                relevance_score=0.75
            ))

        return results

    def _reconstruct_abstract(self, inverted_index: Dict) -> str:
        """从倒排索引重建摘要"""
        if not inverted_index:
            return ""

        # 构建位置到词的映射
        position_word = {}
        for word, positions in inverted_index.items():
            for pos in positions:
                position_word[pos] = word

        # 按位置排序并拼接
        if not position_word:
            return ""

        max_pos = max(position_word.keys())
        words = [position_word.get(i, "") for i in range(max_pos + 1)]
        return " ".join(words)

    def _extract_snippet(self, text: str, query: str, max_len: int = 200) -> str:
        """提取摘要片段"""
        if not text:
            return ""

        query_words = query.lower().split()
        text_lower = text.lower()

        best_pos = len(text)
        for word in query_words:
            pos = text_lower.find(word)
            if pos != -1 and pos < best_pos:
                best_pos = pos

        if best_pos == len(text):
            return text[:max_len] + "..." if len(text) > max_len else text

        start = max(0, best_pos - 50)
        end = min(len(text), start + max_len)
        snippet = text[start:end]

        if start > 0:
            snippet = "..." + snippet
        if end < len(text):
            snippet = snippet + "..."

        return snippet


class CrossrefClient:
    """Crossref API 客户端 - 用于DOI元数据补全"""

    BASE_URL = "https://api.crossref.org"

    def __init__(self, email: str = None):
        self.email = email
        self.headers = {"User-Agent": f"PaperSearch/1.0 (mailto:{email})" if email else "PaperSearch/1.0"}

    async def search(self, query: str, limit: int = 10, year_from: int = None, year_to: int = None) -> List[PaperResult]:
        """搜索论文"""
        params = {"query": query, "rows": limit}
        filters = []
        if year_from:
            filters.append(f"from-pub-date:{year_from}")
        if year_to:
            filters.append(f"until-pub-date:{year_to}")
        if filters:
            params["filter"] = ",".join(filters)

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.BASE_URL}/works", params=params, headers=self.headers,
                                       timeout=aiohttp.ClientTimeout(total=15)) as resp:
                    if resp.status != 200:
                        return []
                    data = await resp.json()
                    return self._parse_results(data.get("message", {}).get("items", []))
        except Exception as e:
            print(f"[Crossref] Exception: {e}")
            return []

    async def get_by_doi(self, doi: str) -> Optional[PaperResult]:
        """通过DOI获取论文元数据"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.BASE_URL}/works/{doi}", headers=self.headers,
                                       timeout=aiohttp.ClientTimeout(total=10)) as resp:
                    if resp.status != 200:
                        return None
                    data = await resp.json()
                    results = self._parse_results([data.get("message", {})])
                    return results[0] if results else None
        except Exception as e:
            print(f"[Crossref] DOI lookup error: {e}")
            return None

    def _parse_results(self, items: List[Dict]) -> List[PaperResult]:
        """解析搜索结果"""
        results = []
        for item in items:
            authors = [CSLAuthor(family=a.get("family", ""), given=a.get("given", "")) for a in item.get("author", [])]
            published = item.get("published", {})
            date_parts = published.get("date-parts", [[]])
            issued = None
            if date_parts and date_parts[0]:
                parts = date_parts[0]
                issued = CSLDate(year=parts[0] if parts else None, month=parts[1] if len(parts) > 1 else None)
            title_list = item.get("title", [])
            title = title_list[0] if title_list else ""
            container_list = item.get("container-title", [])
            container = container_list[0] if container_list else ""
            abstract = re.sub(r'<[^>]+>', '', item.get("abstract", "") or "")
            doi = item.get("DOI", "")
            results.append(PaperResult(
                id=f"cr:{doi}", title=title, author=authors, issued=issued, container_title=container,
                volume=item.get("volume", ""), issue=item.get("issue", ""), page=item.get("page", ""),
                DOI=doi, URL=item.get("URL", ""), abstract=abstract, source="crossref",
                citation_count=item.get("is-referenced-by-count", 0) or 0,
                matched_snippet=abstract[:200] + "..." if len(abstract) > 200 else abstract, relevance_score=0.7
            ))
        return results


class ArxivClient:
    """arXiv API 客户端"""

    BASE_URL = "http://export.arxiv.org/api/query"

    async def search(self, query: str, limit: int = 10, categories: List[str] = None) -> List[PaperResult]:
        """搜索论文"""
        search_query = f"all:{query}"
        if categories:
            cat_query = " OR ".join([f"cat:{cat}" for cat in categories])
            search_query = f"({search_query}) AND ({cat_query})"
        params = {"search_query": search_query, "start": 0, "max_results": limit, "sortBy": "relevance"}

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(self.BASE_URL, params=params, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                    if resp.status != 200:
                        return []
                    text = await resp.text()
                    return self._parse_atom_feed(text)
        except Exception as e:
            print(f"[arXiv] Exception: {e}")
            return []

    def _parse_atom_feed(self, xml_text: str) -> List[PaperResult]:
        """解析 Atom feed"""
        import xml.etree.ElementTree as ET
        results = []
        try:
            root = ET.fromstring(xml_text)
            ns = {'atom': 'http://www.w3.org/2005/Atom', 'arxiv': 'http://arxiv.org/schemas/atom'}
            for entry in root.findall('atom:entry', ns):
                id_elem = entry.find('atom:id', ns)
                arxiv_url = id_elem.text if id_elem is not None else ""
                arxiv_id = arxiv_url.split('/abs/')[-1] if '/abs/' in arxiv_url else ""
                title_elem = entry.find('atom:title', ns)
                title = title_elem.text.strip().replace('\n', ' ') if title_elem is not None else ""
                summary_elem = entry.find('atom:summary', ns)
                abstract = summary_elem.text.strip().replace('\n', ' ') if summary_elem is not None else ""
                authors = []
                for author_elem in entry.findall('atom:author', ns):
                    name_elem = author_elem.find('atom:name', ns)
                    if name_elem is not None:
                        name = name_elem.text
                        parts = name.rsplit(' ', 1)
                        authors.append(CSLAuthor(family=parts[1] if len(parts) == 2 else name, given=parts[0] if len(parts) == 2 else ""))
                published_elem = entry.find('atom:published', ns)
                issued = None
                if published_elem is not None:
                    date_str = published_elem.text[:10]
                    parts = date_str.split('-')
                    issued = CSLDate(year=int(parts[0]), month=int(parts[1]) if len(parts) > 1 else None)
                pdf_url = ""
                for link_elem in entry.findall('atom:link', ns):
                    if link_elem.get('title') == 'pdf':
                        pdf_url = link_elem.get('href', '')
                        break
                doi_elem = entry.find('arxiv:doi', ns)
                doi = doi_elem.text if doi_elem is not None else ""
                results.append(PaperResult(
                    id=f"arxiv:{arxiv_id}", type="article", title=title, author=authors, issued=issued,
                    container_title="arXiv preprint", DOI=doi, URL=arxiv_url, abstract=abstract, source="arxiv",
                    is_open_access=True, pdf_url=pdf_url, arxiv_id=arxiv_id,
                    matched_snippet=abstract[:200] + "..." if len(abstract) > 200 else abstract, relevance_score=0.75
                ))
        except ET.ParseError as e:
            print(f"[arXiv] XML parse error: {e}")
        return results


class CitationFormatter:
    """引用格式化器 - 支持多种引用格式"""

    @staticmethod
    def format_apa(paper: PaperResult) -> str:
        """APA 7th Edition 格式"""
        authors = CitationFormatter._format_authors_apa(paper.author)
        year = paper.issued.year if paper.issued else "n.d."
        title = paper.title
        source = paper.container_title
        doi_str = f"https://doi.org/{paper.DOI}" if paper.DOI else ""

        if paper.source == "arxiv":
            return f"{authors} ({year}). {title}. arXiv preprint arXiv:{paper.arxiv_id}. {doi_str}"
        return f"{authors} ({year}). {title}. {source}. {doi_str}".strip()

    @staticmethod
    def format_ieee(paper: PaperResult) -> str:
        """IEEE 格式"""
        authors = CitationFormatter._format_authors_ieee(paper.author)
        title = f'"{paper.title}"'
        source = paper.container_title
        year = paper.issued.year if paper.issued else ""
        vol = f"vol. {paper.volume}" if paper.volume else ""
        pages = f"pp. {paper.page}" if paper.page else ""
        parts = [p for p in [authors, title, source, vol, pages, str(year)] if p]
        return ", ".join(parts) + "."

    @staticmethod
    def format_gbt7714(paper: PaperResult) -> str:
        """GB/T 7714-2015 格式 (中国国标)"""
        authors = CitationFormatter._format_authors_gbt(paper.author)
        title = paper.title
        source = paper.container_title
        year = paper.issued.year if paper.issued else ""
        vol = paper.volume or ""
        issue = f"({paper.issue})" if paper.issue else ""
        pages = paper.page or ""

        if paper.source == "arxiv":
            return f"{authors}. {title}[J/OL]. arXiv:{paper.arxiv_id}, {year}."
        return f"{authors}. {title}[J]. {source}, {year}, {vol}{issue}: {pages}."

    @staticmethod
    def format_bibtex(paper: PaperResult) -> str:
        """BibTeX 格式"""
        # 生成 citekey
        first_author = paper.author[0].family if paper.author else "Unknown"
        year = paper.issued.year if paper.issued else "0000"
        citekey = f"{first_author.lower()}{year}"
        citekey = re.sub(r'[^a-z0-9]', '', citekey)

        entry_type = "article" if paper.source != "arxiv" else "misc"
        authors_str = " and ".join([f"{a.family}, {a.given}" for a in paper.author])

        lines = [f"@{entry_type}{{{citekey},"]
        lines.append(f'  author = {{{authors_str}}},')
        lines.append(f'  title = {{{paper.title}}},')
        if paper.container_title:
            lines.append(f'  journal = {{{paper.container_title}}},')
        if paper.issued:
            lines.append(f'  year = {{{paper.issued.year}}},')
        if paper.volume:
            lines.append(f'  volume = {{{paper.volume}}},')
        if paper.issue:
            lines.append(f'  number = {{{paper.issue}}},')
        if paper.page:
            lines.append(f'  pages = {{{paper.page}}},')
        if paper.DOI:
            lines.append(f'  doi = {{{paper.DOI}}},')
        if paper.arxiv_id:
            lines.append(f'  eprint = {{{paper.arxiv_id}}},')
            lines.append('  archivePrefix = {arXiv},')
        lines.append("}")
        return "\n".join(lines)

    @staticmethod
    def _format_authors_apa(authors: List[CSLAuthor], max_authors: int = 20) -> str:
        if not authors:
            return ""
        if len(authors) == 1:
            a = authors[0]
            return f"{a.family}, {a.given[0]}." if a.given else a.family
        if len(authors) <= max_authors:
            parts = [f"{a.family}, {a.given[0]}." if a.given else a.family for a in authors[:-1]]
            last = authors[-1]
            last_str = f"{last.family}, {last.given[0]}." if last.given else last.family
            return ", ".join(parts) + f", & {last_str}"
        parts = [f"{a.family}, {a.given[0]}." if a.given else a.family for a in authors[:19]]
        return ", ".join(parts) + ", ... " + f"{authors[-1].family}, {authors[-1].given[0]}."

    @staticmethod
    def _format_authors_ieee(authors: List[CSLAuthor]) -> str:
        if not authors:
            return ""
        parts = []
        for a in authors[:6]:
            if a.given:
                initials = ". ".join([n[0] for n in a.given.split()]) + "."
                parts.append(f"{initials} {a.family}")
            else:
                parts.append(a.family)
        if len(authors) > 6:
            return ", ".join(parts[:3]) + ", et al."
        return ", ".join(parts[:-1]) + " and " + parts[-1] if len(parts) > 1 else parts[0]

    @staticmethod
    def _format_authors_gbt(authors: List[CSLAuthor]) -> str:
        if not authors:
            return ""
        parts = [f"{a.family} {a.given}" if a.given else a.family for a in authors[:3]]
        if len(authors) > 3:
            return ", ".join(parts) + ", 等"
        return ", ".join(parts)


class UnifiedPaperSearchService:
    """统一论文搜索服务 - 并行调用多个数据源"""

    def __init__(self, semantic_scholar_key: str = None, email: str = None):
        self.s2_client = SemanticScholarClient(api_key=semantic_scholar_key)
        self.openalex_client = OpenAlexClient(email=email)
        self.crossref_client = CrossrefClient(email=email)
        self.arxiv_client = ArxivClient()
        self.formatter = CitationFormatter()

    async def search(
        self,
        query: str,
        limit: int = 10,
        sources: List[str] = None,
        year_from: int = None,
        year_to: int = None,
        open_access_only: bool = False,
        min_citations: int = 0
    ) -> List[PaperResult]:
        """
        并行搜索多个数据源

        Args:
            query: 搜索查询
            limit: 每个数据源返回的数量
            sources: 数据源列表 ['semantic_scholar', 'openalex', 'crossref', 'arxiv']
            year_from: 起始年份
            year_to: 结束年份
            open_access_only: 仅开放获取
            min_citations: 最小引用数
        """
        if sources is None:
            sources = ['semantic_scholar', 'openalex', 'arxiv']

        tasks = []
        if 'semantic_scholar' in sources:
            tasks.append(self.s2_client.search(query, limit, year_from, year_to, open_access_only=open_access_only))
        if 'openalex' in sources:
            tasks.append(self.openalex_client.search(query, limit, year_from, year_to, open_access_only))
        if 'crossref' in sources:
            tasks.append(self.crossref_client.search(query, limit, year_from, year_to))
        if 'arxiv' in sources:
            tasks.append(self.arxiv_client.search(query, limit))

        results_lists = await asyncio.gather(*tasks, return_exceptions=True)

        # 合并结果
        all_results = []
        for results in results_lists:
            if isinstance(results, list):
                all_results.extend(results)

        # 去重（基于DOI或标题）
        seen = set()
        unique_results = []
        for paper in all_results:
            key = paper.DOI if paper.DOI else paper.title.lower()[:50]
            if key and key not in seen:
                seen.add(key)
                unique_results.append(paper)

        # 过滤引用数
        if min_citations > 0:
            unique_results = [p for p in unique_results if p.citation_count >= min_citations]

        # 排序：相关性 + 引用数 + 新近度
        unique_results = self._rank_results(unique_results, query)

        return unique_results[:limit * 2]  # 返回更多结果供选择

    def _rank_results(self, papers: List[PaperResult], query: str) -> List[PaperResult]:
        """综合排序"""
        current_year = datetime.now().year
        for paper in papers:
            score = paper.relevance_score * 0.4
            # 引用数得分 (log scale)
            if paper.citation_count > 0:
                import math
                score += min(math.log10(paper.citation_count + 1) / 4, 0.3)
            # 新近度得分
            if paper.issued and paper.issued.year:
                years_old = current_year - paper.issued.year
                score += max(0, 0.2 - years_old * 0.02)
            # 开放获取加分
            if paper.is_open_access:
                score += 0.1
            paper.relevance_score = score
        return sorted(papers, key=lambda p: p.relevance_score, reverse=True)

    async def find_citations_for_claim(self, claim: str, limit: int = 5) -> List[PaperResult]:
        """为特定声明/论点查找引用"""
        return await self.search(claim, limit=limit, sources=['semantic_scholar', 'openalex'])

    async def enrich_with_crossref(self, paper: PaperResult) -> PaperResult:
        """用 Crossref 补全元数据"""
        if paper.DOI:
            enriched = await self.crossref_client.get_by_doi(paper.DOI)
            if enriched:
                if not paper.volume:
                    paper.volume = enriched.volume
                if not paper.issue:
                    paper.issue = enriched.issue
                if not paper.page:
                    paper.page = enriched.page
                if not paper.container_title:
                    paper.container_title = enriched.container_title
        return paper

    def format_citation(self, paper: PaperResult, style: str = "apa") -> str:
        """格式化引用"""
        if style == "apa":
            return self.formatter.format_apa(paper)
        elif style == "ieee":
            return self.formatter.format_ieee(paper)
        elif style == "gbt7714":
            return self.formatter.format_gbt7714(paper)
        elif style == "bibtex":
            return self.formatter.format_bibtex(paper)
        return self.formatter.format_apa(paper)

    def format_references(self, papers: List[PaperResult], style: str = "apa") -> str:
        """格式化参考文献列表"""
        refs = []
        for i, paper in enumerate(papers, 1):
            formatted = self.format_citation(paper, style)
            refs.append(f"[{i}] {formatted}")
        return "\n\n".join(refs)

    def export_bibtex(self, papers: List[PaperResult]) -> str:
        """导出 BibTeX"""
        return "\n\n".join([self.formatter.format_bibtex(p) for p in papers])


# 全局服务实例
_paper_search_service = None

def get_paper_search_service() -> UnifiedPaperSearchService:
    """获取论文搜索服务单例"""
    global _paper_search_service
    if _paper_search_service is None:
        _paper_search_service = UnifiedPaperSearchService()
    return _paper_search_service
