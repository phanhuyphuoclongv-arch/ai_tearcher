# -*- coding: utf-8 -*-
"""
漫画生成API路由
"""
import asyncio
import os
import json
import requests
from typing import List
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from database import get_db
from models import User
from models.comic import ComicGeneration, ComicStyle
from schemas.comic import (
    ComicGenerateRequest,
    ComicGenerateResponse,
    ComicStyleInfo,
    ComicStyleListResponse,
    ComicHistoryResponse,
    ComicDetailResponse
)
from utils.auth import get_current_user
from PIL import Image, ImageDraw, ImageFont
import io
from dotenv import load_dotenv

# 加载.env文件
load_dotenv()

router = APIRouter(prefix="/comic", tags=["漫画生成"])


# ==================== 漫画风格配置 ====================

COMIC_STYLES = {
    ComicStyle.doraemon: {
        "name": "哆啦A梦风格",
        "description": "简单圆润的线条，明亮可爱的色彩，充满未来感的道具",
        "system_prompt": "你是一位专业的漫画编剧，擅长用哆啦A梦风格创作教育漫画。风格特点：简单可爱、充满想象��、科学知识与趣味故事结合。",
        "style_prompt": "Doraemon manga style, simple round lines, bright cute colors, futuristic gadgets, children's educational manga, Japanese anime style",
        "negative_prompt": "realistic, dark, scary, violent, complex details"
    },
    ComicStyle.ghibli: {
        "name": "吉卜力风格",
        "description": "水彩美学，梦幻氛围，温馨治愈的画面",
        "system_prompt": "你是一位专业的漫画编剧，擅长用吉卜力风格创作教育漫画。风格特点：水彩画风、温馨治愈、自然与科学的美妙结合。",
        "style_prompt": "Studio Ghibli anime style, watercolor aesthetic, dreamy atmosphere, soft colors, beautiful nature scenes, healing manga",
        "negative_prompt": "dark, scary, violent, sharp lines, industrial, urban"
    },
    ComicStyle.onepiece: {
        "name": "海贼王���格",
        "description": "动态姿势，夸张表情，热血冒险氛围",
        "system_prompt": "你是一位专业的漫画编剧，擅长用海贼王风格创作教育漫画。风格特点：热血冒险、夸张表现、友情与努力的价值观。",
        "style_prompt": "One Piece manga style, dynamic poses, exaggerated expressions, adventure atmosphere, action-packed, Japanese shonen manga",
        "negative_prompt": "static, boring, realistic, dark horror"
    },
    ComicStyle.cute: {
        "name": "Q版可爱风格",
        "description": "大头小身体，超级Q萌，适合儿童",
        "system_prompt": "你是一位专业的漫画编剧，擅长用Q版可爱风格创作教育漫画。风格特点：超级Q萌、简单易懂、适合小朋友。",
        "style_prompt": "Chibi cute style, big head small body, super adorable, kawaii, children's book illustration, simple and cute",
        "negative_prompt": "realistic, scary, complex, detailed"
    },
    ComicStyle.american: {
        "name": "美漫风格",
        "description": "粗线条，戏剧性阴影，漫画书风格",
        "system_prompt": "你是一位专业的漫画编剧，擅长用美漫风格创作教育漫画。风格特点：戏剧性强、视觉冲击力、美式超级英雄漫画。",
        "style_prompt": "American comic book style, bold lines, dramatic shadows, Marvel/DC comics style, vibrant colors, graphic novel",
        "negative_prompt": "anime, manga, realistic photo"
    },
    ComicStyle.watercolor: {
        "name": "水彩教育风格",
        "description": "柔和色彩，儿童绘本风格，温暖亲切",
        "system_prompt": "你是一位专业的漫画编剧，擅长用水彩教育风格创作教育漫画。风格特点：温暖亲切、儿童绘本感、柔和的色彩。",
        "style_prompt": "Watercolor illustration style, children's picture book, soft colors, warm and friendly, educational illustration, hand-painted",
        "negative_prompt": "dark, scary, digital, sharp lines"
    },
    ComicStyle.pixel: {
        "name": "像素风格",
        "description": "16位复古游戏风格，怀旧有趣",
        "system_prompt": "你是一位专业的漫画编剧，擅长用像素风格创作教育漫画。风格特点：复古游戏风、像素艺术、怀旧有趣。",
        "style_prompt": "Pixel art style, 16-bit retro video game, pixelated illustration, nostalgic, cute pixel characters",
        "negative_prompt": "realistic, high definition, 3D"
    },
    ComicStyle.ink: {
        "name": "中国水墨风格",
        "description": "传统笔触，简约艺术，中国风",
        "system_prompt": "你是一位专业的漫画编剧，擅长用中国水墨风格创作教育漫画。风格特点：中国传统美学、水墨笔触、简约艺术。",
        "style_prompt": "Chinese ink wash painting style, traditional brush strokes, minimalist art, ink painting aesthetic, oriental style",
        "negative_prompt": "colorful, western style, realistic photo, digital"
    }
}


# ==================== API密钥配置 ====================

DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
QWEN_API_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
WANXIANG_API_URL = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text2image/image-synthesis"

# 智谱AI配置
ZHIPU_API_KEY = os.getenv("ZHIPU_API_KEY", "")
ZHIPU_IMAGE_API_URL = "https://open.bigmodel.cn/api/paas/v4/images/generations"


# ==================== 核心生成函数 ====================

async def generate_comic_script(
    knowledge_point: str,
    style: ComicStyle,
    panel_count: int,
    target_audience: str
) -> dict:
    """使用通义千问生成分镜脚本"""

    style_config = COMIC_STYLES[style]

    prompt = f"""请为知识点"{knowledge_point}"创作一个{panel_count}格漫画的分镜脚本。

目标受众：{target_audience}
风格：{style_config['name']}

要求：
1. 每格漫画包含：场景描述、角色对话（可选）、旁白（���选）
2. 将知识点融入有趣的故事情节，确保知识点被准确呈现
3. 语言简洁生动，适合{target_audience}理解
4. visual_prompt必须非常详细地描述画面内容，包括：
   - 主要角色的动作和表情
   - 背景环境和道具
   - 与知识点相关的具体视觉元素
   - 颜色和构图建议
5. 确保每一格的画面都紧密围绕知识点展开

请按以下JSON格式返回：
{{
    "title": "漫画标题",
    "panels": [
        {{
            "panel_number": 1,
            "scene_description": "详细的场景描述",
            "character_dialogue": "角色说的话（可选）",
            "narration": "旁白文字（可选）",
            "visual_prompt": "极其详细的画面描述，包括角色、动作、背景、颜色、构图等，确保AI能准确生成与知识点相关的图像"
        }}
    ]
}}

注意：只返回JSON，不要其他内容。visual_prompt是最重要的字段，必须写得非常详细！"""

    headers = {
        "Authorization": f"Bearer {DASHSCOPE_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": "qwen-turbo",
        "messages": [
            {"role": "system", "content": style_config["system_prompt"]},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.8,
        "max_tokens": 2000
    }

    try:
        response = requests.post(QWEN_API_URL, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        result = response.json()

        content = result["choices"][0]["message"]["content"]

        # 提取JSON（处理可能的markdown代码块）
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        script = json.loads(content)
        return script

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"脚本生成失败: {str(e)}")


async def generate_panel_image(
    scene_description: str,
    style: ComicStyle,
    panel_number: int
) -> str:
    """使用智谱AI生成单格漫画图片"""

    style_config = COMIC_STYLES[style]

    # 构建详细的图像生成prompt - 风格放在最前面强调
    visual_prompt = f"""IMPORTANT: This image MUST be in {style_config['name']} style!

Style Reference: {style_config['style_prompt']}

Scene Description: {scene_description}

Character Design:
- Characters MUST match the {style_config['name']} art style exactly
- Follow the style reference for character proportions, expressions, and features
- Ensure consistent art style throughout the illustration

Composition:
- Clear visual representation of the knowledge point
- Characters actively demonstrating or learning the concept
- Relevant educational props and background elements
- Vibrant colors, engaging for students

Technical Quality:
- Professional manga illustration
- High detail, clean lines
- NO text, letters, numbers, or watermarks in the image

CRITICAL: The entire image must follow {style_config['name']} style consistently."""

    headers = {
        "Authorization": f"Bearer {ZHIPU_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": "cogview-3-flash",
        "prompt": visual_prompt,
        "size": "1024x1024",
        "n": 1
    }

    try:
        print(f"调用智谱AI生成第{panel_number}格漫画...")
        response = requests.post(ZHIPU_IMAGE_API_URL, headers=headers, json=payload, timeout=120)

        print(f"智谱AI响应状态码: {response.status_code}")

        if response.status_code == 401:
            print(f"错误: 智谱AI密钥无效或未配置")
            placeholder_url = f"https://placehold.co/512x512/667eea/ffffff?text=Zhipu+API+Error"
            return placeholder_url

        if response.status_code == 403:
            print(f"错误: 智谱AI权限不足")
            placeholder_url = f"https://placehold.co/512x512/667eea/ffffff?text=No+Permission"
            return placeholder_url

        response.raise_for_status()
        result = response.json()

        print(f"智谱AI返回结果: {result}")

        # 智谱AI返回格式
        if "data" in result and len(result["data"]) > 0:
            image_url = result["data"][0]["url"]
            print(f"✓ 成功获取图片URL: {image_url}")
            return image_url
        else:
            print(f"✗ API返回格式异常: {result}")
            placeholder_url = f"https://placehold.co/512x512/667eea/ffffff?text=API+Error"
            return placeholder_url

    except Exception as e:
        # 如果图像生成失败，返回占位图片URL
        print(f"✗ 图像生成失败: {str(e)}")
        placeholder_url = f"https://placehold.co/512x512/667eea/ffffff?text=Generation+Failed"
        return placeholder_url


def compose_comic_with_bubbles(
    image_urls: List[str],
    script: dict,
    output_path: str
) -> str:
    """合成完整漫画（添加对话气泡）"""

    try:
        # 计算布局
        panel_count = len(image_urls)
        if panel_count == 4:
            rows, cols = 2, 2
        elif panel_count <= 6:
            rows, cols = 2, 3
        else:
            rows, cols = 2, 4

        # 单格尺寸
        panel_size = 512
        padding = 20

        # 创建空白画布
        total_width = cols * panel_size + (cols + 1) * padding
        total_height = rows * panel_size + (rows + 1) * padding + 100  # 额外空间给标题

        comic_image = Image.new('RGB', (total_width, total_height), 'white')
        draw = ImageDraw.Draw(comic_image)

        # 尝试加载中文字体
        try:
            # Windows系统字体
            font_large = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 36)
            font_medium = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 24)
            font_small = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 18)
        except:
            font_large = ImageFont.load_default()
            font_medium = ImageFont.load_default()
            font_small = ImageFont.load_default()

        # 绘制标题
        title = script.get("title", "知识漫画")
        title_bbox = draw.textbbox((0, 0), title, font=font_large)
        title_width = title_bbox[2] - title_bbox[0]
        title_x = (total_width - title_width) // 2
        draw.text((title_x, 30), title, fill='black', font=font_large)

        # 绘制每一格
        for i, img_url in enumerate(image_urls):
            row = i // cols
            col = i % cols

            # 下载图片
            try:
                img_response = requests.get(img_url, timeout=30)
                panel_img = Image.open(io.BytesIO(img_response.content))
                panel_img = panel_img.resize((panel_size, panel_size))
            except:
                # 如果下载失败，创建占位图
                panel_img = Image.new('RGB', (panel_size, panel_size), '#f0f0f0')
                panel_draw = ImageDraw.Draw(panel_img)
                panel_draw.text((panel_size//2 - 50, panel_size//2), f"格{i+1}", fill='gray', font=font_medium)

            # 计算位置
            x = padding + col * (panel_size + padding)
            y = 100 + padding + row * (panel_size + padding)

            # 粘贴图片
            comic_image.paste(panel_img, (x, y))

            # 添加对话/旁白
            if i < len(script.get("panels", [])):
                panel_data = script["panels"][i]

                # 绘制对话气泡 - 使用圆角矩形
                if panel_data.get("character_dialogue"):
                    bubble_text = panel_data["character_dialogue"]

                    # 计算文字大小和气泡尺寸
                    try:
                        # 估算文字宽度（中文每个字约18px）
                        text_width = len(bubble_text) * 18
                        text_height = 24

                        # 气泡边距
                        padding_bubble = 15
                        bubble_width = min(text_width + padding_bubble * 2, panel_size - 40)
                        bubble_height = max(text_height + padding_bubble * 2, 50)

                        # 气泡位置（默认在左上角）
                        bubble_x = x + 15
                        bubble_y = y + 15

                        # 绘制圆角矩形背景（使用函数开头的draw对象）
                        corner_radius = 10

                        # 检查是否支持rounded_rectangle（PIL 8.0+）
                        if hasattr(draw, 'rounded_rectangle'):
                            draw.rounded_rectangle(
                                [bubble_x, bubble_y, bubble_x + bubble_width, bubble_y + bubble_height],
                                radius=corner_radius,
                                fill='white',
                                outline='black',
                                width=2
                            )
                        else:
                            # 降级使用普通矩形
                            draw.rectangle(
                                [bubble_x, bubble_y, bubble_x + bubble_width, bubble_y + bubble_height],
                                fill='white',
                                outline='black',
                                width=2
                            )

                        # 绘制文字（居中）
                        text_x = bubble_x + (bubble_width - text_width) // 2
                        text_y = bubble_y + (bubble_height - text_height) // 2

                        # 如果文字太长，简单换行
                        if text_width > bubble_width - padding_bubble * 2:
                            # 简单分成两行
                            mid = len(bubble_text) // 2
                            line1 = bubble_text[:mid]
                            line2 = bubble_text[mid:]

                            draw.text((bubble_x + padding_bubble, bubble_y + padding_bubble), line1, fill='black', font=font_small)
                            draw.text((bubble_x + padding_bubble, bubble_y + padding_bubble + 20), line2, fill='black', font=font_small)
                        else:
                            draw.text((text_x, text_y), bubble_text, fill='black', font=font_small)

                    except Exception as e:
                        # 如果出错，使用简单绘制
                        print(f"气泡绘制警告: {str(e)}")
                        draw.text((x + 20, y + 20), bubble_text, fill='white', font=font_small)

        # 保存图片
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        comic_image.save(output_path, format='PNG', quality=95)

        return output_path

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"漫画合成失败: {str(e)}")


# ==================== API接口 ====================

@router.get("/styles", response_model=ComicStyleListResponse, summary="获取漫画风格列表")
async def get_comic_styles():
    """获取所有可用的漫画风格"""

    styles = []
    for style_key, style_config in COMIC_STYLES.items():
        styles.append(ComicStyleInfo(
            style=style_key.value,
            name=style_config["name"],
            description=style_config["description"]
        ))

    return ComicStyleListResponse(styles=styles)


@router.post("/generate", response_model=ComicGenerateResponse, summary="生成知识点漫画")
async def generate_comic(
    request: ComicGenerateRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """生成知识点漫画"""

    # 创建生成记录
    comic = ComicGeneration(
        user_id=current_user.id,
        knowledge_point=request.knowledge_point,
        style=request.style,
        panel_count=request.panel_count,
        target_audience=request.target_audience,
        status="pending"
    )
    db.add(comic)
    db.commit()
    db.refresh(comic)

    # 后台任务生成漫画
    background_tasks.add_task(
        generate_comic_background,
        comic.id,
        request,
        current_user.id
    )

    return ComicGenerateResponse(
        comic_id=comic.id,
        title="",
        status="generating"
    )


async def generate_comic_background(
    comic_id: int,
    request: ComicGenerateRequest,
    user_id: int
):
    """后台生成漫画任务"""
    from database import SessionLocal

    db = SessionLocal()
    try:
        comic = db.query(ComicGeneration).filter(ComicGeneration.id == comic_id).first()
        if not comic:
            return

        # 更新状态为生成中
        comic.status = "generating"
        db.commit()

        # 1. 生成分镜脚本
        script = await generate_comic_script(
            request.knowledge_point,
            request.style,
            request.panel_count,
            request.target_audience
        )
        comic.script_json = script
        comic.title = script.get("title", f"{request.knowledge_point}漫画")
        db.commit()

        # 2. 生成每格图片
        image_urls = []
        for panel in script.get("panels", []):
            img_url = await generate_panel_image(
                panel["visual_prompt"],
                request.style,
                panel["panel_number"]
            )
            image_urls.append(img_url)

        comic.image_urls = image_urls
        db.commit()

        # 3. 合成完整漫画
        output_dir = "static/comics"
        output_filename = f"comic_{comic_id}_{int(datetime.now().timestamp())}.png"
        output_path = f"{output_dir}/{output_filename}"

        composed_path = compose_comic_with_bubbles(image_urls, script, output_path)

        # 4. 更新完成状态
        comic.status = "completed"
        comic.final_image_url = f"/static/comics/{output_filename}"
        db.commit()

    except Exception as e:
        comic.status = "failed"
        comic.error_message = str(e)
        db.commit()
    finally:
        db.close()


@router.get("/history", response_model=List[ComicHistoryResponse], summary="获取漫画生成历史")
async def get_comic_history(
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取当前用户的漫画生成历史"""

    comics = db.query(ComicGeneration).filter(
        ComicGeneration.user_id == current_user.id
    ).order_by(
        ComicGeneration.create_time.desc()
    ).offset(skip).limit(limit).all()

    return [
        ComicHistoryResponse(
            id=comic.id,
            knowledge_point=comic.knowledge_point,
            style=comic.style.value,
            panel_count=comic.panel_count,
            title=comic.title,
            status=comic.status,
            final_image_url=comic.final_image_url,
            create_time=comic.create_time
        )
        for comic in comics
    ]


@router.get("/{comic_id}", response_model=ComicDetailResponse, summary="获取漫画详情")
async def get_comic_detail(
    comic_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取漫画详情"""

    comic = db.query(ComicGeneration).filter(
        ComicGeneration.id == comic_id,
        ComicGeneration.user_id == current_user.id
    ).first()

    if not comic:
        raise HTTPException(status_code=404, detail="漫画不存在")

    return ComicDetailResponse(
        id=comic.id,
        user_id=comic.user_id,
        knowledge_point=comic.knowledge_point,
        style=comic.style.value,
        panel_count=comic.panel_count,
        target_audience=comic.target_audience,
        title=comic.title,
        script_json=comic.script_json,
        image_urls=comic.image_urls,
        final_image_url=comic.final_image_url,
        status=comic.status,
        error_message=comic.error_message,
        create_time=comic.create_time
    )


@router.delete("/{comic_id}", summary="删除漫画")
async def delete_comic(
    comic_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """删除漫画记录"""

    comic = db.query(ComicGeneration).filter(
        ComicGeneration.id == comic_id,
        ComicGeneration.user_id == current_user.id
    ).first()

    if not comic:
        raise HTTPException(status_code=404, detail="漫画不存在")

    db.delete(comic)
    db.commit()

    return {"message": "删除成功"}
