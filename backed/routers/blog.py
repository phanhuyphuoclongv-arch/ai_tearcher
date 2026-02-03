"""
Blog Generation API Router
博客生成相关的API路由
"""
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from typing import List, Dict, Any

from database import get_db
from models import User
from schemas.blog import (
    GenerateFromChatRequest,
    GenerateFromAttemptRequest,
    UpdateBlogRequest,
    BlogResponse,
    BlogListResponse,
    BlogGenerationResponse,
    CitationSchema,
    PublishToPlatformRequest
)
from services.blog_service import BlogGenerationService
from services.blog_publisher_service import get_blog_publisher_service
from utils.auth import get_current_user
from config import settings


router = APIRouter(prefix="/blog", tags=["博客生成"])


def check_blog_feature_enabled():
    """检查博客功能是否启用"""
    if not getattr(settings, 'BLOG_ENABLED', True):
        raise HTTPException(status_code=403, detail="博客功能未启用")


# ==================== 列表接口（必须在参数化路由之前） ====================

@router.get("/", response_model=BlogListResponse, summary="获取博客列表")
async def list_blogs(
    blog_type: str = None,
    status: str = None,
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取当前用户的博客列表

    - **blog_type**: 博客类型过滤 (study_notes/wrong_answer_review)
    - **status**: 状态过滤 (draft/published)
    - **limit**: 返回数量限制（默认20）
    """
    check_blog_feature_enabled()

    blog_service = BlogGenerationService(db)
    blogs = blog_service.list_blogs(
        user_id=current_user.id,
        blog_type=blog_type,
        status=status,
        limit=limit
    )

    return BlogListResponse(
        total=len(blogs),
        blogs=[BlogResponse.model_validate(blog) for blog in blogs]
    )


# ==================== 生成接口 ====================

@router.post("/generate", summary="自定义内容生成博客")
async def generate_blog(
    topic: str = Body(...),
    content: str = Body(default=""),
    style: str = Body(default="tutorial"),
    language: str = Body(default="zh"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    从自定义主题和内容生成博客

    - **topic**: 博客主题
    - **content**: 内容要点（可选）
    - **style**: 博客风格 (tutorial/technical/experience/beginner/comparison)
    - **language**: 语言 (zh/en)
    """
    check_blog_feature_enabled()

    if not topic:
        raise HTTPException(status_code=400, detail="请输入博客主题")

    try:
        blog_service = BlogGenerationService(db)

        # 构建生成提示
        style_prompts = {
            'tutorial': '教程式风格，步骤清晰，适合初学者',
            'technical': '技术分析风格，深度解读，适合专业人士',
            'experience': '经验分享风格，实战总结，注重实用性',
            'beginner': '入门指南风格，通俗易懂，循序渐进',
            'comparison': '对比评测风格，客观分析，多角度比较'
        }

        prompt = f"""请根据以下主题生成一篇高质量的技术博客文章：

主题：{topic}

{f'内容要点：{content}' if content else ''}

风格要求：{style_prompts.get(style, style_prompts['tutorial'])}

语言：{'中文' if language == 'zh' else 'English'}

请生成包含以下部分的完整博客：
1. 引人入胜的标题
2. 简介/背景
3. 主要内容（分章节）
4. 代码示例（如适用）
5. 总结

请使用Markdown格式输出。"""

        # 调用AI生成
        from services.ai_service import AIService
        ai_service = AIService()
        generated_content, _ = await ai_service.chat_async(
            question=prompt,
            system_prompt="你是一位专业的技术博客作者，擅长撰写清晰、有深度的技术文章。"
        )

        # 提取标题（假设第一行是标题）
        lines = generated_content.strip().split('\n')
        title = topic
        for line in lines:
            if line.startswith('# '):
                title = line[2:].strip()
                break

        # 保存到数据库
        from models import BlogPost
        import uuid

        blog_post = BlogPost(
            user_id=current_user.id,
            source_type="custom",
            blog_type="custom",
            title=title,
            status="draft",
            content_md=generated_content,
            trace_id=str(uuid.uuid4()),
            generation_params={
                "topic": topic,
                "style": style,
                "language": language
            }
        )
        db.add(blog_post)
        db.commit()
        db.refresh(blog_post)

        return {
            "blog": {
                "id": blog_post.id,
                "title": blog_post.title,
                "content": blog_post.content_md,
                "status": blog_post.status,
                "create_time": blog_post.create_time
            },
            "message": "博客生成成功"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"博客生成失败: {str(e)}")


@router.post("/generate_from_chat", response_model=BlogGenerationResponse, summary="从聊天历史生成博客")
async def generate_from_chat(
    request: GenerateFromChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    从聊天历史生成学习笔记博客

    - **conversation_id**: 对话会话ID
    - **blog_type**: 博客类型 (study_notes)
    - **length**: 长度 (short/medium/long)
    - **style**: 风格 (formal/casual)
    - **language**: 语言 (zh/en)

    返回生成的博客和引用列表
    """
    check_blog_feature_enabled()

    try:
        blog_service = BlogGenerationService(db)
        blog_post, citations = blog_service.generate_from_chat(
            user_id=current_user.id,
            conversation_id=request.conversation_id,
            blog_type=request.blog_type,
            length=request.length,
            style=request.style,
            language=request.language
        )

        # 转换为响应模型
        citation_schemas = [
            CitationSchema(
                doc_id=c.doc_id,
                source=c.source,
                page=c.page,
                chunk_id=c.chunk_id,
                snippet=c.snippet,
                score=c.score,
                section_title=c.section_title
            )
            for c in citations
        ]

        return BlogGenerationResponse(
            blog=BlogResponse.model_validate(blog_post),
            citations=citation_schemas,
            message="博客生成成功"
        )

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"博客生成失败: {str(e)}")


@router.post("/generate_from_attempt", response_model=BlogGenerationResponse, summary="从答题记录生成博客")
async def generate_from_attempt(
    request: GenerateFromAttemptRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    从答题记录生成错题复习博客

    - **attempt_ids**: 答题记录ID列表
    - **blog_type**: 博客类型 (wrong_answer_review)
    - **length**: 长度 (short/medium/long)
    - **style**: 风格 (formal/casual)
    - **language**: 语言 (zh/en)

    返回生成的博客和引用列表
    """
    check_blog_feature_enabled()

    try:
        blog_service = BlogGenerationService(db)
        blog_post, citations = blog_service.generate_from_attempt(
            user_id=current_user.id,
            attempt_ids=request.attempt_ids,
            blog_type=request.blog_type,
            length=request.length,
            style=request.style,
            language=request.language
        )

        # 转换为响应模型
        citation_schemas = [
            CitationSchema(
                doc_id=c.doc_id,
                source=c.source,
                page=c.page,
                chunk_id=c.chunk_id,
                snippet=c.snippet,
                score=c.score,
                section_title=c.section_title
            )
            for c in citations
        ]

        return BlogGenerationResponse(
            blog=BlogResponse.model_validate(blog_post),
            citations=citation_schemas,
            message="错题复习博客生成成功"
        )

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"博客生成失败: {str(e)}")


@router.get("/{blog_id}", response_model=BlogResponse, summary="获取博客详情")
async def get_blog(
    blog_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取指定博客的详细信息

    - **blog_id**: 博客ID
    """
    check_blog_feature_enabled()

    blog_service = BlogGenerationService(db)
    blog = blog_service.get_blog(blog_id, current_user.id)

    if not blog:
        raise HTTPException(status_code=404, detail="博客不存在")

    return BlogResponse.model_validate(blog)


@router.put("/{blog_id}", response_model=BlogResponse, summary="更新博客")
async def update_blog(
    blog_id: int,
    request: UpdateBlogRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    更新博客内容

    - **blog_id**: 博客ID
    - **title**: 新标题（可选）
    - **content_md**: 新内容（可选）
    """
    check_blog_feature_enabled()

    try:
        blog_service = BlogGenerationService(db)
        blog = blog_service.update_blog(
            blog_id=blog_id,
            user_id=current_user.id,
            title=request.title,
            content_md=request.content_md
        )

        return BlogResponse.model_validate(blog)

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新失败: {str(e)}")


@router.post("/{blog_id}/publish", response_model=BlogResponse, summary="发布博客")
async def publish_blog(
    blog_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    发布博客（从草稿状态变为已发布）

    - **blog_id**: 博客ID
    """
    check_blog_feature_enabled()

    try:
        blog_service = BlogGenerationService(db)
        blog = blog_service.publish_blog(blog_id, current_user.id)

        return BlogResponse.model_validate(blog)

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"发布失败: {str(e)}")


@router.delete("/{blog_id}", summary="删除博客")
async def delete_blog(
    blog_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """删除指定博客"""
    check_blog_feature_enabled()

    blog_service = BlogGenerationService(db)
    blog = blog_service.get_blog(blog_id, current_user.id)

    if not blog:
        raise HTTPException(status_code=404, detail="博客不存在")

    db.delete(blog)
    db.commit()

    return {"message": "删除成功"}


# ==================== 多平台发布API ====================

@router.post("/publish/{platform}", summary="发布博客到指定平台")
async def publish_to_platform(
    platform: str,
    request: PublishToPlatformRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    发布博客到指定平台

    - **platform**: 平台标识 (csdn/juejin/zhihu/notion/github/telegram)
    - **blog_id**: 博客ID
    - **title**: 博客标题
    - **content**: 博客内容(Markdown)
    - **tags**: 标签列表
    - **config**: 平台配置信息
    """
    print(f"[发布API] 收到发布请求: platform={platform}, blog_id={request.blog_id}")
    print(f"[发布API] 标题: {request.title[:50] if len(request.title) > 50 else request.title}")
    print(f"[发布API] 内容长度: {len(request.content)}")
    print(f"[发布API] 配置keys: {list(request.config.keys()) if request.config else 'None'}")

    check_blog_feature_enabled()

    supported_platforms = ['csdn', 'juejin', 'zhihu', 'notion', 'github', 'telegram']
    if platform not in supported_platforms:
        raise HTTPException(status_code=400, detail=f"不支持的平台: {platform}")

    try:
        publisher = get_blog_publisher_service()
        blog_data = {
            'title': request.title,
            'content': request.content,
            'tags': request.tags
        }

        result = await publisher.publish(platform, blog_data, request.config)

        return {
            'success': True,
            'platform': platform,
            'url': result.get('url', ''),
            'message': '发布成功'
        }

    except ValueError as e:
        print(f"[发布API] ValueError: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        print(f"[发布API] Exception: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"发布失败: {str(e)}")


@router.post("/test-platform/{platform}", summary="测试平台连接")
async def test_platform_connection(
    platform: str,
    config: Dict[str, Any] = Body(..., embed=True),
    current_user: User = Depends(get_current_user)
):
    """
    测试平台连接是否正常

    - **platform**: 平台标识
    - **config**: 平台配置信息
    """
    import traceback
    print(f"[平台测试] 平台: {platform}")
    print(f"[平台测试] 配置keys: {list(config.keys()) if config else 'None'}")

    supported_platforms = ['csdn', 'juejin', 'zhihu', 'notion', 'github', 'telegram']
    if platform not in supported_platforms:
        raise HTTPException(status_code=400, detail=f"不支持的平台: {platform}")

    try:
        publisher = get_blog_publisher_service()
        print(f"[平台测试] 开始测试连接...")
        success = await publisher.test_connection(platform, config)
        print(f"[平台测试] 测试结果: {success}")

        if success:
            return {'success': True, 'message': '连接测试成功'}
        else:
            raise HTTPException(status_code=400, detail="连接测试失败，请检查配置")

    except ValueError as e:
        print(f"[平台测试] ValueError: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        print(f"[平台测试] Exception: {type(e).__name__}: {str(e)}")
        print(f"[平台测试] Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"测试失败: {str(e)}")


# ==================== 博客工作台API（BlogStudio前端需要） ====================

@router.post("/generate-outline", summary="生成博客大纲")
async def generate_outline(
    topic: str = Body(...),
    audience: str = Body(default="intermediate"),
    style: str = Body(default="tutorial"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    根据主题生成博客大纲

    - **topic**: 博客主题
    - **audience**: 目标受众 (beginner/intermediate/expert)
    - **style**: 写作风格 (formal/casual/tutorial)
    """
    check_blog_feature_enabled()

    try:
        from services.ai_service import AIService
        ai_service = AIService()

        audience_desc = {
            'beginner': '零基础入门读者',
            'intermediate': '有一定基础的进阶读者',
            'expert': '专业技术人员'
        }

        style_desc = {
            'formal': '正式学术风格',
            'casual': '轻松友好风格',
            'tutorial': '教程步骤风格'
        }

        prompt = f"""你是一位资深的技术博客作者和学术写作专家。请为以下主题生成一个**详细、专业、有深度**的博客/论文大纲。

【主题】{topic}
【目标受众】{audience_desc.get(audience, '进阶读者')}
【写作风格】{style_desc.get(style, '教程风格')}

【大纲要求】
1. **结构完整**：必须包含引言、背景/相关工作、核心内容（多个章节）、实践/案例、总结与展望等部分
2. **层次丰富**：每个主要章节必须有2-5个子章节，子章节标题要具体明确
3. **内容深入**：章节标题应体现专业性，避免过于笼统的标题如"概述"、"介绍"
4. **逻辑清晰**：章节之间要有递进关系，从基础到深入，从理论到实践
5. **学术规范**：如果是技术/学术主题，应包含相关工作、方法论、实验/案例分析等

【输出格式】
请严格按照以下JSON格式输出，不要包含任何其他文字：
[
  {{"title": "1. 引言", "children": [{{"title": "1.1 研究背景"}}, {{"title": "1.2 问题定义"}}, {{"title": "1.3 本文贡献"}}], "citationCount": 0}},
  {{"title": "2. 相关工作与理论基础", "children": [{{"title": "2.1 xxx"}}, {{"title": "2.2 xxx"}}], "citationCount": 0}},
  ...更多章节...
  {{"title": "N. 总结与展望", "children": [{{"title": "N.1 主要结论"}}, {{"title": "N.2 未来方向"}}], "citationCount": 0}}
]

【特别注意】
- 主要章节数量：6-10个
- 每个章节的子章节数量：2-5个
- 章节标题要具体、专业，体现该主题的核心知识点
- 只输出JSON数组，不要有任何解释性文字"""

        response, _ = ai_service.chat(prompt)

        # 尝试解析JSON
        import json
        import re

        outline = None

        print(f"[生成大纲] AI响应长度: {len(response)}")
        print(f"[生成大纲] AI响应前300字符: {response[:300]}")

        # 方法1: 尝试提取```json```代码块中的内容
        json_block_match = re.search(r'```(?:json)?\s*([\s\S]*?)```', response)
        if json_block_match:
            try:
                json_str = json_block_match.group(1).strip()
                outline = json.loads(json_str)
                print(f"[生成大纲] 方法1成功，提取到 {len(outline)} 个章节")
            except json.JSONDecodeError as e:
                print(f"[生成大纲] 方法1失败: {e}")

        # 方法2: 使用正确的括号匹配（处理字符串内的括号）
        if outline is None:
            start_idx = response.find('[')
            if start_idx != -1:
                bracket_count = 0
                in_string = False
                escape_next = False
                end_idx = -1

                for i, char in enumerate(response[start_idx:], start_idx):
                    if escape_next:
                        escape_next = False
                        continue
                    if char == '\\':
                        escape_next = True
                        continue
                    if char == '"' and not escape_next:
                        in_string = not in_string
                        continue
                    if in_string:
                        continue
                    if char == '[':
                        bracket_count += 1
                    elif char == ']':
                        bracket_count -= 1
                        if bracket_count == 0:
                            end_idx = i + 1
                            break

                if end_idx > start_idx:
                    try:
                        json_str = response[start_idx:end_idx]
                        outline = json.loads(json_str)
                        print(f"[生成大纲] 方法2成功，提取到 {len(outline)} 个章节")
                    except json.JSONDecodeError as e:
                        print(f"[生成大纲] 方法2失败: {e}")

        # 方法3: 如果解析失败，返回默认大纲（更详细的版本）
        if outline is None:
            print("[生成大纲] 使用兜底方案")
            outline = [
                {"title": "1. 引言", "children": [
                    {"title": "1.1 研究背景与动机"},
                    {"title": "1.2 问题定义"},
                    {"title": "1.3 本文贡献与结构"}
                ], "citationCount": 0},
                {"title": "2. 相关工作与理论基础", "children": [
                    {"title": "2.1 相关研究综述"},
                    {"title": "2.2 理论基础"},
                    {"title": "2.3 现有方法的局限性"}
                ], "citationCount": 0},
                {"title": "3. 核心概念与方法", "children": [
                    {"title": "3.1 基本概念定义"},
                    {"title": "3.2 核心原理分析"},
                    {"title": "3.3 方法论框架"}
                ], "citationCount": 0},
                {"title": "4. 技术实现", "children": [
                    {"title": "4.1 系统架构设计"},
                    {"title": "4.2 关键算法实现"},
                    {"title": "4.3 代码示例与解析"}
                ], "citationCount": 0},
                {"title": "5. 实验与案例分析", "children": [
                    {"title": "5.1 实验设置"},
                    {"title": "5.2 结果分析"},
                    {"title": "5.3 案例研究"}
                ], "citationCount": 0},
                {"title": "6. 讨论", "children": [
                    {"title": "6.1 优势与创新点"},
                    {"title": "6.2 局限性分析"},
                    {"title": "6.3 与现有方法对比"}
                ], "citationCount": 0},
                {"title": "7. 总结与展望", "children": [
                    {"title": "7.1 主要结论"},
                    {"title": "7.2 未来研究方向"}
                ], "citationCount": 0}
            ]

        # 确保每个大纲项都有必要的字段
        for item in outline:
            if 'children' not in item:
                item['children'] = []
            if 'citationCount' not in item:
                item['citationCount'] = 0

        return {"outline": outline, "message": "大纲生成成功"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成大纲失败: {str(e)}")


@router.post("/block-action", summary="博客块操作")
async def block_action(
    action: str = Body(...),
    content: str = Body(...),
    context: str = Body(default=""),
    style: str = Body(default="tutorial"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    对博客内容块执行AI操作

    - **action**: 操作类型 (expand/condense/rewrite/example/generate)
    - **content**: 当前内容
    - **context**: 上下文（如博客标题）
    - **style**: 写作风格
    """
    check_blog_feature_enabled()

    try:
        from services.ai_service import AIService
        ai_service = AIService()

        action_prompts = {
            'expand': f"请扩写以下内容，添加更多细节和解释，但保持原意：\n\n{content}",
            'condense': f"请精简以下内容，保留核心要点，使其更加简洁：\n\n{content}",
            'rewrite': f"请改写以下内容，使其更加流畅易读，风格为{style}：\n\n{content}",
            'example': f"请为以下内容添加具体的例子或代码示例：\n\n{content}",
            'generate': f"请根据上下文'{context}'生成一段相关的内容，风格为{style}。"
        }

        prompt = action_prompts.get(action, action_prompts['rewrite'])
        if context:
            prompt = f"博客主题：{context}\n\n{prompt}"

        response, _ = ai_service.chat(prompt)

        return {"result": response.strip(), "action": action}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"操作失败: {str(e)}")


@router.post("/ai-action", summary="博客AI操作")
async def ai_action(
    action: str = Body(...),
    content: str = Body(default=""),
    brief: Dict[str, Any] = Body(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    执行博客AI操作（生成大纲、草稿、润色等）

    - **action**: 操作类型 (outline/draft/polish/seo/summary/examples)
    - **content**: 当前博客内容
    - **brief**: 博客配置信息
    """
    check_blog_feature_enabled()

    try:
        from services.ai_service import AIService
        ai_service = AIService()

        brief = brief or {}
        audience = brief.get('audience', 'intermediate')
        tone = brief.get('tone', 'tutorial')

        if action == 'outline':
            prompt = f"""请为以下内容生成博客大纲：

{content[:2000]}

请严格按照以下JSON格式返回，不要包含任何其他文字：
[
  {{"title": "章节1"}},
  {{"title": "章节2"}},
  {{"title": "章节3"}}
]"""
            response, _ = ai_service.chat(prompt)

            import json
            import re

            # 尝试多种方式提取JSON
            outline = None

            print(f"[大纲生成] AI原始响应长度: {len(response)}")
            print(f"[大纲生成] AI响应前500字符: {response[:500]}")

            # 方法1: 提取```json```代码块
            json_block_match = re.search(r'```(?:json)?\s*([\s\S]*?)```', response)
            if json_block_match:
                try:
                    json_str = json_block_match.group(1).strip()
                    # 如果是数组，直接解析
                    if json_str.startswith('['):
                        outline = json.loads(json_str)
                    # 如果是对象，尝试提取outline字段
                    elif json_str.startswith('{'):
                        data = json.loads(json_str)
                        outline = data.get('outline', data.get('sections', [data]))
                    print(f"[大纲生成] 方法1成功，提取到 {len(outline)} 个章节")
                except json.JSONDecodeError as e:
                    print(f"[大纲生成] 方法1失败: {e}")

            # 方法2: 提取第一个完整的JSON数组（使用括号匹配，处理嵌套）
            if outline is None:
                start_idx = response.find('[')
                if start_idx != -1:
                    bracket_count = 0
                    in_string = False
                    escape_next = False
                    end_idx = -1

                    for i, char in enumerate(response[start_idx:], start_idx):
                        if escape_next:
                            escape_next = False
                            continue
                        if char == '\\':
                            escape_next = True
                            continue
                        if char == '"' and not escape_next:
                            in_string = not in_string
                            continue
                        if in_string:
                            continue
                        if char == '[':
                            bracket_count += 1
                        elif char == ']':
                            bracket_count -= 1
                            if bracket_count == 0:
                                end_idx = i + 1
                                break

                    if end_idx > start_idx:
                        try:
                            json_str = response[start_idx:end_idx]
                            outline = json.loads(json_str)
                            print(f"[大纲生成] 方法2成功，提取到 {len(outline)} 个章节")
                        except json.JSONDecodeError as e:
                            print(f"[大纲生成] 方法2失败: {e}")

            # 方法3: 尝试提取JSON对象
            if outline is None:
                start_idx = response.find('{')
                if start_idx != -1:
                    brace_count = 0
                    in_string = False
                    escape_next = False
                    end_idx = -1

                    for i, char in enumerate(response[start_idx:], start_idx):
                        if escape_next:
                            escape_next = False
                            continue
                        if char == '\\':
                            escape_next = True
                            continue
                        if char == '"' and not escape_next:
                            in_string = not in_string
                            continue
                        if in_string:
                            continue
                        if char == '{':
                            brace_count += 1
                        elif char == '}':
                            brace_count -= 1
                            if brace_count == 0:
                                end_idx = i + 1
                                break

                    if end_idx > start_idx:
                        try:
                            json_str = response[start_idx:end_idx]
                            data = json.loads(json_str)
                            outline = data.get('outline', data.get('sections', []))
                            if outline:
                                print(f"[大纲生成] 方法3成功，提取到 {len(outline)} 个章节")
                        except json.JSONDecodeError as e:
                            print(f"[大纲生成] 方法3失败: {e}")

            # 方法4: 兜底方案
            if outline is None or len(outline) == 0:
                print("[大纲生成] 使用兜底方案")
                outline = [
                    {"title": "引言"},
                    {"title": "核心内容"},
                    {"title": "实践应用"},
                    {"title": "总结"}
                ]

            return {"outline": outline}

        elif action == 'draft':
            prompt = f"""请根据以下大纲/内容生成完整的博客草稿：

{content[:3000]}

要求：
- 目标受众：{audience}
- 写作风格：{tone}
- 使用Markdown格式
- 包含代码示例（如适用）"""

            response, _ = ai_service.chat(prompt)
            return {"content": response}

        elif action == 'polish':
            prompt = f"""请润色以下博客内容，使其更加专业流畅：

{content[:3000]}

要求保持原意，优化表达。"""

            response, _ = ai_service.chat(prompt)
            return {"content": response}

        elif action == 'seo':
            prompt = f"""请为以下博客内容提供SEO优化建议：

{content[:2000]}

请提供：
1. 优化后的标题建议
2. 关键词建议
3. 摘要优化
4. 结构优化建议"""

            response, _ = ai_service.chat(prompt)
            return {"suggestions": response}

        elif action == 'summary':
            prompt = f"""请为以下博客内容生成一个简洁的摘要（100-200字）：

{content[:3000]}"""

            response, _ = ai_service.chat(prompt)
            return {"summary": response.strip()}

        elif action == 'examples':
            prompt = f"""请为以下博客内容补充更多实际例子和代码示例：

{content[:2000]}

要求例子具体、实用、易于理解。"""

            response, _ = ai_service.chat(prompt)
            return {"content": response}

        else:
            raise HTTPException(status_code=400, detail=f"不支持的操作: {action}")

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI操作失败: {str(e)}")


@router.post("/generate-title", summary="生成博客标题")
async def generate_title(
    content: str = Body(...),
    style: str = Body(default="tutorial"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    根据博客内容生成标题

    - **content**: 博客内容
    - **style**: 写作风格
    """
    check_blog_feature_enabled()

    try:
        from services.ai_service import AIService
        ai_service = AIService()

        prompt = f"""请为以下博客内容生成一个吸引人的标题。

要求：
1. 标题要简洁有力，15-30字为宜
2. 能够准确概括文章主题
3. 具有吸引力，让读者想要点击阅读
4. 风格：{style}

博客内容：
{content[:1500]}

请只返回标题文本，不要其他内容。"""

        response, _ = ai_service.chat(prompt)
        title = response.strip().replace('"', '').replace("'", '').replace('#', '')

        return {"title": title}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成标题失败: {str(e)}")


@router.post("/ai-generate", summary="AI生成内容")
async def ai_generate(
    prompt: str = Body(...),
    context: str = Body(default=""),
    style: str = Body(default="tutorial"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    根据提示生成博客内容

    - **prompt**: 生成提示
    - **context**: 上下文（如博客标题）
    - **style**: 写作风格
    """
    check_blog_feature_enabled()

    try:
        from services.ai_service import AIService
        ai_service = AIService()

        full_prompt = f"""请根据以下要求生成博客内容：

{f'博客主题：{context}' if context else ''}
用户要求：{prompt}
写作风格：{style}

请生成高质量的内容，使用Markdown格式。"""

        response, _ = ai_service.chat(full_prompt)

        return {"content": response.strip()}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成内容失败: {str(e)}")


@router.post("/ai-chat", summary="博客AI对话")
async def ai_chat(
    message: str = Body(...),
    context: str = Body(default=""),
    brief: Dict[str, Any] = Body(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    博客写作AI助手对话

    - **message**: 用户消息
    - **context**: 当前博客内容
    - **brief**: 博客配置
    """
    check_blog_feature_enabled()

    try:
        from services.ai_service import AIService
        ai_service = AIService()

        system_prompt = """你是一位专业的博客写作助手，帮助用户撰写高质量的技术博客。
你可以：
1. 回答关于写作技巧的问题
2. 提供内容建议和改进意见
3. 帮助组织文章结构
4. 解释技术概念
5. 提供SEO优化建议

请根据用户的问题提供专业、有帮助的回答。"""

        prompt = message
        if context:
            prompt = f"当前博客内容：\n{context[:2000]}\n\n用户问题：{message}"

        response, _ = ai_service.chat(prompt, system_prompt=system_prompt)

        return {"reply": response.strip()}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"对话失败: {str(e)}")


def _extract_blocks_from_response(response: str) -> List[dict]:
    """
    从AI响应中提取结构化内容块
    支持多种JSON格式提取方式
    """
    import json
    import re
    import time

    json_str = None
    blocks_data = None

    # 方法1: 尝试提取```json```代码块
    json_match = re.search(r'```json\s*([\s\S]*?)\s*```', response, re.DOTALL)
    if json_match:
        try:
            json_str = json_match.group(1).strip()
            blocks_data = json.loads(json_str)
            print(f"[JSON提取] 方法1成功: 提取到 {len(blocks_data.get('blocks', []))} 个块")
        except json.JSONDecodeError:
            pass

    # 方法2: 尝试提取```代码块（不带json标记）
    if not blocks_data:
        json_match = re.search(r'```\s*([\s\S]*?)\s*```', response, re.DOTALL)
        if json_match:
            try:
                potential_json = json_match.group(1).strip()
                if potential_json.startswith('{'):
                    blocks_data = json.loads(potential_json)
                    print(f"[JSON提取] 方法2成功: 提取到 {len(blocks_data.get('blocks', []))} 个块")
            except json.JSONDecodeError:
                pass

    # 方法3: 查找第一个{到最后一个}（处理嵌套）
    if not blocks_data:
        start_idx = response.find('{')
        if start_idx != -1:
            brace_count = 0
            in_string = False
            escape_next = False
            end_idx = -1

            for i, char in enumerate(response[start_idx:], start_idx):
                if escape_next:
                    escape_next = False
                    continue
                if char == '\\':
                    escape_next = True
                    continue
                if char == '"' and not escape_next:
                    in_string = not in_string
                    continue
                if in_string:
                    continue
                if char == '{':
                    brace_count += 1
                elif char == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        end_idx = i + 1
                        break

            if end_idx > start_idx:
                try:
                    json_str = response[start_idx:end_idx]
                    blocks_data = json.loads(json_str)
                    print(f"[JSON提取] 方法3成功: 提取到 {len(blocks_data.get('blocks', []))} 个块")
                except json.JSONDecodeError:
                    pass

    # 方法4: 直接尝试解析整个响应
    if not blocks_data:
        try:
            blocks_data = json.loads(response.strip())
            print(f"[JSON提取] 方法4成功: 提取到 {len(blocks_data.get('blocks', []))} 个块")
        except json.JSONDecodeError:
            pass

    if not blocks_data:
        return []

    # 验证和清理blocks
    blocks = blocks_data.get('blocks', [])
    valid_blocks = []

    for block in blocks:
        if isinstance(block, dict) and 'type' in block and 'content' in block:
            valid_block = {
                'id': f"block_{len(valid_blocks)}_{int(time.time()*1000)}",
                'type': block['type'],
                'content': block['content'],
                'citations': []
            }
            if block['type'] == 'heading':
                valid_block['level'] = block.get('level', 2)
            if block['type'] == 'code':
                valid_block['language'] = block.get('language', '')
            valid_blocks.append(valid_block)

    return valid_blocks


def _parse_text_to_blocks(text: str) -> List[dict]:
    """
    兜底方案：将纯文本解析为内容块
    支持Markdown格式的标题、段落、代码块等
    """
    import time
    blocks = []
    lines = text.strip().split('\n')
    current_paragraph = []
    in_code_block = False
    code_content = []
    code_language = ''

    for line in lines:
        # 代码块处理
        if line.strip().startswith('```'):
            if not in_code_block:
                # 开始代码块
                in_code_block = True
                code_language = line.strip()[3:].strip()
                code_content = []
                # 保存之前的段落
                if current_paragraph:
                    blocks.append({
                        'id': f"block_{len(blocks)}_{int(time.time()*1000)}",
                        'type': 'paragraph',
                        'content': '\n'.join(current_paragraph).strip(),
                        'citations': []
                    })
                    current_paragraph = []
            else:
                # 结束代码块
                in_code_block = False
                if code_content:
                    blocks.append({
                        'id': f"block_{len(blocks)}_{int(time.time()*1000)}",
                        'type': 'code',
                        'content': '\n'.join(code_content),
                        'language': code_language,
                        'citations': []
                    })
                code_content = []
                code_language = ''
            continue

        if in_code_block:
            code_content.append(line)
            continue

        # 标题处理
        if line.strip().startswith('#'):
            # 保存之前的段落
            if current_paragraph:
                blocks.append({
                    'id': f"block_{len(blocks)}_{int(time.time()*1000)}",
                    'type': 'paragraph',
                    'content': '\n'.join(current_paragraph).strip(),
                    'citations': []
                })
                current_paragraph = []

            # 添加标题
            level = len(line) - len(line.lstrip('#'))
            level = min(max(level, 2), 4)  # 限制在2-4级
            content = line.lstrip('#').strip()
            if content:
                blocks.append({
                    'id': f"block_{len(blocks)}_{int(time.time()*1000)}",
                    'type': 'heading',
                    'level': level,
                    'content': content,
                    'citations': []
                })
        # 引用处理
        elif line.strip().startswith('>'):
            # 保存之前的段落
            if current_paragraph:
                blocks.append({
                    'id': f"block_{len(blocks)}_{int(time.time()*1000)}",
                    'type': 'paragraph',
                    'content': '\n'.join(current_paragraph).strip(),
                    'citations': []
                })
                current_paragraph = []

            content = line.lstrip('>').strip()
            if content:
                blocks.append({
                    'id': f"block_{len(blocks)}_{int(time.time()*1000)}",
                    'type': 'quote',
                    'content': content,
                    'citations': []
                })
        # 列表处理
        elif line.strip().startswith(('-', '*', '+')):
            current_paragraph.append(line.strip())
        # 空行处理
        elif not line.strip():
            if current_paragraph:
                blocks.append({
                    'id': f"block_{len(blocks)}_{int(time.time()*1000)}",
                    'type': 'paragraph',
                    'content': '\n'.join(current_paragraph).strip(),
                    'citations': []
                })
                current_paragraph = []
        # 普通段落
        else:
            current_paragraph.append(line)

    # 处理最后的段落
    if current_paragraph:
        blocks.append({
            'id': f"block_{len(blocks)}_{int(time.time()*1000)}",
            'type': 'paragraph',
            'content': '\n'.join(current_paragraph).strip(),
            'citations': []
        })

    print(f"[文本解析兜底] 解析出 {len(blocks)} 个内容块")
    return blocks


@router.post("/ai-chat-with-blocks", summary="博客AI对话（支持生成结构化内容块）")
async def ai_chat_with_blocks(
    message: str = Body(...),
    context: str = Body(default=""),
    brief: Dict[str, Any] = Body(default=None),
    generate_blocks: bool = Body(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    博客写作AI助手对话，支持生成可直接应用到编辑器的结构化内容块

    - **message**: 用户消息
    - **context**: 当前博客内容
    - **brief**: 博客配置
    - **generate_blocks**: 是否生成结构化内容块
    """
    check_blog_feature_enabled()

    try:
        from services.ai_service import AIService
        import json
        import re

        ai_service = AIService()

        if generate_blocks:
            # 检查是否是大纲生成请求（分块生成策略）
            is_outline_request = "大纲" in message and ("逐章节" in message or "章节" in message)

            if is_outline_request:
                # 分块生成策略：解析大纲，逐章节生成
                print(f"[分块生成] 检测到大纲生成请求，启用分块生成策略")

                # 提取大纲章节
                import re
                chapters = []
                lines = message.split('\n')
                for line in lines:
                    # 匹配 "- 1. 章节标题" 或 "1. 章节标题" 格式
                    match = re.match(r'^[-\s]*(\d+\.?\d*)\s+(.+)$', line.strip())
                    if match and not line.strip().startswith('-'):
                        chapter_num = match.group(1)
                        chapter_title = match.group(2).strip()
                        # 只提取主章节（如 1. 2. 3.），不包括子章节（如 1.1 1.2）
                        if '.' not in chapter_num or chapter_num.endswith('.'):
                            chapters.append({
                                'num': chapter_num.rstrip('.'),
                                'title': chapter_title
                            })

                print(f"[分块生成] 提取到 {len(chapters)} 个主章节")
                for ch in chapters:
                    print(f"  - {ch['num']}. {ch['title']}")

                # 逐章节生成内容
                all_blocks = []

                for i, chapter in enumerate(chapters):
                    print(f"\n[分块生成] 正在生成第 {i+1}/{len(chapters)} 章: {chapter['title']}")

                    # 为每个章节构建生成提示
                    chapter_prompt = f"""请为以下章节生成详细的内容：

章节: {chapter['num']}. {chapter['title']}

要求：
1. 生成该章节的完整内容，包括：
   - 章节标题（二级标题）
   - 详细的解释和说明（多个段落）
   - 代码示例（如适用）
   - 实际应用场景
2. 内容要专业、详细、有深度
3. 严格按照JSON格式返回

返回格式（纯JSON，不要用```包裹）：
{{
  "blocks": [
    {{"type": "heading", "level": 2, "content": "{chapter['num']}. {chapter['title']}"}},
    {{"type": "paragraph", "content": "详细内容..."}},
    {{"type": "code", "content": "代码示例", "language": "python"}},
    {{"type": "paragraph", "content": "更多内容..."}}
  ]
}}"""

                    if brief:
                        audience_map = {'beginner': '初学者', 'intermediate': '有一定基础的读者', 'expert': '专家'}
                        tone_map = {'formal': '正式学术', 'casual': '轻松友好', 'tutorial': '教程式'}
                        chapter_prompt += f"\n\n写作风格：{tone_map.get(brief.get('tone', 'tutorial'), '教程式')}"
                        chapter_prompt += f"\n目标受众：{audience_map.get(brief.get('audience', 'intermediate'), '进阶读者')}"

                    # 调用AI生成该章节内容
                    try:
                        chapter_response, _ = ai_service.chat(
                            chapter_prompt,
                            system_prompt="你是一位专业的技术写作专家。请严格按照JSON格式返回内容块，不要添加任何解释。"
                        )

                        # 解析该章节的JSON
                        chapter_blocks = _extract_blocks_from_response(chapter_response)

                        if chapter_blocks:
                            print(f"[分块生成] 第 {i+1} 章生成成功，获得 {len(chapter_blocks)} 个内容块")
                            all_blocks.extend(chapter_blocks)
                        else:
                            print(f"[分块生成] 第 {i+1} 章解析失败，使用兜底方案")
                            fallback_blocks = _parse_text_to_blocks(chapter_response)
                            all_blocks.extend(fallback_blocks)

                    except Exception as e:
                        print(f"[分块生成] 第 {i+1} 章生成失败: {str(e)}")
                        # 添加错误提示块
                        all_blocks.append({
                            'id': f"block_{len(all_blocks)}_{int(__import__('time').time()*1000)}",
                            'type': 'paragraph',
                            'content': f"⚠️ 第 {chapter['num']} 章生成失败，请重试",
                            'citations': []
                        })

                print(f"\n[分块生成] 完成！总共生成 {len(all_blocks)} 个内容块")

                if len(all_blocks) > 0:
                    return {
                        "reply": f"已生成 {len(chapters)} 个章节，共 {len(all_blocks)} 个内容块。点击「应用到正文」按钮将内容添加到编辑器。",
                        "blocks": all_blocks,
                        "can_apply": True
                    }
                else:
                    return {
                        "reply": "内容生成失败，请重试",
                        "blocks": [],
                        "can_apply": False,
                        "error": "未能生成有效内容"
                    }

            else:
                # 原有的单次生成策略（用于简短内容）
                system_prompt = """你是一位专业的博客写作助手。用户会给你一个写作任务，你需要生成结构化的文章内容。

【重要】你必须严格按照以下JSON格式返回，不要添加任何解释性文字，只返回纯JSON：

{
  "blocks": [
    {"type": "heading", "level": 2, "content": "标题内容"},
    {"type": "paragraph", "content": "段落内容..."},
    {"type": "heading", "level": 3, "content": "子标题"},
    {"type": "paragraph", "content": "更多段落内容..."},
    {"type": "code", "content": "代码内容", "language": "python"},
    {"type": "quote", "content": "引用内容"},
    {"type": "list", "content": "列表项1\\n列表项2\\n列表项3"}
  ]
}

支持的块类型：
- heading: 标题，需要level字段(2-4)
- paragraph: 段落
- code: 代码块，可选language字段
- quote: 引用
- list: 列表，每行一个列表项

【关键要求】：
1. 只返回JSON对象，不要用```json```包裹
2. 不要在JSON前后添加任何说明文字
3. 确保JSON格式完全正确，可以直接解析
4. 内容要专业、详细、有深度
5. 结构清晰，层次分明"""

                # 构建提示
                prompt = f"请根据以下要求生成文章内容块：\n\n{message}"
                if brief:
                    audience_map = {'beginner': '初学者', 'intermediate': '有一定基础的读者', 'expert': '专家'}
                    tone_map = {'formal': '正式学术', 'casual': '轻松友好', 'tutorial': '教程式'}
                    prompt += f"\n\n写作要求：\n- 目标受众：{audience_map.get(brief.get('audience', 'intermediate'), '进阶读者')}"
                    prompt += f"\n- 语气风格：{tone_map.get(brief.get('tone', 'tutorial'), '教程式')}"
                    prompt += f"\n- 目标字数：约{brief.get('wordCount', 2000)}字"

                if context:
                    prompt += f"\n\n当前文章上下文（供参考）：\n{context[:1500]}"

                response, _ = ai_service.chat(prompt, system_prompt=system_prompt)

                # 使用统一的JSON提取函数
                print(f"[AI生成内容块] 原始响应长度: {len(response)}")
                print(f"[AI生成内容块] 响应前500字符: {response[:500]}")
                print(f"[AI生成内容块] 响应后100字符: {response[-100:]}")

                valid_blocks = _extract_blocks_from_response(response)

                if len(valid_blocks) > 0:
                    print(f"[AI生成内容块] 成功生成 {len(valid_blocks)} 个有效内容块")
                    return {
                        "reply": f"已生成 {len(valid_blocks)} 个内容块，点击「应用到正文」按钮将内容添加到编辑器。",
                        "blocks": valid_blocks,
                        "can_apply": True
                    }
                else:
                    # 没有有效块，尝试兜底方案
                    print(f"[AI生成内容块] 警告: 未提取到有效内容块，使用兜底方案")
                    fallback_blocks = _parse_text_to_blocks(response)
                    if fallback_blocks:
                        return {
                            "reply": f"已生成 {len(fallback_blocks)} 个内容块（文本解析模式），点击「应用到正文」按钮将内容添加到编辑器。",
                            "blocks": fallback_blocks,
                            "can_apply": True
                        }
                    else:
                        return {
                            "reply": response,
                            "blocks": [],
                            "can_apply": False,
                            "error": "未能提取到有效的内容块"
                        }

        else:
            # 普通对话模式
            system_prompt = """你是一位专业的博客写作助手，帮助用户撰写高质量的技术博客。
你可以：
1. 回答关于写作技巧的问题
2. 提供内容建议和改进意见
3. 帮助组织文章结构
4. 解释技术概念
5. 提供SEO优化建议

请根据用户的问题提供专业、有帮助的回答。"""

            prompt = message
            if context:
                prompt = f"当前博客内容：\n{context[:2000]}\n\n用户问题：{message}"

            response, _ = ai_service.chat(prompt, system_prompt=system_prompt)

            return {
                "reply": response.strip(),
                "blocks": [],
                "can_apply": False
            }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"对话失败: {str(e)}")
