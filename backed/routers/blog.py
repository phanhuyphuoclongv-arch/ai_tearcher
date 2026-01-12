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
    CitationSchema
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
    blog_id: int = Body(...),
    title: str = Body(...),
    content: str = Body(...),
    tags: List[str] = Body(default=[]),
    config: Dict[str, Any] = Body(...),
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
    check_blog_feature_enabled()

    supported_platforms = ['csdn', 'juejin', 'zhihu', 'notion', 'github', 'telegram']
    if platform not in supported_platforms:
        raise HTTPException(status_code=400, detail=f"不支持的平台: {platform}")

    try:
        publisher = get_blog_publisher_service()
        blog_data = {
            'title': title,
            'content': content,
            'tags': tags
        }

        result = await publisher.publish(platform, blog_data, config)

        return {
            'success': True,
            'platform': platform,
            'url': result.get('url', ''),
            'message': '发布成功'
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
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
    supported_platforms = ['csdn', 'juejin', 'zhihu', 'notion', 'github', 'telegram']
    if platform not in supported_platforms:
        raise HTTPException(status_code=400, detail=f"不支持的平台: {platform}")

    try:
        publisher = get_blog_publisher_service()
        success = await publisher.test_connection(platform, config)

        if success:
            return {'success': True, 'message': '连接测试成功'}
        else:
            raise HTTPException(status_code=400, detail="连接测试失败，请检查配置")

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"测试失败: {str(e)}")
