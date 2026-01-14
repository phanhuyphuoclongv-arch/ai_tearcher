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
    },
    ComicStyle.flat: {
        "name": "简约扁平风格",
        "description": "现代扁平设计，简洁明快，色彩鲜明",
        "system_prompt": "你是一位专业的漫画编剧，擅长用简约扁平风格创作教育漫画。风格特点：现代简洁、扁平设计、色彩鲜明、易读性强。",
        "style_prompt": "Flat design illustration, minimalist vector art, clean simple shapes, vibrant solid colors, modern educational style, infographic style",
        "negative_prompt": "realistic, 3D, gradient, shadow, complex details, textured"
    },
    ComicStyle.sketch: {
        "name": "手绘素描风格",
        "description": "铅笔手绘质感，艺术气息，温馨自然",
        "system_prompt": "你是一位专业的漫画编剧，擅长用手绘素描风格创作教育漫画。风格特点：手绘质感、铅笔线条、温馨自然、艺术气息。",
        "style_prompt": "Hand-drawn pencil sketch style, charcoal illustration, rough pencil lines, textured paper look, artistic educational illustration, warm and organic",
        "negative_prompt": "digital, clean vector, 3D render, photographic, bright colors"
    },
    ComicStyle.cyberpunk: {
        "name": "赛博朋克风格",
        "description": "未来科技感，霓虹灯光，前卫时尚",
        "system_prompt": "你是一位专业的漫画编剧，擅长用赛博朋克风格创作教育漫画。风格特点：未来科技感、霓虹灯光、前卫时尚、科技教育。",
        "style_prompt": "Cyberpunk style, futuristic neon colors, holographic effects, high-tech atmosphere, digital art, glowing lights, sci-fi educational manga",
        "negative_prompt": "traditional, vintage, rustic, natural, pastel colors"
    },
    ComicStyle.retro: {
        "name": "复古卡通风格",
        "description": "90年代动画风格，怀旧温馨，经典卡通",
        "system_prompt": "你是一位专业的漫画编剧，擅长用复古卡通风格创作教育漫画。风格特点：90年代动画、怀旧温馨、经典卡通、童年回忆。",
        "style_prompt": "1990s retro cartoon style, classic animation look, warm nostalgic colors, hand-drawn animation feel, vintage educational cartoon, childhood memories",
        "negative_prompt": "modern digital, hyper-realistic, 3D, dark, gritty"
    },
    ComicStyle.scifi: {
        "name": "未来科技风格",
        "description": "科幻科技感，太空探索，前沿知识",
        "system_prompt": "你是一位专业的漫画编剧，擅长用未来科技风格创作教育漫画。风格特点：科幻科技感、太空探索、前沿知识、未来世界。",
        "style_prompt": "Science fiction style, futuristic technology, space exploration, advanced tech visualization, clean modern lines, holographic interfaces, futuristic educational art",
        "negative_prompt": "steampunk, vintage, rustic, traditional, hand-drawn"
    }
}


# ==================== API密钥配置 ====================

# Claude API配置（用于脚本生成）
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "")
MODEL_NAME = os.getenv("MODEL_NAME", "claude-sonnet-4-5-20250929")

# 智谱AI配置（用于图片生成）
ZHIPU_API_KEY = os.getenv("ZHIPU_API_KEY", "")
ZHIPU_IMAGE_API_URL = "https://open.bigmodel.cn/api/paas/v4/images/generations"

# 备用配置
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "")


# ==================== 核心生成函数 ====================

async def generate_comic_script(
    knowledge_point: str,
    style: ComicStyle,
    panel_count: int,
    target_audience: str
) -> dict:
    """使用Claude生成分镜脚本"""

    style_config = COMIC_STYLES[style]

    prompt = f"""请为知识点"{knowledge_point}"创作一个{panel_count}格漫画的分镜脚本。

目标受众：{target_audience}
风格：{style_config['name']}

要求：
1. 首先定义1-2个主要角色，包括固定的外观特征（发型、发色、服装颜色、配饰等），这些特征在所有分镜中必须保持完全一致
2. 每格漫画包含：场景描述、角色对话（可选）、旁白（可选）
3. 将知识点融入有趣的故事情节，确保知识点被准确呈现
4. 语言简洁生动，适合{target_audience}理解
5. visual_prompt必须非常详细地描述画面内容，包括：
   - 在开头明确重复角色的固定外观特征（例如："小明：短黑发、蓝色T恤、黑框眼镜"），确保每一格的角色外观完全一致
   - 主要角色的动作和表情
   - 背景环境和道具
   - 与知识点相关的具体视觉元素
   - 颜色和构图建议
6. 确保每一格的画面都紧密围绕知识点展开，且角色外观保持完全一致
7. 如果有角色对话，必须根据画面中说话人物的位置指定bubble_position：
   - 人物在左侧 -> "top_left" 或 "bottom_left"
   - 人物在右侧 -> "top_right" 或 "bottom_right"
   - 人物在中间 -> "center"
   - 根据人物的上半身位置选择top或bottom

请按以下JSON格式返回：
{{
    "title": "漫画标题",
    "characters": [
        {{
            "name": "角色名",
            "appearance": "固定外观描述（发型、发色、服装、配饰等）"
        }}
    ],
    "panels": [
        {{
            "panel_number": 1,
            "scene_description": "详细的场景描述",
            "character_dialogue": "角色说的话（可选）",
            "narration": "旁白文字（可选）",
            "bubble_position": "top_left",
            "visual_prompt": "极其详细的画面描述，必须在开头重复角色的固定外观特征，然后描述动作、背景、颜色、构图等，确保AI能准确生成与知识点相关的图像"
        }}
    ]
}}

注意：只返回JSON，不要其他内容。visual_prompt是最重要的字段，必须写得非常详细！每一格的visual_prompt都必须在开头重复角色的固定外观特征！"""

    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "system", "content": style_config["system_prompt"]},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.8,
        "max_tokens": 2000
    }

    try:
        response = requests.post(f"{OPENAI_BASE_URL}/chat/completions", headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        result = response.json()

        content = result["choices"][0]["message"]["content"]

        # 提取JSON（处理可能的markdown代码块）
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        # 尝试解析JSON
        try:
            script = json.loads(content)
            return script
        except json.JSONDecodeError as json_err:
            # JSON解析失败，打印详细信息
            print(f"[ERROR] JSON parsing failed at line {json_err.lineno}, column {json_err.colno}")
            print(f"[ERROR] Error message: {json_err.msg}")
            print(f"[ERROR] Raw content (first 500 chars):")
            print(content[:500])

            # 尝试修复常见的JSON错误
            # 1. 移除可能的BOM标记
            content = content.replace('\ufeff', '')

            # 2. 修复可能的尾随逗号
            import re
            content = re.sub(r',(\s*[}\]])', r'\1', content)

            # 3. 再次尝试解析
            try:
                script = json.loads(content)
                print("[OK] JSON repaired successfully")
                return script
            except:
                # 如果还是失败，抛出详细错误
                raise HTTPException(
                    status_code=500,
                    detail=f"JSON parsing failed: {json_err.msg} at position {json_err.pos}. Please try again."
                )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Script generation failed: {str(e)}")


async def generate_panel_image(
    scene_description: str,
    style: ComicStyle,
    panel_number: int
) -> str:
    """使用智谱AI生成单格漫画图片"""

    style_config = COMIC_STYLES[style]

    # 每个风格对应的角色描述（通用，不涉及具体IP角色）
    style_characters = {
        "cute": "adorable chibi children with big heads and large expressive eyes, kawaii style",
        "american": "heroic students with dynamic poses, colorful costumes, expressive characters",
        "watercolor": "friendly children with warm smiles, cute animals, soft hand-painted style",
        "pixel": "cute 16-bit pixel characters, retro RPG game style, blocky design",
        "ink": "elegant students with traditional clothing, gentle expressions, ink painting style",
        "flat": "modern stylized students, clean simple character designs",
        "sketch": "hand-drawn character sketches, rough pencil style",
        "cyberpunk": "futuristic students with tech accessories, sci-fi style",
        "retro": "classic cartoon style children, vintage student designs",
        "scifi": "future space explorers, advanced technology users"
    }

    # 获取当前风格的角色名字
    characters = style_characters.get(style.value, style_config.get('characters', ''))

    # 质量增强词
    quality_enhancers = [
        "masterpiece",
        "best quality",
        "high resolution",
        "professional manga illustration",
        "clean lines",
        "vibrant colors",
        "perfect composition",
        "detailed artwork",
        "anime style",
        "2D cel shading"
    ]

    # 漫画特征增强
    manga_style_enhancers = [
        "manga panel",
        "comic book style",
        "expressive characters",
        "dynamic angle",
        "clear visual storytelling",
        "engaging scene",
        "atmospheric lighting"
    ]

    # 构建优化的图像生成prompt
    visual_prompt = f"""{style_config['style_prompt']}

Main Characters: {characters}

Scene Description: {scene_description}

Style Enhancers: {', '.join(quality_enhancers)}

Manga Style: {', '.join(manga_style_enhancers)}

Composition Rules:
- Characters should be the main focus
- Clear visual representation of the educational concept
- Engaging and interesting composition
- Professional manga artwork quality
- No text, speech bubbles, or watermarks in the image
- Pure illustration style

Technical Requirements:
- Sharp clean lines
- Rich saturated colors
- Perfect lighting and shading
- High detail character expressions
- Authentic manga aesthetic"""

    # 使用智谱AI
    headers = {
        "Authorization": f"Bearer {ZHIPU_API_KEY}",
        "Content-Type": "application/json"
    }

    # 智谱AI payload
    payload = {
        "model": "cogview-3-flash",
        "prompt": visual_prompt,
        "size": "1024x1024"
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
            print(f"[OK] 成功获取图片URL: {image_url}")
            return image_url
        else:
            print(f"[ERROR] API返回格式异常: {result}")
            placeholder_url = f"https://placehold.co/512x512/667eea/ffffff?text=API+Error"
            return placeholder_url

    except Exception as e:
        # 如果图像生成失败，返回占位图片URL
        print(f"[ERROR] 图像生成失败: {str(e)}")
        placeholder_url = f"https://placehold.co/512x512/ff6b6b/ffffff?text={str(e)[:20]}"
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

                        # 根据bubble_position决定气泡位置
                        bubble_pos = panel_data.get("bubble_position", "top_left")

                        if bubble_pos == "top_left":
                            bubble_x = x + 15
                            bubble_y = y + 15
                        elif bubble_pos == "top_right":
                            bubble_x = x + panel_size - bubble_width - 15
                            bubble_y = y + 15
                        elif bubble_pos == "bottom_left":
                            bubble_x = x + 15
                            bubble_y = y + panel_size - bubble_height - 15
                        elif bubble_pos == "bottom_right":
                            bubble_x = x + panel_size - bubble_width - 15
                            bubble_y = y + panel_size - bubble_height - 15
                        elif bubble_pos == "center":
                            bubble_x = x + (panel_size - bubble_width) // 2
                            bubble_y = y + (panel_size - bubble_height) // 2
                        else:
                            # 默认左上角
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
            description=style_config["description"],
            characters=style_config.get("characters", "")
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

    print(f"\n{'='*60}")
    print(f"开始生成漫画 ID={comic_id}, 知识点={request.knowledge_point}")
    print(f"{'='*60}\n")

    db = SessionLocal()
    try:
        comic = db.query(ComicGeneration).filter(ComicGeneration.id == comic_id).first()
        if not comic:
            print(f"[ERROR] 错误：找不到漫画 ID={comic_id}")
            return

        # 更新状态为生成中
        comic.status = "generating"
        db.commit()
        print(f"[OK] 状态已更新为 generating")

        # 1. 生成分镜脚本
        print(f"\n[步骤1] 开始生成分镜脚本...")
        script = await generate_comic_script(
            request.knowledge_point,
            request.style,
            request.panel_count,
            request.target_audience
        )
        comic.script_json = script
        comic.title = script.get("title", f"{request.knowledge_point}漫画")
        db.commit()
        print(f"[OK] 分镜脚本生成完成，标题：{comic.title}")
        print(f"  共 {len(script.get('panels', []))} 格")

        # 2. 生成每格图片
        print(f"\n[步骤2] 开始生成图片...")
        image_urls = []
        for panel in script.get("panels", []):
            print(f"\n  -> 准备生成第 {panel['panel_number']} 格...")
            # 安全打印visual_prompt，避免Unicode编码错误
            try:
                prompt_preview = panel.get('visual_prompt', '')[:100]
                # 尝试编码为GBK，忽略无法编码的字符
                safe_prompt = prompt_preview.encode('gbk', errors='ignore').decode('gbk')
                print(f"     visual_prompt: {safe_prompt}...")
            except:
                print(f"     visual_prompt: [包含特殊字符，长度: {len(panel.get('visual_prompt', ''))}]")

            img_url = await generate_panel_image(
                panel["visual_prompt"],
                request.style,
                panel["panel_number"]
            )
            image_urls.append(img_url)
            print(f"     [OK] 图片URL: {img_url}")

        comic.image_urls = image_urls
        db.commit()
        print(f"\n[OK] 所有图片生成完成，共 {len(image_urls)} 张")

        # 3. 合成完整漫画
        print(f"\n[步骤3] 开始合成漫画...")
        output_dir = "static/comics"
        output_filename = f"comic_{comic_id}_{int(datetime.now().timestamp())}.png"
        output_path = f"{output_dir}/{output_filename}"

        composed_path = compose_comic_with_bubbles(image_urls, script, output_path)
        print(f"[OK] 漫画合成完成：{composed_path}")

        # 4. 更新完成状态
        comic.status = "completed"
        comic.final_image_url = f"/static/comics/{output_filename}"
        db.commit()
        print(f"\n{'='*60}")
        print(f"[SUCCESS] 漫画生成完成！")
        print(f"{'='*60}\n")

    except Exception as e:
        print(f"\n[ERROR] 生成失败：{str(e)}")
        import traceback
        traceback.print_exc()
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
