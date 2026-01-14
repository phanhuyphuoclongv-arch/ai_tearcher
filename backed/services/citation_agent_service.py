"""
Citation Agent Service
引用Agent服务：自动从段落提取声明、搜索论文、规范化引用、插入脚注
实现 Citation Subgraph 工作流
"""
import asyncio
import re
import json
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime

from services.ai_service import AIService
from services.paper_search_service import (
    get_paper_search_service, PaperResult, CitationFormatter,
    UnifiedPaperSearchService
)


@dataclass
class Claim:
    """可检索的声明/论点"""
    text: str                    # 原始文本
    keywords: List[str]          # 提取的关键词
    claim_type: str              # 类型: fact/method/result/opinion
    needs_citation: bool         # 是否需要引用
    confidence: float            # 置信度
    paragraph_index: int = 0     # 所在段落索引
    sentence_index: int = 0      # 所在句子索引


@dataclass
class CitationCandidate:
    """引用候选"""
    paper: PaperResult
    claim: Claim
    match_score: float           # 与声明的匹配度
    evidence_snippet: str        # 匹配的证据片段


@dataclass
class CitationInsert:
    """引用插入结果"""
    paragraph_index: int
    position: int                # 插入位置（字符索引）
    citation_number: int         # 引用编号 [n]
    paper: PaperResult


@dataclass
class ParagraphAnalysis:
    """段落分析结果"""
    index: int
    text: str
    claims: List[Claim]
    citation_status: str         # sufficient/needs_citation/opinion
    citation_count: int
    suggested_citations: List[CitationCandidate] = field(default_factory=list)


class ClaimExtractorAgent:
    """声明提取Agent - 从段落中提取可检索的声明"""

    def __init__(self, ai_service: AIService):
        self.ai_service = ai_service

    async def extract_claims(self, paragraph: str, paragraph_index: int = 0) -> List[Claim]:
        """从段落中提取需要引用支持的声明"""
        prompt = f"""分析以下段落，提取其中需要引用支持的声明/论点。

段落：
{paragraph}

请识别以下类型的声明：
1. fact - 事实陈述（数据、统计、研究发现）
2. method - 方法描述（算法、技术、流程）
3. result - 结果声明（实验结果、性能数据）
4. opinion - 观点陈述（通常不需要引用）

对于每个声明，提取用于搜索论文的关键词。

请以JSON格式返回：
{{
  "claims": [
    {{
      "text": "原始声明文本",
      "keywords": ["关键词1", "关键词2"],
      "claim_type": "fact/method/result/opinion",
      "needs_citation": true/false,
      "confidence": 0.0-1.0
    }}
  ]
}}

只返回JSON，不要其他内容。"""

        try:
            response, _ = self.ai_service.chat(prompt)
            # 提取JSON
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                data = json.loads(json_match.group())
                claims = []
                for i, item in enumerate(data.get("claims", [])):
                    claims.append(Claim(
                        text=item.get("text", ""),
                        keywords=item.get("keywords", []),
                        claim_type=item.get("claim_type", "fact"),
                        needs_citation=item.get("needs_citation", True),
                        confidence=item.get("confidence", 0.5),
                        paragraph_index=paragraph_index,
                        sentence_index=i
                    ))
                return claims
        except Exception as e:
            print(f"[ClaimExtractor] Error: {e}")

        # 降级：简单关键词提取
        return self._fallback_extract(paragraph, paragraph_index)

    def _fallback_extract(self, paragraph: str, paragraph_index: int) -> List[Claim]:
        """降级提取方法"""
        # 检测可能需要引用的模式
        citation_patterns = [
            (r'研究表明|研究发现|实验结果|数据显示', 'result'),
            (r'根据|基于|采用.*方法|使用.*算法', 'method'),
            (r'\d+%|\d+\.\d+|准确率|精度|性能', 'fact'),
            (r'提出|提议|建议|认为', 'opinion'),
        ]

        claims = []
        sentences = re.split(r'[。！？.!?]', paragraph)

        for i, sentence in enumerate(sentences):
            if not sentence.strip():
                continue

            claim_type = 'fact'
            needs_citation = False

            for pattern, ctype in citation_patterns:
                if re.search(pattern, sentence):
                    claim_type = ctype
                    needs_citation = ctype != 'opinion'
                    break

            # 提取关键词（简单方法）
            words = re.findall(r'[\u4e00-\u9fa5a-zA-Z]{2,}', sentence)
            keywords = [w for w in words if len(w) >= 2][:5]

            if needs_citation or len(keywords) >= 3:
                claims.append(Claim(
                    text=sentence.strip(),
                    keywords=keywords,
                    claim_type=claim_type,
                    needs_citation=needs_citation,
                    confidence=0.6,
                    paragraph_index=paragraph_index,
                    sentence_index=i
                ))

        return claims


class ScholarSearchAgent:
    """学术搜索Agent - 并行搜索多个数据源"""

    def __init__(self, paper_service: UnifiedPaperSearchService = None):
        self.paper_service = paper_service or get_paper_search_service()

    async def search_for_claims(
        self,
        claims: List[Claim],
        limit_per_claim: int = 3
    ) -> Dict[int, List[PaperResult]]:
        """为多个声明并行搜索论文"""
        tasks = []
        claim_indices = []

        for i, claim in enumerate(claims):
            if claim.needs_citation:
                query = " ".join(claim.keywords[:5])
                tasks.append(self.paper_service.search(query, limit=limit_per_claim))
                claim_indices.append(i)

        if not tasks:
            return {}

        results = await asyncio.gather(*tasks, return_exceptions=True)

        claim_papers = {}
        for idx, result in zip(claim_indices, results):
            if isinstance(result, list):
                claim_papers[idx] = result
            else:
                claim_papers[idx] = []

        return claim_papers


class EvidenceRerankAgent:
    """证据重排序Agent - 根据匹配度、引用数、新近度排序"""

    def __init__(self, ai_service: AIService = None):
        self.ai_service = ai_service

    async def rerank(
        self,
        claim: Claim,
        papers: List[PaperResult],
        top_k: int = 3
    ) -> List[CitationCandidate]:
        """重排序候选论文"""
        if not papers:
            return []

        candidates = []
        current_year = datetime.now().year

        for paper in papers:
            # 计算匹配分数
            score = self._calculate_match_score(claim, paper, current_year)

            # 提取匹配的证据片段
            snippet = self._extract_evidence_snippet(claim, paper)

            candidates.append(CitationCandidate(
                paper=paper,
                claim=claim,
                match_score=score,
                evidence_snippet=snippet
            ))

        # 排序
        candidates.sort(key=lambda x: x.match_score, reverse=True)
        return candidates[:top_k]

    def _calculate_match_score(
        self,
        claim: Claim,
        paper: PaperResult,
        current_year: int
    ) -> float:
        """计算匹配分数"""
        score = 0.0

        # 1. 关键词匹配 (0-0.4)
        title_lower = paper.title.lower()
        abstract_lower = paper.abstract.lower()
        matched_keywords = 0
        for kw in claim.keywords:
            kw_lower = kw.lower()
            if kw_lower in title_lower:
                matched_keywords += 2
            elif kw_lower in abstract_lower:
                matched_keywords += 1
        score += min(matched_keywords / (len(claim.keywords) * 2 + 1), 0.4)

        # 2. 引用数 (0-0.25)
        if paper.citation_count > 0:
            import math
            score += min(math.log10(paper.citation_count + 1) / 4, 0.25)

        # 3. 新近度 (0-0.2)
        if paper.issued and paper.issued.year:
            years_old = current_year - paper.issued.year
            score += max(0, 0.2 - years_old * 0.02)

        # 4. 开放获取加分 (0-0.1)
        if paper.is_open_access:
            score += 0.1

        # 5. 原始相关性分数 (0-0.05)
        score += paper.relevance_score * 0.05

        return min(score, 1.0)

    def _extract_evidence_snippet(self, claim: Claim, paper: PaperResult) -> str:
        """提取匹配的证据片段"""
        if paper.matched_snippet:
            return paper.matched_snippet

        abstract = paper.abstract
        if not abstract:
            return ""

        # 找到包含关键词的句子
        sentences = re.split(r'[。.!?！？]', abstract)
        for sentence in sentences:
            sentence_lower = sentence.lower()
            for kw in claim.keywords:
                if kw.lower() in sentence_lower:
                    return sentence.strip()[:200]

        return abstract[:200]


class CitationInsertAgent:
    """引用插入Agent - 在段落中插入脚注并更新参考文献"""

    def __init__(self):
        self.formatter = CitationFormatter()

    def insert_citations(
        self,
        paragraph: str,
        candidates: List[CitationCandidate],
        start_number: int = 1
    ) -> Tuple[str, List[CitationInsert]]:
        """在段落中插入引用脚注"""
        inserts = []
        modified_paragraph = paragraph
        offset = 0

        for i, candidate in enumerate(candidates):
            citation_num = start_number + i
            claim_text = candidate.claim.text

            # 找到声明在段落中的位置
            pos = modified_paragraph.find(claim_text)
            if pos == -1:
                # 尝试模糊匹配
                for j in range(len(claim_text), 10, -5):
                    partial = claim_text[:j]
                    pos = modified_paragraph.find(partial)
                    if pos != -1:
                        pos += len(partial)
                        break

            if pos != -1:
                # 找到句子结尾
                end_markers = ['。', '.', '！', '!', '？', '?', '；', ';']
                end_pos = pos
                for marker in end_markers:
                    marker_pos = modified_paragraph.find(marker, pos)
                    if marker_pos != -1 and (end_pos == pos or marker_pos < end_pos):
                        end_pos = marker_pos

                if end_pos == pos:
                    end_pos = min(pos + len(claim_text), len(modified_paragraph))

                # 插入引用标记
                citation_mark = f"[{citation_num}]"
                modified_paragraph = (
                    modified_paragraph[:end_pos] +
                    citation_mark +
                    modified_paragraph[end_pos:]
                )

                inserts.append(CitationInsert(
                    paragraph_index=candidate.claim.paragraph_index,
                    position=end_pos,
                    citation_number=citation_num,
                    paper=candidate.paper
                ))

        return modified_paragraph, inserts

    def generate_references(
        self,
        papers: List[PaperResult],
        style: str = "gbt7714"
    ) -> str:
        """生成参考文献列表"""
        refs = []
        for i, paper in enumerate(papers, 1):
            if style == "apa":
                formatted = self.formatter.format_apa(paper)
            elif style == "ieee":
                formatted = self.formatter.format_ieee(paper)
            elif style == "gbt7714":
                formatted = self.formatter.format_gbt7714(paper)
            else:
                formatted = self.formatter.format_apa(paper)
            refs.append(f"[{i}] {formatted}")
        return "\n".join(refs)


class ReviewerAgent:
    """审查Agent - 扫描全文，标记未引用的强声明"""

    def __init__(self, ai_service: AIService):
        self.ai_service = ai_service

    async def review_document(
        self,
        paragraphs: List[str],
        existing_citations: List[CitationInsert]
    ) -> List[ParagraphAnalysis]:
        """审查整个文档的引用状态"""
        analyses = []
        cited_paragraphs = {c.paragraph_index for c in existing_citations}

        for i, paragraph in enumerate(paragraphs):
            # 分析段落
            claims = await self._analyze_paragraph_claims(paragraph, i)

            # 判断引用状态
            has_citation = i in cited_paragraphs
            needs_citation = any(c.needs_citation for c in claims)
            is_opinion = all(c.claim_type == 'opinion' for c in claims) if claims else True

            if has_citation:
                status = "sufficient"
            elif is_opinion:
                status = "opinion"
            elif needs_citation:
                status = "needs_citation"
            else:
                status = "sufficient"

            citation_count = sum(1 for c in existing_citations if c.paragraph_index == i)

            analyses.append(ParagraphAnalysis(
                index=i,
                text=paragraph,
                claims=claims,
                citation_status=status,
                citation_count=citation_count
            ))

        return analyses

    async def _analyze_paragraph_claims(self, paragraph: str, index: int) -> List[Claim]:
        """分析段落中的声明"""
        # 使用简单的规则检测
        citation_patterns = [
            (r'研究表明|研究发现|实验结果|数据显示|据统计', 'result', True),
            (r'根据|基于|采用.*方法|使用.*算法|利用.*技术', 'method', True),
            (r'\d+%|\d+\.\d+|准确率|精度|性能达到', 'fact', True),
            (r'我们认为|本文提出|我们建议|笔者认为', 'opinion', False),
        ]

        claims = []
        sentences = re.split(r'[。！？.!?]', paragraph)

        for i, sentence in enumerate(sentences):
            if not sentence.strip() or len(sentence.strip()) < 10:
                continue

            claim_type = 'fact'
            needs_citation = False
            confidence = 0.5

            for pattern, ctype, needs_cite in citation_patterns:
                if re.search(pattern, sentence):
                    claim_type = ctype
                    needs_citation = needs_cite
                    confidence = 0.8
                    break

            # 提取关键词
            words = re.findall(r'[\u4e00-\u9fa5a-zA-Z]{2,}', sentence)
            keywords = [w for w in words if len(w) >= 2][:5]

            claims.append(Claim(
                text=sentence.strip(),
                keywords=keywords,
                claim_type=claim_type,
                needs_citation=needs_citation,
                confidence=confidence,
                paragraph_index=index,
                sentence_index=i
            ))

        return claims

    def get_uncited_claims(
        self,
        analyses: List[ParagraphAnalysis]
    ) -> List[Tuple[int, Claim]]:
        """获取所有未引用的强声明"""
        uncited = []
        for analysis in analyses:
            if analysis.citation_status == "needs_citation":
                for claim in analysis.claims:
                    if claim.needs_citation and claim.confidence >= 0.7:
                        uncited.append((analysis.index, claim))
        return uncited


@dataclass
class CitationWorkflowResult:
    """引用工作流结果"""
    modified_paragraphs: List[str]           # 插入引用后的段落
    references: str                          # 参考文献列表
    citations: List[CitationInsert]          # 所有引用插入
    paragraph_analyses: List[ParagraphAnalysis]  # 段落分析
    quality_metrics: Dict[str, Any]          # 引用质量指标
    papers_used: List[PaperResult]           # 使用的论文


class CitationWorkflow:
    """
    引用工作流编排器
    协调 ClaimExtractor → ScholarSearch → EvidenceRerank → CitationInsert → Reviewer
    """

    def __init__(self, ai_service: AIService = None):
        self.ai_service = ai_service or AIService()
        self.claim_extractor = ClaimExtractorAgent(self.ai_service)
        self.scholar_search = ScholarSearchAgent()
        self.evidence_rerank = EvidenceRerankAgent(self.ai_service)
        self.citation_insert = CitationInsertAgent()
        self.reviewer = ReviewerAgent(self.ai_service)

    async def process_document(
        self,
        paragraphs: List[str],
        citation_style: str = "gbt7714",
        papers_per_claim: int = 3,
        auto_insert: bool = True
    ) -> CitationWorkflowResult:
        """
        处理整个文档，自动添加引用

        Args:
            paragraphs: 段落列表
            citation_style: 引用格式 (apa/ieee/gbt7714)
            papers_per_claim: 每个声明搜索的论文数
            auto_insert: 是否自动插入引用

        Returns:
            CitationWorkflowResult
        """
        all_claims = []
        all_citations = []
        modified_paragraphs = list(paragraphs)
        papers_used = []
        citation_number = 1

        # Step 1: 提取所有段落的声明
        for i, paragraph in enumerate(paragraphs):
            claims = await self.claim_extractor.extract_claims(paragraph, i)
            all_claims.extend(claims)

        # Step 2: 为需要引用的声明搜索论文
        claims_needing_citation = [c for c in all_claims if c.needs_citation]
        claim_papers = await self.scholar_search.search_for_claims(
            claims_needing_citation,
            limit_per_claim=papers_per_claim
        )

        # Step 3: 重排序并选择最佳候选
        for i, claim in enumerate(claims_needing_citation):
            if i not in claim_papers or not claim_papers[i]:
                continue

            candidates = await self.evidence_rerank.rerank(
                claim, claim_papers[i], top_k=1
            )

            if candidates and auto_insert:
                # Step 4: 插入引用
                para_idx = claim.paragraph_index
                modified_para, inserts = self.citation_insert.insert_citations(
                    modified_paragraphs[para_idx],
                    candidates,
                    start_number=citation_number
                )
                modified_paragraphs[para_idx] = modified_para
                all_citations.extend(inserts)

                for ins in inserts:
                    papers_used.append(ins.paper)
                    citation_number += 1

        # Step 5: 审查文档
        analyses = await self.reviewer.review_document(
            modified_paragraphs, all_citations
        )

        # Step 6: 生成参考文献
        references = self.citation_insert.generate_references(
            papers_used, style=citation_style
        )

        # Step 7: 计算质量指标
        quality_metrics = self._calculate_quality_metrics(analyses, all_citations)

        return CitationWorkflowResult(
            modified_paragraphs=modified_paragraphs,
            references=references,
            citations=all_citations,
            paragraph_analyses=analyses,
            quality_metrics=quality_metrics,
            papers_used=papers_used
        )

    async def find_citations_for_paragraph(
        self,
        paragraph: str,
        paragraph_index: int = 0,
        limit: int = 3
    ) -> List[CitationCandidate]:
        """
        为单个段落查找引用候选（一键找引用功能）

        Args:
            paragraph: 段落文本
            paragraph_index: 段落索引
            limit: 返回数量

        Returns:
            CitationCandidate列表
        """
        # 提取声明
        claims = await self.claim_extractor.extract_claims(paragraph, paragraph_index)
        claims_needing_citation = [c for c in claims if c.needs_citation]

        if not claims_needing_citation:
            # 如果没有明确需要引用的声明，使用整个段落搜索
            keywords = re.findall(r'[\u4e00-\u9fa5a-zA-Z]{2,}', paragraph)
            keywords = [w for w in keywords if len(w) >= 2][:8]
            claims_needing_citation = [Claim(
                text=paragraph[:200],
                keywords=keywords,
                claim_type="fact",
                needs_citation=True,
                confidence=0.6,
                paragraph_index=paragraph_index,
                sentence_index=0
            )]

        # 搜索论文
        claim_papers = await self.scholar_search.search_for_claims(
            claims_needing_citation,
            limit_per_claim=limit * 2
        )

        # 合并所有论文并重排序
        all_papers = []
        for papers in claim_papers.values():
            all_papers.extend(papers)

        # 去重
        seen_ids = set()
        unique_papers = []
        for paper in all_papers:
            if paper.id not in seen_ids:
                seen_ids.add(paper.id)
                unique_papers.append(paper)

        # 使用第一个声明进行重排序
        if claims_needing_citation:
            candidates = await self.evidence_rerank.rerank(
                claims_needing_citation[0],
                unique_papers,
                top_k=limit
            )
            return candidates

        return []

    def _calculate_quality_metrics(
        self,
        analyses: List[ParagraphAnalysis],
        citations: List[CitationInsert]
    ) -> Dict[str, Any]:
        """计算引用质量指标"""
        total_paragraphs = len(analyses)
        paragraphs_with_citations = len(set(c.paragraph_index for c in citations))

        # 需要引用但未引用的段落
        uncited_needed = sum(
            1 for a in analyses
            if a.citation_status == "needs_citation" and a.citation_count == 0
        )

        # 强声明统计
        total_claims = sum(len(a.claims) for a in analyses)
        claims_needing_citation = sum(
            sum(1 for c in a.claims if c.needs_citation)
            for a in analyses
        )
        cited_claims = len(citations)

        # 来源多样性
        sources = set()
        for c in citations:
            if c.paper.source:
                sources.add(c.paper.source)

        return {
            "coverage_rate": paragraphs_with_citations / total_paragraphs if total_paragraphs > 0 else 0,
            "uncited_strong_claims": uncited_needed,
            "total_citations": len(citations),
            "total_claims": total_claims,
            "claims_needing_citation": claims_needing_citation,
            "citation_fulfillment_rate": cited_claims / claims_needing_citation if claims_needing_citation > 0 else 1.0,
            "source_diversity": len(sources),
            "sources_used": list(sources),
            "paragraphs_analyzed": total_paragraphs,
            "paragraphs_with_citations": paragraphs_with_citations
        }
