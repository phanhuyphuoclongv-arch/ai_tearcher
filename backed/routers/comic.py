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
    },
    ComicStyle.doraemon: {
        "name": "哆啦A梦风格",
        "description": "经典日漫风格，圆润可爱，温馨有趣",
        "system_prompt": "你是一位专业的漫画编剧，擅长用哆啦A梦风格创作教育漫画。风格特点：经典日漫、圆润可爱、温馨有趣、充满想象力。",
        "style_prompt": "Classic Japanese manga style like Doraemon, round cute characters, warm and friendly, imaginative gadgets, simple clean lines, bright cheerful colors, wholesome educational manga",
        "negative_prompt": "realistic, dark, scary, complex shading, western style"
    },
    ComicStyle.onepiece: {
        "name": "海贼王风格",
        "description": "热血冒险风格，夸张表情，动感十足",
        "system_prompt": "你是一位专业的漫画编剧，擅长用海贼王风格创作教育漫画。风格特点：热血冒险、夸张表情、动感十足、充满激情。",
        "style_prompt": "One Piece anime style, dynamic action poses, exaggerated expressions, bold outlines, vibrant colors, adventure spirit, dramatic angles, shonen manga style, energetic characters",
        "negative_prompt": "realistic, static, dull colors, western comic style"
    },
    ComicStyle.ghibli: {
        "name": "吉卜力风格",
        "description": "宫崎骏风格，温暖治愈，细腻唯美",
        "system_prompt": "你是一位专业的漫画编剧，擅长用吉卜力风格创作教育漫画。风格特点：温暖治愈、细腻唯美、自然和谐、充满想象力。",
        "style_prompt": "Studio Ghibli style, Hayao Miyazaki aesthetic, soft watercolor look, warm and healing atmosphere, detailed backgrounds, nature elements, gentle characters, dreamy and whimsical, hand-painted feel",
        "negative_prompt": "dark, scary, harsh colors, digital look, realistic"
    },
    ComicStyle.naruto: {
        "name": "火影忍者风格",
        "description": "忍者热血风格，动作流畅，气势磅礴",
        "system_prompt": "你是一位专业的漫画编剧，擅长用火影忍者风格创作教育漫画。风格特点：忍者热血、动作流畅、气势磅礴、友情羁绊。",
        "style_prompt": "Naruto anime style, ninja theme, dynamic action scenes, speed lines, dramatic lighting, shonen manga aesthetic, determined expressions, energetic poses, Japanese ninja village setting",
        "negative_prompt": "cute, chibi, western style, realistic"
    },
    ComicStyle.dragonball: {
        "name": "龙珠风格",
        "description": "经典格斗风格，肌肉线条，能量爆发",
        "system_prompt": "你是一位专业的漫画编剧，擅长用龙珠风格创作教育漫画。风格特点：经典格斗、肌肉线条、能量爆发、热血沸腾。",
        "style_prompt": "Dragon Ball anime style, Akira Toriyama art style, muscular characters, energy auras, action poses, bold lines, vibrant colors, martial arts theme, powerful expressions",
        "negative_prompt": "realistic, soft, cute, western style"
    },
    ComicStyle.shinkai: {
        "name": "新海诚风格",
        "description": "唯美光影，细腻情感，青春浪漫",
        "system_prompt": "你是一位专业的漫画编剧，擅长用新海诚风格创作教育漫画。风格特点：唯美光影、细腻情感、青春浪漫、画面精致。",
        "style_prompt": "Makoto Shinkai style, Your Name aesthetic, beautiful sky and clouds, lens flare, detailed backgrounds, romantic atmosphere, soft lighting, photorealistic backgrounds with anime characters, emotional scenes",
        "negative_prompt": "dark, gritty, simple backgrounds, western style"
    },
    ComicStyle.detective: {
        "name": "柯南侦探风格",
        "description": "推理悬疑风格，精致画风，智慧冷静",
        "system_prompt": "你是一位专业的漫画编剧，擅长用柯南侦探风格创作教育漫画。风格特点：推理悬疑、精致画风、智慧冷静、逻辑严谨。",
        "style_prompt": "Detective Conan anime style, mystery theme, clean precise lines, modern Japanese setting, intelligent expressions, dramatic reveals, suspenseful atmosphere, detailed environments",
        "negative_prompt": "fantasy, magical, cute chibi, western style"
    },
    ComicStyle.crayon: {
        "name": "蜡笔小新风格",
        "description": "搞笑日常风格，简单线条，幽默诙谐",
        "system_prompt": "你是一位专业的漫画编剧，擅长用蜡笔小新风格创作教育漫画。风格特点：搞笑日常、简单线条、幽默诙谐、轻松有趣。",
        "style_prompt": "Crayon Shin-chan style, simple cartoon lines, comedic expressions, everyday life scenes, bright flat colors, humorous poses, family-friendly comedy, exaggerated reactions",
        "negative_prompt": "realistic, detailed, serious, dark"
    }
}


# ==================== API密钥配置 ====================

# Claude API配置（用于脚本生成）
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "")
MODEL_NAME = os.getenv("MODEL_NAME", "claude-sonnet-4-5-20250929")

# 豆包 Seedream 4.0 配置（用于图片生成）
DOUBAO_API_KEY = os.getenv("DOUBAO_API_KEY", "")
DOUBAO_ENDPOINT_ID = os.getenv("DOUBAO_ENDPOINT_ID", "")
DOUBAO_IMAGE_API_URL = "https://ark.cn-beijing.volces.com/api/v3/images/generations"

# 智谱AI配置（备用）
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

【重要创作原则】
1. 故事必须有清晰的起承转合，每一格之间要有逻辑连贯性
2. 第1格：引入场景和问题/好奇心
3. 中间格：逐步展开知识点的讲解，循序渐进
4. 最后1格：总结或应用知识点，给出结论

【角色设定要求】
1. 定义1-2个主要角色，包括固定的外观特征（发型、发色、服装颜色、配饰等）
2. 这些特征在所有分镜中必须保持完全一致
3. 角色性格要鲜明，对话要符合角色特点

【对话要求 - 非常重要】
1. 每句对话必须简短，不超过15个字
2. 如果内容较多，分成多格来讲，不要在一格里塞太多文字
3. 对话要口语化、生动有趣，适合{target_audience}
4. 避免长篇大论的解释，用简单的话表达

【分镜要求】
1. 每格漫画包含：场景描述、角色对话（可选，必须简短）、旁白（可选）
2. 将知识点融入有趣的故事情节，确保知识点被准确呈现
3. visual_prompt必须非常详细地描述画面内容
4. 如果有角色对话，根据画面中说话人物的位置指定bubble_position：
   - 人物在左侧 -> "top_left" 或 "bottom_left"
   - 人物在右侧 -> "top_right" 或 "bottom_right"
   - 人物在中间 -> "center"

请按以下JSON格式返回：
{{
    "title": "漫画标题（简短有趣）",
    "characters": [
        {{
            "name": "角色名",
            "appearance": "固定外观描述（发型、发色、服装、配饰等）"
        }}
    ],
    "panels": [
        {{
            "panel_number": 1,
            "scene_description": "场景描述",
            "character_dialogue": "简短对话，不超过15字",
            "narration": "旁白（可选）",
            "bubble_position": "top_left",
            "visual_prompt": "详细的画面描述，包含角色外观、动作、表情、背景、颜色等"
        }}
    ]
}}

注意：
1. 只返回JSON，不要其他内容
2. 对话必须简短！不超过15个字！
3. 故事要连贯，每格之间要有逻辑关系
4. visual_prompt要详细，确保AI能准确生成图像"""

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
        "temperature": 0.7,
        "max_tokens": 3000
    }

    try:
        # 添加重试机制
        max_retries = 3
        last_error = None

        for attempt in range(max_retries):
            try:
                print(f"[脚本生成] 第 {attempt + 1} 次尝试...")
                response = requests.post(
                    f"{OPENAI_BASE_URL}/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=120  # 增加超时时间到120秒
                )
                response.raise_for_status()
                result = response.json()
                break  # 成功则跳出重试循环
            except requests.exceptions.Timeout:
                last_error = "请求超时，正在重试..."
                print(f"[WARN] 第 {attempt + 1} 次请求超时")
                if attempt == max_retries - 1:
                    raise HTTPException(status_code=500, detail="脚本生成超时，请稍后重试")
            except requests.exceptions.ConnectionError:
                last_error = "网络连接错误，正在重试..."
                print(f"[WARN] 第 {attempt + 1} 次连接错误")
                if attempt == max_retries - 1:
                    raise HTTPException(status_code=500, detail="网络连接失败，请检查网络后重试")
            except requests.exceptions.RequestException as e:
                last_error = str(e)
                print(f"[WARN] 第 {attempt + 1} 次请求失败: {e}")
                if attempt == max_retries - 1:
                    raise HTTPException(status_code=500, detail=f"脚本生成失败: {last_error}")

        content = result["choices"][0]["message"]["content"]

        # 提取JSON（处理可能的markdown代码块）
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        # 尝试解析JSON
        import re

        def repair_json(json_str):
            """尝试修复常见的JSON错误"""
            # 1. 移除BOM标记
            json_str = json_str.replace('\ufeff', '')

            # 2. 修复尾随逗号
            json_str = re.sub(r',(\s*[}\]])', r'\1', json_str)

            # 3. 修复缺少逗号的情况（在 } 或 ] 后面紧跟 { 或 " 的情况）
            json_str = re.sub(r'(\})\s*(\{)', r'\1,\2', json_str)
            json_str = re.sub(r'(\])\s*(\[)', r'\1,\2', json_str)
            json_str = re.sub(r'(\})\s*(")', r'\1,\2', json_str)
            json_str = re.sub(r'(")\s*(\{)', r'\1,\2', json_str)

            # 4. 修复字符串中的换行符
            # 找到所有字符串，替换其中的换行符
            def fix_string_newlines(match):
                s = match.group(0)
                # 替换未转义的换行符
                s = s.replace('\n', '\\n').replace('\r', '\\r')
                return s

            # 简单处理：替换所有非转义的换行
            json_str = json_str.replace('\r\n', '\\n').replace('\r', '\\n')

            # 5. 尝试截断到最后一个完整的JSON对象
            # 找到最后一个 }] 或 }} 的位置
            last_close = max(json_str.rfind('}]'), json_str.rfind('}}'))
            if last_close > 0:
                json_str = json_str[:last_close + 2]

            return json_str

        try:
            script = json.loads(content)
            return script
        except json.JSONDecodeError as json_err:
            # JSON解析失败，打印详细信息
            print(f"[ERROR] JSON parsing failed at line {json_err.lineno}, column {json_err.colno}")
            print(f"[ERROR] Error message: {json_err.msg}")
            print(f"[ERROR] Raw content (first 500 chars):")
            print(content[:500])

            # 尝试修复JSON
            repaired_content = repair_json(content)

            try:
                script = json.loads(repaired_content)
                print("[OK] JSON repaired successfully")
                return script
            except json.JSONDecodeError as e2:
                print(f"[ERROR] JSON repair failed: {e2.msg}")

                # 最后尝试：使用更宽松的解析
                try:
                    # 尝试找到JSON的开始和结束
                    start = content.find('{')
                    end = content.rfind('}') + 1
                    if start >= 0 and end > start:
                        json_part = content[start:end]
                        json_part = repair_json(json_part)
                        script = json.loads(json_part)
                        print("[OK] JSON extracted and parsed successfully")
                        return script
                except:
                    pass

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
    """使用豆包 Seedream 4.0 生成单格漫画图片"""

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
        "scifi": "future space explorers, advanced technology users",
        "doraemon": "round cute characters with simple features, warm friendly expressions, classic Japanese manga style",
        "onepiece": "energetic characters with exaggerated expressions, dynamic poses, bold outlines, adventure spirit",
        "ghibli": "gentle characters with soft features, warm expressions, nature-loving, dreamy and whimsical style",
        "naruto": "determined ninja students with headbands, energetic poses, dramatic expressions",
        "dragonball": "muscular characters with spiky hair, powerful poses, martial arts fighters",
        "shinkai": "realistic anime characters with detailed features, emotional expressions, beautiful lighting",
        "detective": "intelligent students with sharp eyes, modern clothing, thoughtful expressions",
        "crayon": "simple cartoon characters with round faces, comedic expressions, everyday clothing"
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

    # 优先使用豆包 Seedream 4.0
    if DOUBAO_API_KEY and DOUBAO_ENDPOINT_ID:
        headers = {
            "Authorization": f"Bearer {DOUBAO_API_KEY}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": DOUBAO_ENDPOINT_ID,
            "prompt": visual_prompt,
            "n": 1,
            "size": "1024x1024"
        }

        # 添加重试机制
        max_retries = 3
        for attempt in range(max_retries):
            try:
                print(f"调用豆包 Seedream 4.0 生成第{panel_number}格漫画... (尝试 {attempt + 1}/{max_retries})")
                response = requests.post(
                    DOUBAO_IMAGE_API_URL,
                    headers=headers,
                    json=payload,
                    timeout=180  # 增加超时时间到180秒
                )

                print(f"豆包 Seedream 响应状态码: {response.status_code}")

                if response.status_code == 200:
                    result = response.json()
                    print(f"豆包 Seedream 返回结果: {str(result)[:200]}...")

                    if "data" in result and len(result["data"]) > 0:
                        image_url = result["data"][0].get("url")
                        if image_url:
                            print(f"[OK] 成功获取图片URL: {image_url[:80]}...")
                            return image_url

                # 如果豆包失败，打印错误信息
                print(f"[WARN] 豆包 Seedream 调用失败: {response.text[:200]}")

            except requests.exceptions.Timeout:
                print(f"[WARN] 第 {attempt + 1} 次请求超时")
            except requests.exceptions.ConnectionError:
                print(f"[WARN] 第 {attempt + 1} 次连接错误")
            except Exception as e:
                print(f"[ERROR] 豆包 Seedream 调用异常: {str(e)}")

            # 如果不是最后一次尝试，等待后重试
            if attempt < max_retries - 1:
                import time
                time.sleep(2)  # 等待2秒后重试

    # 备用：使用智谱AI
    if ZHIPU_API_KEY:
        headers = {
            "Authorization": f"Bearer {ZHIPU_API_KEY}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": "cogview-3-flash",
            "prompt": visual_prompt,
            "size": "1024x1024"
        }

        try:
            print(f"[备用] 调用智谱AI生成第{panel_number}格漫画...")
            response = requests.post(ZHIPU_IMAGE_API_URL, headers=headers, json=payload, timeout=120)

            print(f"智谱AI响应状态码: {response.status_code}")

            if response.status_code == 200:
                result = response.json()
                if "data" in result and len(result["data"]) > 0:
                    image_url = result["data"][0]["url"]
                    print(f"[OK] 智谱AI成功获取图片URL: {image_url}")
                    return image_url

            print(f"[ERROR] 智谱AI调用失败: {response.text[:200]}")

        except Exception as e:
            print(f"[ERROR] 智谱AI调用异常: {str(e)}")

    # 如果所有API都失败，返回占位图片URL
    print(f"[ERROR] 所有图像生成API都失败")
    placeholder_url = f"https://placehold.co/512x512/667eea/ffffff?text=Panel+{panel_number}"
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
                        # 智能换行：每行最多显示的字符数
                        max_chars_per_line = 12

                        # 将文字分成多行
                        lines = []
                        remaining_text = bubble_text
                        while remaining_text:
                            if len(remaining_text) <= max_chars_per_line:
                                lines.append(remaining_text)
                                break
                            else:
                                lines.append(remaining_text[:max_chars_per_line])
                                remaining_text = remaining_text[max_chars_per_line:]

                        # 计算气泡尺寸
                        char_width = 16  # 每个字符的估算宽度
                        line_height = 22  # 每行高度
                        padding_bubble = 12

                        # 找出最长行的宽度
                        max_line_len = max(len(line) for line in lines)
                        bubble_width = min(max_line_len * char_width + padding_bubble * 2, panel_size - 30)
                        bubble_height = len(lines) * line_height + padding_bubble * 2

                        # 根据bubble_position决定气泡位置
                        bubble_pos = panel_data.get("bubble_position", "top_left")

                        if bubble_pos == "top_left":
                            bubble_x = x + 10
                            bubble_y = y + 10
                        elif bubble_pos == "top_right":
                            bubble_x = x + panel_size - bubble_width - 10
                            bubble_y = y + 10
                        elif bubble_pos == "bottom_left":
                            bubble_x = x + 10
                            bubble_y = y + panel_size - bubble_height - 10
                        elif bubble_pos == "bottom_right":
                            bubble_x = x + panel_size - bubble_width - 10
                            bubble_y = y + panel_size - bubble_height - 10
                        elif bubble_pos == "center":
                            bubble_x = x + (panel_size - bubble_width) // 2
                            bubble_y = y + (panel_size - bubble_height) // 2
                        else:
                            # 默认左上角
                            bubble_x = x + 10
                            bubble_y = y + 10

                        # 绘制圆角矩形背景
                        corner_radius = 8

                        if hasattr(draw, 'rounded_rectangle'):
                            draw.rounded_rectangle(
                                [bubble_x, bubble_y, bubble_x + bubble_width, bubble_y + bubble_height],
                                radius=corner_radius,
                                fill='white',
                                outline='black',
                                width=2
                            )
                        else:
                            draw.rectangle(
                                [bubble_x, bubble_y, bubble_x + bubble_width, bubble_y + bubble_height],
                                fill='white',
                                outline='black',
                                width=2
                            )

                        # 绘制多行文字
                        for line_idx, line in enumerate(lines):
                            text_y = bubble_y + padding_bubble + line_idx * line_height
                            # 计算每行文字的水平居中位置
                            line_width = len(line) * char_width
                            text_x = bubble_x + (bubble_width - line_width) // 2
                            draw.text((text_x, text_y), line, fill='black', font=font_small)

                    except Exception as e:
                        # 如果出错，使用简单绘制
                        print(f"气泡绘制警告: {str(e)}")
                        draw.text((x + 20, y + 20), bubble_text[:15], fill='white', font=font_small)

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
