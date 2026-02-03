"""
笔记AI增强服务
提供：AI摘要生成、笔记优化润色、自动标签生成、思维导图生成
"""
import json
import logging
import uuid
from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy.orm import Session
from datetime import datetime

from services.ai_service import AIService, normalize_llm_output

logger = logging.getLogger(__name__)


class NoteAIService:
    """笔记AI增强服务"""

    def __init__(self, db: Session):
        self.db = db
        self.ai_service = AIService()

    async def generate_summary(
        self,
        content: str,
        summary_level: str = "standard",
        format_type: str = "bullet"
    ) -> Dict[str, Any]:
        """
        生成AI摘要

        Args:
            content: 笔记内容
            summary_level: brief(50字)/standard(200字)/detailed(500字)
            format_type: bullet(要点式)/paragraph(段落式)/structured(结构化)

        Returns:
            {summary, key_points, keywords, reading_time}
        """
        # 验证内容不为空
        if not content or not content.strip():
            return {
                "summary": "笔记内容为空，无法生成摘要",
                "key_points": ["请先添加笔记内容"],
                "keywords": [],
                "reading_time": "0分钟",
                "error": "empty_content"
            }

        # 验证内容长度（至少10个字符）
        if len(content.strip()) < 10:
            return {
                "summary": "笔记内容过短，建议至少输入10个字符以上的内容",
                "key_points": ["内容过短，无法提取有效信息"],
                "keywords": [],
                "reading_time": "少于1分钟",
                "error": "content_too_short"
            }

        # 根据摘要级别设置字数
        word_limits = {
            "brief": 50,
            "standard": 200,
            "detailed": 500
        }
        word_limit = word_limits.get(summary_level, 200)

        # 根据格式类型设置输出格式
        format_instructions = {
            "bullet": "使用要点式列表，每个要点一行",
            "paragraph": "使用连贯的段落形式",
            "structured": "使用结构化格式，包含标题和子标题"
        }
        format_instruction = format_instructions.get(format_type, "使用要点式列表")

        # 分块处理长笔记
        chunks = self._split_content(content, max_chars=3000)

        if len(chunks) > 1:
            # 多块处理：先对每块生成摘要，再合并
            chunk_summaries = []
            for chunk in chunks:
                chunk_summary = await self._summarize_chunk(chunk, word_limit // len(chunks))
                chunk_summaries.append(chunk_summary)
            combined_content = "\n\n".join(chunk_summaries)
        else:
            combined_content = content

        prompt = f"""请为以下笔记内容生成摘要。

笔记内容：
{combined_content}

要求：
1. 摘要字数控制在{word_limit}字左右
2. {format_instruction}
3. 提取3-5个关键点
4. 提取5-8个关键词
5. 估算阅读原文所需时间

【重要】你必须严格按照以下JSON格式输出，不要添加任何其他文字说明：
{{
    "summary": "摘要内容",
    "key_points": ["关键点1", "关键点2", "关键点3"],
    "keywords": ["关键词1", "关键词2", "关键词3"],
    "reading_time": "约X分钟"
}}

只输出JSON，不要输出其他任何内容。"""

        try:
            # 使用异步方法调用AI服务
            response, _ = await self.ai_service.chat_async(prompt)
            response = normalize_llm_output(response)
            logger.info(f"AI原始响应(前500字符): {response[:500]}")

            # 清理并解析JSON
            cleaned_json = self._clean_json(response)
            logger.info(f"清理后JSON(前500字符): {cleaned_json[:500]}")

            result = json.loads(cleaned_json)
            logger.info(f"摘要生成成功: {result.get('summary', '')[:100]}...")
            return result
        except json.JSONDecodeError as e:
            logger.error(f"JSON解析失败: {e}, 原始响应: {response[:500]}")
            # 尝试从文本中提取关键信息
            return self._fallback_summary(content, word_limit, response)
        except Exception as e:
            logger.error(f"生成摘要失败: {e}", exc_info=True)
            # 返回默认值
            return {
                "summary": content[:word_limit] + "...",
                "key_points": ["内容摘要生成失败，请重试"],
                "keywords": [],
                "reading_time": f"约{len(content) // 500 + 1}分钟",
                "error": str(e)
            }

    async def optimize_note(
        self,
        content: str,
        optimize_type: str = "clarity",
        target_style: str = "academic",
        keep_original: bool = True
    ) -> Dict[str, Any]:
        """
        优化润色笔记

        Args:
            content: 原始内容
            optimize_type: clarity(清晰度)/completeness(完整性)/style(风格)/structure(结构)
            target_style: academic(学术)/concise(简洁)/casual(口语)
            keep_original: 是否保留原文对比

        Returns:
            {original, optimized, changes, suggestions}
        """
        optimize_instructions = {
            "clarity": "优化语法和表达，使内容更清晰易懂",
            "completeness": "补充遗漏的概念和细节，使内容更完整",
            "style": f"调整为{target_style}风格",
            "structure": "重新组织结构，使层次更清晰"
        }

        style_descriptions = {
            "academic": "学术严谨的风格，使用专业术语",
            "concise": "简洁明了的风格，去除冗余",
            "casual": "通俗易懂的口语化风格"
        }

        instruction = optimize_instructions.get(optimize_type, "优化内容")
        style_desc = style_descriptions.get(target_style, "")

        prompt = f"""请对以下笔记内容进行优化。

原始内容：
{content}

优化要求：
1. {instruction}
2. 目标风格：{style_desc}
3. 保持原意不变
4. 记录所有修改

请用JSON格式输出：
{{
    "optimized": "优化后的完整内容",
    "changes": [
        {{"type": "补充", "content": "补充的内容描述"}},
        {{"type": "优化", "content": "优化的语句描述"}},
        {{"type": "修正", "content": "修正的错误描述"}}
    ],
    "suggestions": ["进一步改进建议1", "建议2"]
}}"""

        try:
            response, _ = await self.ai_service.chat_async(prompt)
            response = normalize_llm_output(response)
            logger.info(f"优化笔记AI响应(前500字符): {response[:500]}")

            result = json.loads(self._clean_json(response))

            if keep_original:
                result["original"] = content

            return result
        except Exception as e:
            logger.error(f"优化笔记失败: {e}", exc_info=True)
            return {
                "original": content if keep_original else None,
                "optimized": content,
                "changes": [],
                "suggestions": ["优化失败，请重试"],
                "error": str(e)
            }

    async def generate_tags(
        self,
        content: str,
        title: str = "",
        tag_count: int = 5,
        tag_type: str = "auto"
    ) -> Dict[str, Any]:
        """
        生成AI标签

        Args:
            content: 笔记内容
            title: 笔记标题
            tag_count: 生成标签数量
            tag_type: auto/knowledge/concept/difficulty

        Returns:
            {tags, knowledge_points, suggested_courses}
        """
        type_instructions = {
            "auto": "自动识别所有类型的标签",
            "knowledge": "只生成知识领域标签（如：机器学习、数据库）",
            "concept": "只生成具体概念标签（如：线性回归、B+树）",
            "difficulty": "只生成难度标签（如：基础、进阶、难点、重点）"
        }

        instruction = type_instructions.get(tag_type, "自动识别所有类型的标签")

        prompt = f"""请为以下笔记生成标签。

标题：{title}
内容：{content[:2000]}

要求：
1. {instruction}
2. 生成{tag_count}个标签
3. 为每个标签标注类型和置信度
4. 提取主要知识点

请用JSON格式输出：
{{
    "tags": [
        {{"name": "标签名", "type": "knowledge/concept/difficulty", "confidence": 0.95}},
        {{"name": "标签名2", "type": "concept", "confidence": 0.88}}
    ],
    "knowledge_points": ["知识点1", "知识点2"],
    "suggested_courses": []
}}"""

        try:
            response, _ = await self.ai_service.chat_async(prompt)
            response = normalize_llm_output(response)
            logger.info(f"AI原始响应: {response[:500]}")  # 记录前500字符
            cleaned = self._clean_json(response)
            logger.info(f"清理后JSON: {cleaned[:500]}")
            result = json.loads(cleaned)
            logger.info(f"解析结果: {result}")
            return result
        except Exception as e:
            logger.error(f"生成标签失败: {e}", exc_info=True)
            return {
                "tags": [],
                "knowledge_points": [],
                "suggested_courses": [],
                "error": str(e)
            }

    async def generate_mindmap(
        self,
        content: str,
        title: str = "",
        map_type: str = "hierarchy",
        max_depth: int = 3
    ) -> Dict[str, Any]:
        """
        生成思维导图

        Args:
            content: 笔记内容
            title: 笔记标题（作为中心主题）
            map_type: hierarchy(层次结构)/freestyle(自由发散)/logic(逻辑流程)
            max_depth: 最大层级深度

        Returns:
            {map_data: {nodes, edges}, summary}
        """
        type_instructions = {
            "hierarchy": "生成层次结构图，体现概念的父子关系",
            "freestyle": "生成自由发散式思维导图，从中心向外扩展",
            "logic": "生成逻辑流程图，体现因果关系和推理过程"
        }

        instruction = type_instructions.get(map_type, "生成层次结构图")
        root_label = title if title else "中心主题"

        prompt = f"""请根据以下笔记内容生成思维导图数据。

笔记内容：
{content[:3000]}

要求：
1. {instruction}
2. 最大层级深度为{max_depth}层
3. 中心主题为：{root_label}
4. 每个节点包含id、label、level、parent

请用JSON格式输出：
{{
    "nodes": [
        {{"id": "root", "label": "{root_label}", "level": 0}},
        {{"id": "1", "label": "子主题1", "level": 1, "parent": "root"}},
        {{"id": "1-1", "label": "细节1", "level": 2, "parent": "1"}}
    ],
    "edges": [
        {{"source": "root", "target": "1"}},
        {{"source": "1", "target": "1-1"}}
    ],
    "summary": "思维导图说明"
}}"""

        try:
            response, _ = await self.ai_service.chat_async(prompt)
            response = normalize_llm_output(response)
            logger.info(f"思维导图AI响应(前500字符): {response[:500]}")

            result = json.loads(self._clean_json(response))
            return {
                "map_data": {
                    "nodes": result.get("nodes", []),
                    "edges": result.get("edges", [])
                },
                "summary": result.get("summary", "")
            }
        except Exception as e:
            logger.error(f"生成思维导图失败: {e}", exc_info=True)
            return {
                "map_data": {
                    "nodes": [{"id": "root", "label": root_label, "level": 0}],
                    "edges": []
                },
                "summary": "生成失败",
                "error": str(e)
            }

    def _split_content(self, content: str, max_chars: int = 3000) -> List[str]:
        """分块处理长内容"""
        if len(content) <= max_chars:
            return [content]

        chunks = []
        paragraphs = content.split('\n\n')
        current_chunk = ""

        for para in paragraphs:
            if len(current_chunk) + len(para) <= max_chars:
                current_chunk += para + "\n\n"
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = para + "\n\n"

        if current_chunk:
            chunks.append(current_chunk.strip())

        return chunks if chunks else [content]

    async def _summarize_chunk(self, chunk: str, word_limit: int) -> str:
        """对单个块生成摘要"""
        prompt = f"请用{word_limit}字左右概括以下内容的要点：\n\n{chunk}"
        try:
            response, _ = await self.ai_service.chat_async(prompt)
            return normalize_llm_output(response)
        except Exception as e:
            logger.warning(f"块摘要生成失败: {e}")
            return chunk[:word_limit]

    def _fallback_summary(self, content: str, word_limit: int, ai_response: str = "") -> Dict[str, Any]:
        """
        降级处理：当JSON解析失败时，尝试从AI响应中提取信息
        """
        logger.info("使用降级方案生成摘要")

        # 尝试从AI响应中提取文本内容
        summary_text = ai_response if ai_response else content[:word_limit]

        # 简单的关键词提取（基于词频）
        import re
        words = re.findall(r'[\u4e00-\u9fa5]+', content)
        word_freq = {}
        for word in words:
            if len(word) >= 2:  # 只统计2字以上的词
                word_freq[word] = word_freq.get(word, 0) + 1

        # 取前5个高频词作为关键词
        keywords = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:5]
        keywords = [word for word, _ in keywords]

        return {
            "summary": summary_text[:word_limit] + "...",
            "key_points": ["AI响应格式异常，已使用降级方案"],
            "keywords": keywords,
            "reading_time": f"约{len(content) // 500 + 1}分钟",
            "fallback": True
        }

    def _clean_json(self, content: str) -> str:
        """清理JSON响应，提取第一个完整的JSON对象"""
        content = content.strip()

        # 移除markdown代码块标记
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]

        content = content.strip()

        # 尝试找到第一个完整的JSON对象
        # 查找第一个 { 和对应的 }
        start_idx = content.find('{')
        if start_idx == -1:
            return content

        # 使用栈来匹配括号，找到完整的JSON对象
        brace_count = 0
        in_string = False
        escape_next = False

        for i in range(start_idx, len(content)):
            char = content[i]

            if escape_next:
                escape_next = False
                continue

            if char == '\\':
                escape_next = True
                continue

            if char == '"' and not escape_next:
                in_string = not in_string
                continue

            if not in_string:
                if char == '{':
                    brace_count += 1
                elif char == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        # 找到完整的JSON对象
                        return content[start_idx:i+1]

        # 如果没有找到完整的JSON对象，返回原内容
        return content


def get_note_ai_service(db: Session) -> NoteAIService:
    """获取笔记AI服务实例"""
    return NoteAIService(db)
