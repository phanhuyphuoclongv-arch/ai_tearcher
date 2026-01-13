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
