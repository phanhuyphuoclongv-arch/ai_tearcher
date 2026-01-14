"""
Editor Action API Router
编辑器动作相关的API路由
"""
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from pydantic import BaseModel

from database import get_db
from models import User
from utils.auth import get_current_user
from services.editor_action_service import (
    EditorActionGenerator, BlockAIAssistant, EditorAction, ActionType
)

router = APIRouter(prefix="/editor", tags=["编辑器动作"])


# ==================== 请求/响应模型 ====================

class RewriteRequest(BaseModel):
    """改写请求"""
    block_id: str
    content: str
    instruction: str
    context: Optional[Dict[str, Any]] = None


class BlockAIRequest(BaseModel):
    """块级AI请求"""
    block_id: str
    content: str
    prompt: str
    context: Optional[Dict[str, Any]] = None


class ApplyActionRequest(BaseModel):
    """应用动作请求"""
    action: Dict[str, Any]
    document_id: Optional[str] = None


class GenerateChartRequest(BaseModel):
    """生成图表请求"""
    data: str  # CSV或JSON数据
    chart_type: Optional[str] = None  # bar, line, pie, scatter
    description: Optional[str] = None  # 用户描述
    target_block_id: Optional[str] = None


class OutlineToContentRequest(BaseModel):
    """大纲转正文请求"""
    outline: List[Dict[str, Any]]
    generate_draft: bool = False
    context: Optional[Dict[str, Any]] = None


# ==================== API 端点 ====================

@router.post("/action/rewrite", summary="生成改写动作")
async def generate_rewrite_action(
    request: RewriteRequest,
    current_user: User = Depends(get_current_user)
):
    """
    生成改写动作（扩写/精简/学术化等）

    返回 EditorAction，前端可选择应用或放弃
    """
    try:
        generator = EditorActionGenerator()
        action = await generator.generate_rewrite_action(
            block_id=request.block_id,
            original_content=request.content,
            instruction=request.instruction,
            context=request.context
        )
        return {"action": action.to_dict()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成改写动作失败: {str(e)}")


@router.post("/action/expand", summary="生成扩写动作")
async def generate_expand_action(
    request: RewriteRequest,
    current_user: User = Depends(get_current_user)
):
    """生成扩写动作"""
    try:
        generator = EditorActionGenerator()
        action = await generator.generate_expand_action(
            block_id=request.block_id,
            original_content=request.content,
            context=request.context
        )
        return {"action": action.to_dict()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成扩写动作失败: {str(e)}")


@router.post("/action/condense", summary="生成精简动作")
async def generate_condense_action(
    request: RewriteRequest,
    current_user: User = Depends(get_current_user)
):
    """生成精简动作"""
    try:
        generator = EditorActionGenerator()
        action = await generator.generate_condense_action(
            block_id=request.block_id,
            original_content=request.content,
            context=request.context
        )
        return {"action": action.to_dict()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成精简动作失败: {str(e)}")


@router.post("/action/academic", summary="生成学术化动作")
async def generate_academic_action(
    request: RewriteRequest,
    current_user: User = Depends(get_current_user)
):
    """生成学术化改写动作"""
    try:
        generator = EditorActionGenerator()
        action = await generator.generate_academic_action(
            block_id=request.block_id,
            original_content=request.content,
            context=request.context
        )
        return {"action": action.to_dict()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成学术化动作失败: {str(e)}")


@router.post("/action/ask-ai", summary="块级AI问答")
async def ask_block_ai(
    request: BlockAIRequest,
    current_user: User = Depends(get_current_user)
):
    """
    对块内容提问AI，返回可执行的动作列表

    用户可以对单个块提出任意问题或指令，AI返回修改方案
    """
    try:
        assistant = BlockAIAssistant()
        actions = await assistant.ask_ai(
            block_id=request.block_id,
            block_content=request.content,
            user_prompt=request.prompt,
            context=request.context
        )
        return {
            "actions": [a.to_dict() for a in actions],
            "total": len(actions)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI处理失败: {str(e)}")


@router.post("/action/generate-chart", summary="生成图表")
async def generate_chart(
    request: GenerateChartRequest,
    current_user: User = Depends(get_current_user)
):
    """
    根据数据生成图表配置

    支持从CSV/JSON数据或自然语言描述生成ECharts配置
    """
    try:
        from services.ai_service import AIService
        import json
        import re

        ai_service = AIService()

        prompt = f"""请根据以下数据生成ECharts图表配置。

数据：
{request.data}

{f'图表类型要求：{request.chart_type}' if request.chart_type else '请自动选择最合适的图表类型'}
{f'用户描述：{request.description}' if request.description else ''}

请返回一个完整的ECharts option配置（JSON格式），包含：
1. title - 图表标题
2. tooltip - 提示框
3. legend - 图例（如果需要）
4. xAxis/yAxis - 坐标轴（如果需要）
5. series - 数据系列

只返回JSON配置，不要其他内容。"""

        response, _ = ai_service.chat(prompt)

        # 提取JSON
        json_match = re.search(r'\{[\s\S]*\}', response)
        if json_match:
            chart_spec = json.loads(json_match.group())
        else:
            raise Exception("无法解析图表配置")

        generator = EditorActionGenerator()
        action = await generator.generate_chart_action(
            target_block_id=request.target_block_id or "new",
            chart_spec=chart_spec
        )

        return {
            "action": action.to_dict(),
            "chartSpec": chart_spec
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成图表失败: {str(e)}")


@router.post("/action/outline-to-content", summary="大纲转正文")
async def outline_to_content(
    request: OutlineToContentRequest,
    current_user: User = Depends(get_current_user)
):
    """
    将大纲转换为正文块结构

    可选择是否同时生成草稿内容
    """
    try:
        from services.ai_service import AIService

        ai_service = AIService()
        generator = EditorActionGenerator()
        actions = []

        def process_outline_item(item, level=2):
            """递归处理大纲项"""
            nonlocal actions

            # 添加标题块
            actions.append(EditorAction(
                id=generator._generate_action_id(),
                type=ActionType.INSERT,
                position="end",
                content=item.get("title", ""),
                block_type="heading",
                heading_level=level
            ).to_dict())

            # 如果需要生成草稿
            if request.generate_draft and item.get("title"):
                try:
                    context = request.context or {}
                    prompt = f"""请为以下章节标题生成一段简短的草稿内容（100-200字）。

章节标题：{item.get("title")}
文章主题：{context.get('title', '未知')}
目标受众：{context.get('audience', '通用')}
语气风格：{context.get('tone', '专业')}

请直接输出内容，不要包含标题或其他前缀。"""

                    draft, _ = ai_service.chat(prompt)
                    content = draft.strip()
                except:
                    content = ""
            else:
                content = ""

            # 添加段落块
            actions.append(EditorAction(
                id=generator._generate_action_id(),
                type=ActionType.INSERT,
                position="end",
                content=content,
                block_type="paragraph"
            ).to_dict())

            # 处理子项
            for child in item.get("children", []):
                process_outline_item(child, level + 1)

        # 处理所有大纲项
        for item in request.outline:
            process_outline_item(item)

        return {
            "actions": actions,
            "total": len(actions),
            "message": f"已生成 {len(actions)} 个内容块"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"大纲转正文失败: {str(e)}")


@router.post("/action/batch", summary="批量执行动作")
async def batch_actions(
    actions: List[Dict[str, Any]] = Body(...),
    current_user: User = Depends(get_current_user)
):
    """
    批量执行多个编辑器动作

    用于一次性应用多个修改
    """
    try:
        results = []
        for action in actions:
            results.append({
                "action_id": action.get("id"),
                "success": True,
                "message": "动作已记录，等待前端执行"
            })

        return {
            "results": results,
            "total": len(results),
            "success_count": len([r for r in results if r["success"]])
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量执行失败: {str(e)}")


# ==================== 文档审阅相关请求模型 ====================

class DocumentReviewRequest(BaseModel):
    """文档审阅请求"""
    title: str
    summary: str = ""
    blocks: List[Dict[str, Any]]
    citations: List[Dict[str, Any]] = []


class FixIssueRequest(BaseModel):
    """修复问题请求"""
    block_id: str
    content: str
    issue: Dict[str, Any]


# ==================== 文档审阅 API 端点 ====================

@router.post("/action/review-document", summary="AI文档审阅")
async def review_document(
    request: DocumentReviewRequest,
    current_user: User = Depends(get_current_user)
):
    """
    AI审阅文档，返回问题列表和质量评分

    检查内容包括：
    - 结构完整性
    - 引用覆盖率
    - 语法和表达
    - 逻辑连贯性
    - 学术规范性
    """
    try:
        from services.ai_service import AIService
        import json
        import re

        ai_service = AIService()

        # 构建文档内容摘要
        content_summary = f"标题: {request.title}\n摘要: {request.summary}\n\n"
        for idx, block in enumerate(request.blocks):
            block_type = block.get("type", "paragraph")
            block_content = block.get("content", "")[:200]
            has_citation = len(block.get("citations", [])) > 0
            content_summary += f"[{idx}] ({block_type}) {block_content}{'...' if len(block.get('content', '')) > 200 else ''} {'[有引用]' if has_citation else ''}\n"

        prompt = f"""请作为学术论文审稿专家，审阅以下文档并指出问题。

文档内容：
{content_summary}

引用数量: {len(request.citations)}

请以JSON格式返回审阅结果，包含：
1. issues: 问题列表，每个问题包含：
   - severity: 严重程度 (error/warning/info/suggestion)
   - category: 问题类别 (structure/citation/grammar/logic/format)
   - message: 问题描述
   - block_index: 相关段落索引（-1表示全局问题）
   - suggestion: 修改建议
2. quality_scores: 质量评分（0-100）
   - structure: 结构完整性
   - readability: 可读性
   - citations: 引用覆盖率
   - terminology: 术语规范性

只返回JSON，不要其他内容。"""

        response, _ = ai_service.chat(prompt)

        # 解析JSON响应
        json_match = re.search(r'\{[\s\S]*\}', response)
        if json_match:
            result = json.loads(json_match.group())
        else:
            result = {
                "issues": [],
                "quality_scores": {
                    "structure": 75,
                    "readability": 80,
                    "citations": 60,
                    "terminology": 70
                }
            }

        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"文档审阅失败: {str(e)}")


@router.post("/action/fix-issue", summary="自动修复问题")
async def fix_issue(
    request: FixIssueRequest,
    current_user: User = Depends(get_current_user)
):
    """
    根据问题描述自动修复内容
    """
    try:
        from services.ai_service import AIService

        ai_service = AIService()

        issue = request.issue
        prompt = f"""请修复以下文本中的问题。

原文：
{request.content}

问题类型: {issue.get('category', '未知')}
问题描述: {issue.get('message', '未知问题')}
修改建议: {issue.get('suggestion', '无')}

请直接输出修复后的文本，不要包含任何解释或前缀。保持原文的整体结构和风格。"""

        fixed_content, _ = ai_service.chat(prompt)

        return {
            "fixed_content": fixed_content.strip(),
            "original_content": request.content,
            "issue": issue
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"自动修复失败: {str(e)}")


# ==================== AI审稿功能 ====================

class AIReviewRequest(BaseModel):
    """AI审稿请求"""
    title: str
    summary: str = ""
    blocks: List[Dict[str, Any]]
    citations: List[Dict[str, Any]] = []
    target_journal: str
    custom_criteria: str = ""


@router.post("/action/ai-review", summary="AI学术审稿")
async def ai_review(
    request: AIReviewRequest,
    current_user: User = Depends(get_current_user)
):
    """
    AI学术审稿，按目标期刊标准评估论文

    返回结构化审稿意见，包括：
    - 总体评价和决定
    - 分项评分（创新性、方法论、实验等）
    - 优点和问题列表
    - 修改建议
    - 期刊匹配度分析
    """
    try:
        from services.ai_service import AIService
        import json
        import re

        ai_service = AIService()

        # 构建文档内容
        content_text = f"标题: {request.title}\n摘要: {request.summary}\n\n"
        for idx, block in enumerate(request.blocks):
            block_type = block.get("type", "paragraph")
            block_content = block.get("content", "")
            content_text += f"[{idx}] ({block_type}) {block_content}\n\n"

        # 期刊标准描述
        journal_standards = {
            "nature": "Nature: 顶级综合期刊，要求极高创新性、广泛影响力、严谨方法论",
            "science": "Science: 顶级综合期刊，要求突破性发现、跨学科影响",
            "cell": "Cell: 顶级生物期刊，要求重大生物学发现",
            "ieee_tpami": "IEEE TPAMI: 顶级计算机视觉/模式识别期刊，要求理论深度和实验充分",
            "acm_computing": "ACM Computing Surveys: 综述期刊，要求全面系统的文献回顾",
            "neurips": "NeurIPS: 顶级AI/ML会议，要求方法创新和理论贡献",
            "icml": "ICML: 顶级机器学习会议，要求算法创新和理论分析",
            "cvpr": "CVPR: 顶级计算机视觉会议，要求视觉任务的创新方法",
            "acl": "ACL: 顶级NLP会议，要求语言理解/生成的创新",
            "emnlp": "EMNLP: 顶级NLP会议，要求实证研究和方法创新",
            "chinese_core": "中文核心期刊: 要求学术规范、论证充分",
            "cssci": "CSSCI: 社科核心期刊，要求理论深度和现实意义",
            "custom": f"自定义标准: {request.custom_criteria}" if request.custom_criteria else "通用学术标准"
        }

        journal_desc = journal_standards.get(request.target_journal, "通用学术标准")

        prompt = f"""请作为资深学术审稿专家，按照{journal_desc}的标准，对以下论文进行全面审稿。

论文内容：
{content_text}

引用数量: {len(request.citations)}

请以JSON格式返回审稿结果，包含以下字段：

1. decision: 审稿决定，必须是以下之一：
   - "Strong Accept" (强烈接受)
   - "Accept" (接受)
   - "Weak Accept" (弱接受)
   - "Borderline" (边界)
   - "Weak Reject" (弱拒绝)
   - "Reject" (拒绝)
   - "Strong Reject" (强烈拒绝)

2. overallScore: 总分 (0-100)

3. confidence: 审稿置信度 (1-5)

4. dimensions: 分项评分，每项包含score(1-10)和comment，包括：
   - novelty: 创新性
   - methodology: 方法论
   - experiments: 实验设计
   - presentation: 写作质量
   - related_work: 相关工作
   - impact: 影响力

5. strengths: 主要优点列表 (字符串数组)

6. weaknesses: 主要问题列表，每项包含：
   - issue: 问题描述
   - suggestion: 修改建议
   - blockIndex: 相关段落索引 (-1表示全局问题)

7. suggestions: 修改建议列表，每项包含：
   - priority: 优先级 (high/medium/low)
   - category: 类别 (如"方法论"、"实验"、"写作"等)
   - content: 建议内容
   - example: 示例 (可选)

8. journalFit: 期刊匹配度分析
   - score: 匹配度 (0-100)
   - analysis: 分析说明
   - alternativeJournals: 推荐替代期刊列表

只返回JSON，不要其他内容。"""

        response, _ = ai_service.chat(prompt)

        # 解析JSON响应
        json_match = re.search(r'\{[\s\S]*\}', response)
        if json_match:
            result = json.loads(json_match.group())
        else:
            # 返回默认结果
            result = {
                "decision": "Borderline",
                "overallScore": 60,
                "confidence": 3,
                "dimensions": {
                    "novelty": {"score": 6, "comment": "创新性一般"},
                    "methodology": {"score": 6, "comment": "方法论基本合理"},
                    "experiments": {"score": 6, "comment": "实验设计需要加强"},
                    "presentation": {"score": 7, "comment": "写作质量尚可"},
                    "related_work": {"score": 6, "comment": "相关工作覆盖不够全面"},
                    "impact": {"score": 5, "comment": "影响力有限"}
                },
                "strengths": ["主题有一定研究价值"],
                "weaknesses": [{"issue": "无法解析详细审稿意见", "suggestion": "请重试", "blockIndex": -1}],
                "suggestions": [],
                "journalFit": {"score": 50, "analysis": "需要进一步评估", "alternativeJournals": []}
            }

        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI审稿失败: {str(e)}")
