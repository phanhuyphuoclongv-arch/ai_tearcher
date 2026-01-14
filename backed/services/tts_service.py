"""
TTS语音合成服务
支持多种TTS引擎：Edge TTS（免费高质量）、OpenAI TTS、浏览器TTS
"""
import os
import asyncio
import uuid
import json
from typing import Optional, List, Dict, Tuple
from pathlib import Path
from enum import Enum
from dataclasses import dataclass
import re

# 音频目录
AUDIO_DIR = Path(__file__).parent.parent / "static" / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)


class TTSEngine(str, Enum):
    """TTS引擎类型"""
    EDGE = "edge"           # Edge TTS (免费、高质量)
    OPENAI = "openai"       # OpenAI TTS (付费、最高质量)
    BROWSER = "browser"     # 浏览器原生TTS (备用)


@dataclass
class VoiceProfile:
    """音色配置"""
    id: str
    name: str
    engine: TTSEngine
    voice_id: str
    language: str
    gender: str
    style: str = "default"
    description: str = ""


# 预定义音色库
VOICE_PROFILES: Dict[str, VoiceProfile] = {
    # Edge TTS 中文音色
    "zh_xiaoxiao": VoiceProfile(
        id="zh_xiaoxiao",
        name="晓晓 (女声-温柔)",
        engine=TTSEngine.EDGE,
        voice_id="zh-CN-XiaoxiaoNeural",
        language="zh-CN",
        gender="female",
        style="gentle",
        description="温柔甜美的女声，适合讲解和陪伴"
    ),
    "zh_xiaoyi": VoiceProfile(
        id="zh_xiaoyi",
        name="晓伊 (女声-活泼)",
        engine=TTSEngine.EDGE,
        voice_id="zh-CN-XiaoyiNeural",
        language="zh-CN",
        gender="female",
        style="cheerful",
        description="活泼开朗的女声，适合轻松话题"
    ),
    "zh_yunxi": VoiceProfile(
        id="zh_yunxi",
        name="云希 (男声-专业)",
        engine=TTSEngine.EDGE,
        voice_id="zh-CN-YunxiNeural",
        language="zh-CN",
        gender="male",
        style="professional",
        description="专业稳重的男声，适合正式讲解"
    ),
    "zh_yunyang": VoiceProfile(
        id="zh_yunyang",
        name="云扬 (男声-新闻)",
        engine=TTSEngine.EDGE,
        voice_id="zh-CN-YunyangNeural",
        language="zh-CN",
        gender="male",
        style="news",
        description="新闻播报风格，清晰有力"
    ),
    "zh_xiaomo": VoiceProfile(
        id="zh_xiaomo",
        name="晓墨 (女声-知性)",
        engine=TTSEngine.EDGE,
        voice_id="zh-CN-XiaomoNeural",
        language="zh-CN",
        gender="female",
        style="intellectual",
        description="知性优雅的女声，适合深度内容"
    ),
    "zh_xiaoshuang": VoiceProfile(
        id="zh_xiaoshuang",
        name="晓双 (童声)",
        engine=TTSEngine.EDGE,
        voice_id="zh-CN-XiaoshuangNeural",
        language="zh-CN",
        gender="female",
        style="child",
        description="可爱的童声，适合儿童内容"
    ),

    # Edge TTS 英文音色
    "en_jenny": VoiceProfile(
        id="en_jenny",
        name="Jenny (Female-Friendly)",
        engine=TTSEngine.EDGE,
        voice_id="en-US-JennyNeural",
        language="en-US",
        gender="female",
        style="friendly",
        description="Friendly and warm female voice"
    ),
    "en_guy": VoiceProfile(
        id="en_guy",
        name="Guy (Male-News)",
        engine=TTSEngine.EDGE,
        voice_id="en-US-GuyNeural",
        language="en-US",
        gender="male",
        style="news",
        description="Professional news anchor style"
    ),
    "en_aria": VoiceProfile(
        id="en_aria",
        name="Aria (Female-Professional)",
        engine=TTSEngine.EDGE,
        voice_id="en-US-AriaNeural",
        language="en-US",
        gender="female",
        style="professional",
        description="Professional and clear female voice"
    ),
    "en_davis": VoiceProfile(
        id="en_davis",
        name="Davis (Male-Casual)",
        engine=TTSEngine.EDGE,
        voice_id="en-US-DavisNeural",
        language="en-US",
        gender="male",
        style="casual",
        description="Casual and relaxed male voice"
    ),

    # OpenAI TTS 音色
    "openai_alloy": VoiceProfile(
        id="openai_alloy",
        name="Alloy (中性)",
        engine=TTSEngine.OPENAI,
        voice_id="alloy",
        language="multi",
        gender="neutral",
        style="balanced",
        description="平衡中性的声音"
    ),
    "openai_echo": VoiceProfile(
        id="openai_echo",
        name="Echo (男声)",
        engine=TTSEngine.OPENAI,
        voice_id="echo",
        language="multi",
        gender="male",
        style="deep",
        description="深沉有磁性的男声"
    ),
    "openai_fable": VoiceProfile(
        id="openai_fable",
        name="Fable (叙事)",
        engine=TTSEngine.OPENAI,
        voice_id="fable",
        language="multi",
        gender="neutral",
        style="narrative",
        description="适合讲故事的声音"
    ),
    "openai_onyx": VoiceProfile(
        id="openai_onyx",
        name="Onyx (男声-深沉)",
        engine=TTSEngine.OPENAI,
        voice_id="onyx",
        language="multi",
        gender="male",
        style="authoritative",
        description="权威深沉的男声"
    ),
    "openai_nova": VoiceProfile(
        id="openai_nova",
        name="Nova (女声-活力)",
        engine=TTSEngine.OPENAI,
        voice_id="nova",
        language="multi",
        gender="female",
        style="energetic",
        description="充满活力的女声"
    ),
    "openai_shimmer": VoiceProfile(
        id="openai_shimmer",
        name="Shimmer (女声-温暖)",
        engine=TTSEngine.OPENAI,
        voice_id="shimmer",
        language="multi",
        gender="female",
        style="warm",
        description="温暖柔和的女声"
    ),
}


# 播客模板
PODCAST_TEMPLATES = {
    "lecture": {
        "name": "讲解式",
        "description": "单人深度讲解，适合知识点学习",
        "hosts": 1,
        "structure": ["开场", "主题介绍", "核心内容", "案例分析", "总结", "自测题"]
    },
    "dialogue": {
        "name": "对话式",
        "description": "双人对话讨论，更加生动有趣",
        "hosts": 2,
        "structure": ["开场对话", "话题引入", "深入讨论", "观点碰撞", "总结回顾"]
    },
    "interview": {
        "name": "访谈式",
        "description": "一问一答，模拟专家访谈",
        "hosts": 2,
        "structure": ["主持人开场", "嘉宾介绍", "问答环节", "深度探讨", "结语"]
    },
    "review": {
        "name": "复习式",
        "description": "错题复习和知识巩固",
        "hosts": 1,
        "structure": ["复习目标", "错题回顾", "知识点讲解", "举一反三", "练习题"]
    },
    "story": {
        "name": "故事式",
        "description": "用故事讲述知识，寓教于乐",
        "hosts": 1,
        "structure": ["故事开篇", "情节发展", "知识融入", "故事高潮", "启示总结"]
    }
}


class TTSService:
    """TTS语音合成服务"""

    def __init__(self):
        self.audio_dir = AUDIO_DIR

    def _clean_text_for_tts(self, text: str) -> str:
        """清理文本，移除Markdown格式和特殊符号"""
        # 去掉 **主持人A:** 或 **主持人B:** 等格式
        text = re.sub(r'\*\*主持人[AB][:：]\*\*\s*', '', text)
        text = re.sub(r'\*\*Host\s*[AB][:：]\*\*\s*', '', text, flags=re.IGNORECASE)

        # 去掉 主持人A: 等格式（不带星号）
        text = re.sub(r'主持人[AB][:：]\s*', '', text)

        # 去掉[A]、[B]等说话人标记
        text = re.sub(r'\[[AB]\]\s*', '', text)

        # 去掉**粗体**标记
        text = re.sub(r'\*\*([^*]*?)\*\*', r'\1', text, flags=re.DOTALL)

        # 去掉*斜体*标记
        text = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', r'\1', text)

        # 去掉__粗体__和_斜体_标记
        text = re.sub(r'__([^_]+)__', r'\1', text)
        text = re.sub(r'(?<!_)_([^_]+)_(?!_)', r'\1', text)

        # 去掉所有剩余的星号
        text = re.sub(r'\*+', '', text)

        # 去掉代码标记
        text = re.sub(r'`([^`]+)`', r'\1', text)
        text = re.sub(r'```[\s\S]*?```', '', text)
        text = re.sub(r'`+', '', text)

        # 去掉Markdown标题标记
        text = re.sub(r'^#+\s*', '', text, flags=re.MULTILINE)

        # 去掉Markdown链接
        text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)

        # 去掉列表标记
        text = re.sub(r'^\s*[-*+]\s+', '', text, flags=re.MULTILINE)
        text = re.sub(r'^\s*\d+\.\s+', '', text, flags=re.MULTILINE)

        # 最终清理
        text = text.replace('*', '')
        text = text.replace('#', '')

        return text.strip()

    def get_available_voices(self, language: str = None) -> List[Dict]:
        """获取可用音色列表"""
        voices = []
        for voice_id, profile in VOICE_PROFILES.items():
            if language and not profile.language.startswith(language[:2]):
                continue
            voices.append({
                "id": profile.id,
                "name": profile.name,
                "engine": profile.engine.value,
                "language": profile.language,
                "gender": profile.gender,
                "style": profile.style,
                "description": profile.description
            })
        return voices

    def get_templates(self) -> Dict:
        """获取播客模板"""
        return PODCAST_TEMPLATES

    async def synthesize_edge_tts(
        self,
        text: str,
        voice_id: str,
        output_path: str,
        rate: str = "+0%",
        pitch: str = "+0Hz"
    ) -> bool:
        """使用Edge TTS合成语音"""
        try:
            import edge_tts

            communicate = edge_tts.Communicate(
                text=text,
                voice=voice_id,
                rate=rate,
                pitch=pitch
            )
            await communicate.save(output_path)
            return True
        except ImportError:
            print("edge-tts not installed. Install with: pip install edge-tts")
            return False
        except Exception as e:
            print(f"Edge TTS error: {e}")
            return False

    async def synthesize_openai_tts(
        self,
        text: str,
        voice_id: str,
        output_path: str,
        model: str = "tts-1",
        speed: float = 1.0
    ) -> bool:
        """使用OpenAI TTS合成语音"""
        try:
            from openai import OpenAI
            from config import settings

            client = OpenAI(api_key=settings.OPENAI_API_KEY)

            response = client.audio.speech.create(
                model=model,
                voice=voice_id,
                input=text,
                speed=speed
            )

            response.stream_to_file(output_path)
            return True
        except Exception as e:
            print(f"OpenAI TTS error: {e}")
            return False

    async def synthesize(
        self,
        text: str,
        voice_profile_id: str = "zh_xiaoxiao",
        speed: str = "normal",
        output_filename: str = None
    ) -> Optional[str]:
        """
        合成语音
        返回音频文件路径
        """
        # 清理文本，移除Markdown格式（最后一道防线）
        text = self._clean_text_for_tts(text)

        profile = VOICE_PROFILES.get(voice_profile_id)
        if not profile:
            profile = VOICE_PROFILES["zh_xiaoxiao"]

        # 生成输出文件名
        if not output_filename:
            output_filename = f"{uuid.uuid4().hex}.mp3"
        output_path = str(self.audio_dir / output_filename)

        # 速度映射
        speed_map = {
            "slow": ("-20%", 0.8),
            "normal": ("+0%", 1.0),
            "fast": ("+20%", 1.2)
        }
        edge_rate, openai_speed = speed_map.get(speed, ("+0%", 1.0))

        # 根据引擎选择合成方法
        success = False
        print(f"[TTS] 开始合成: voice={voice_profile_id}, engine={profile.engine.value}, text_len={len(text)}")

        if profile.engine == TTSEngine.EDGE:
            print(f"[TTS] 使用Edge TTS: {profile.voice_id}")
            success = await self.synthesize_edge_tts(
                text=text,
                voice_id=profile.voice_id,
                output_path=output_path,
                rate=edge_rate
            )
        elif profile.engine == TTSEngine.OPENAI:
            # 直接使用Edge TTS回退，因为OpenAI API不可用
            print(f"[TTS] OpenAI音色请求，直接回退到Edge TTS")
            # 根据性别选择合适的Edge TTS音色
            fallback_voice = "zh-CN-XiaoxiaoNeural" if profile.gender == "female" else "zh-CN-YunxiNeural"
            print(f"[TTS] 回退音色: {fallback_voice} (gender={profile.gender})")
            success = await self.synthesize_edge_tts(
                text=text,
                voice_id=fallback_voice,
                output_path=output_path,
                rate=edge_rate
            )

        print(f"[TTS] 合成结果: success={success}, file={output_path}")

        if success and os.path.exists(output_path):
            return output_filename
        return None
