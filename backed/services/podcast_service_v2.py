"""
播客生成服务 V2 - 增强版
支持多音色、双主持人、真实音频生成、多种播客模板
"""
import os
import asyncio
import uuid
import json
import re
from typing import Optional, List, Dict, Tuple
from sqlalchemy.orm import Session
from datetime import datetime
from pathlib import Path

from models import PodcastEpisode, ChatHistory, QuizAttempt, BlogPost
from services.ai_service import AIService, normalize_llm_output
from services.tts_service import (
    TTSService, VOICE_PROFILES, PODCAST_TEMPLATES,
    VoiceProfile, TTSEngine, AUDIO_DIR
)


class PodcastServiceV2:
    """增强版播客生成服务"""

    def __init__(self, db: Session):
        self.db = db
        self.ai_service = AIService()
        self.tts_service = TTSService()

    # ==================== 音色和模板管理 ====================

    def get_voices(self, language: str = None) -> List[Dict]:
        """获取可用音色列表"""
        return self.tts_service.get_available_voices(language)

    def get_templates(self) -> Dict:
        """获取播客模板"""
        return PODCAST_TEMPLATES

    # ==================== 播客生成 ====================

    async def generate_podcast(
        self,
        user_id: int,
        source_type: str,
        source_id: str,
        template: str = "lecture",
        voice_host: str = "zh_xiaoxiao",
        voice_guest: str = None,
        language: str = "zh",
        speed: str = "normal",
        generate_audio: bool = True
    ) -> PodcastEpisode:
        """
        统一的播客生成入口

        Args:
            user_id: 用户ID
            source_type: 来源类型 (chat/blog/attempt/custom)
            source_id: 来源ID
            template: 播客模板
            voice_host: 主持人音色
            voice_guest: 嘉宾音色（双人模式）
            language: 语言
            speed: 语速
            generate_audio: 是否生成音频文件
        """
        # 1. 获取源内容
        source_content = await self._get_source_content(
            user_id, source_type, source_id
        )

        # 2. 获取模板配置
        template_config = PODCAST_TEMPLATES.get(template, PODCAST_TEMPLATES["lecture"])
        is_dialogue = template_config["hosts"] == 2

        # 3. 生成播客标题
        title = await self._generate_title(source_content, template, language)

        # 4. 生成播客稿本
        if is_dialogue and voice_guest:
            script_data = await self._generate_dialogue_script(
                source_content, template_config, language
            )
        else:
            script_data = await self._generate_single_script(
                source_content, template_config, language
            )

        # 5. 生成音频（如果需要）
        audio_url = None
        audio_segments = []
        duration_sec = 0

        if generate_audio:
            if is_dialogue and voice_guest:
                audio_url, audio_segments, duration_sec = await self._generate_dialogue_audio(
                    script_data["segments"],
                    voice_host,
                    voice_guest,
                    speed
                )
            else:
                audio_url, duration_sec = await self._generate_single_audio(
                    script_data["plain_text"],
                    voice_host,
                    speed
                )
        else:
            # 估算时长
            duration_sec = self._estimate_duration(
                script_data["plain_text"], speed, language
            )

        # 6. 保存到数据库
        # 存储额外元数据
        episode_meta = {
            "template": template,
            "voice_host": voice_host,
            "voice_guest": voice_guest,
            "audio_url": audio_url,
            "audio_segments": audio_segments,
            "is_dialogue": is_dialogue,
            "language": language,
            "speed": speed
        }

        episode = PodcastEpisode(
            user_id=user_id,
            source_type=source_type,
            source_ref_id=source_id,
            title=title,
            script_md=script_data["markdown"],
            script_plain=script_data["plain_text"],
            duration_est_sec=duration_sec,
            voice=voice_host,
            status='ready' if audio_url else 'draft',
            meta_json=episode_meta  # 保存到数据库
        )

        self.db.add(episode)
        self.db.commit()
        self.db.refresh(episode)

        # 返回时附加元数据
        episode.meta = episode_meta
        return episode

    async def _get_source_content(
        self, user_id: int, source_type: str, source_id: str
    ) -> str:
        """获取源内容"""
        if source_type == "chat":
            # 先尝试用conversation_id查询
            messages = self.db.query(ChatHistory).filter(
                ChatHistory.conversation_id == source_id,
                ChatHistory.user_id == user_id
            ).order_by(ChatHistory.create_time).all()

            # 如果没找到，尝试用session_id查询（兼容旧数据）
            if not messages:
                messages = self.db.query(ChatHistory).filter(
                    ChatHistory.session_id == source_id,
                    ChatHistory.user_id == user_id
                ).order_by(ChatHistory.create_time).all()

            if not messages:
                raise ValueError(f"No messages found for conversation_id: {source_id}")

            content = ""
            for msg in messages:
                # 每条记录包含问答对，同时提取question和answer
                if msg.question:
                    content += f"学生: {msg.question}\n"
                if msg.answer:
                    content += f"AI助教: {msg.answer}\n"
            return content

        elif source_type == "blog":
            blog = self.db.query(BlogPost).filter(
                BlogPost.id == int(source_id),
                BlogPost.user_id == user_id
            ).first()

            if not blog:
                raise ValueError(f"博客不存在: {source_id}")

            return f"标题: {blog.title}\n\n{blog.content_md}"

        elif source_type == "attempt":
            attempt = self.db.query(QuizAttempt).filter(
                QuizAttempt.id == int(source_id),
                QuizAttempt.user_id == user_id
            ).first()

            if not attempt:
                raise ValueError(f"答题记录不存在: {source_id}")

            return f"答题记录 #{source_id}\n得分: {attempt.score}\n"

        elif source_type == "custom":
            # 自定义内容直接使用source_id作为内容
            return source_id

        else:
            raise ValueError(f"不支持的来源类型: {source_type}")

    async def _generate_title(
        self, content: str, template: str, language: str
    ) -> str:
        """生成播客标题"""
        prompt = f"""
根据以下内容，生成一个吸引人的播客标题（15字以内）。
只返回标题文本，不要其他内容。

内容摘要：
{content[:500]}

标题："""

        response, _ = self.ai_service.chat(prompt)
        response = normalize_llm_output(response)
        title = response.strip().replace('"', '').replace("'", '')
        return title[:100]

    async def _generate_single_script(
        self, content: str, template_config: Dict, language: str
    ) -> Dict:
        """生成单人播客稿本"""
        structure = "、".join(template_config["structure"])

        prompt = f"""
你是一位专业的播客主持人，需要将以下内容转换为播客稿本。

播客风格：{template_config["name"]}
结构要求：{structure}

要求：
1. 开场自然亲切，如"大家好，欢迎收听本期播客..."
2. 使用口语化表达，避免书面语
3. 适当加入语气词和过渡语
4. 每段控制在30-60秒朗读时长
5. 结尾要有总结和互动引导
6. 输出Markdown格式

源内容：
{content[:3000]}

播客稿本："""

        response, _ = self.ai_service.chat(prompt)
        script_md = normalize_llm_output(response)
        script_plain = self._markdown_to_plain(script_md)

        return {
            "markdown": script_md,
            "plain_text": script_plain,
            "segments": [{"speaker": "host", "text": script_plain}]
        }

    async def _generate_dialogue_script(
        self, content: str, template_config: Dict, language: str
    ) -> Dict:
        """生成双人对话播客稿本"""
        structure = "、".join(template_config["structure"])

        prompt = f"""
你是一位专业的播客编剧，需要将以下内容转换为双人对话播客稿本。

播客风格：{template_config["name"]}
结构要求：{structure}

角色设定：
- 主持人A（小明）：负责引导话题、提问
- 主持人B（小红）：负责解答、补充观点

要求：
1. 对话自然流畅，有互动感
2. 每人每次发言控制在20-40秒
3. 适当加入语气词、笑声等
4. 用[A]和[B]标记说话人
5. 输出格式示例：
   [A] 大家好，欢迎收听...
   [B] 今天我们要聊的话题是...

源内容：
{content[:3000]}

对话稿本："""

        response, _ = self.ai_service.chat(prompt)
        script_md = normalize_llm_output(response)

        # 解析对话段落
        segments = self._parse_dialogue_segments(script_md)
        script_plain = self._markdown_to_plain(script_md)

        return {
            "markdown": script_md,
            "plain_text": script_plain,
            "segments": segments
        }

    def _parse_dialogue_segments(self, script: str) -> List[Dict]:
        """解析对话段落"""
        segments = []
        pattern = r'\[([AB])\]\s*(.+?)(?=\[[AB]\]|$)'
        matches = re.findall(pattern, script, re.DOTALL)

        for speaker, text in matches:
            segments.append({
                "speaker": "host" if speaker == "A" else "guest",
                "text": text.strip()
            })

        return segments if segments else [{"speaker": "host", "text": script}]

    async def _generate_single_audio(
        self, text: str, voice_id: str, speed: str
    ) -> Tuple[Optional[str], int]:
        """生成单人音频"""
        filename = await self.tts_service.synthesize(
            text=text,
            voice_profile_id=voice_id,
            speed=speed
        )

        if filename:
            duration = self._estimate_duration(text, speed, "zh")
            return f"/static/audio/{filename}", duration

        return None, self._estimate_duration(text, speed, "zh")

    async def _generate_dialogue_audio(
        self,
        segments: List[Dict],
        voice_host: str,
        voice_guest: str,
        speed: str
    ) -> Tuple[Optional[str], List[Dict], int]:
        """生成双人对话音频"""
        audio_segments = []
        total_duration = 0
        segment_files = []  # 保存分段文件路径用于合并

        for i, segment in enumerate(segments):
            voice_id = voice_host if segment["speaker"] == "host" else voice_guest
            filename = await self.tts_service.synthesize(
                text=segment["text"],
                voice_profile_id=voice_id,
                speed=speed,
                output_filename=f"segment_{uuid.uuid4().hex[:8]}_{i}.mp3"
            )

            if filename:
                duration = self._estimate_duration(segment["text"], speed, "zh")
                full_path = AUDIO_DIR / filename
                segment_files.append(str(full_path))
                audio_segments.append({
                    "index": i,
                    "speaker": segment["speaker"],
                    "audio_url": f"/static/audio/{filename}",
                    "duration": duration
                })
                total_duration += duration

        # 合并所有音频分段为一个完整文件
        combined_url = None
        if segment_files:
            combined_filename = f"podcast_{uuid.uuid4().hex}.mp3"
            combined_path = AUDIO_DIR / combined_filename

            try:
                combined_url = await self._merge_audio_files(segment_files, str(combined_path))
                if combined_url:
                    combined_url = f"/static/audio/{combined_filename}"
                    # 获取实际音频时长
                    try:
                        from pydub import AudioSegment
                        combined_audio = AudioSegment.from_mp3(str(combined_path))
                        total_duration = int(len(combined_audio) / 1000)  # 毫秒转秒
                    except:
                        pass
            except Exception as e:
                print(f"音频合并失败: {e}")
                # 如果合并失败，使用第一个分段
                combined_url = audio_segments[0]["audio_url"] if audio_segments else None

        return combined_url, audio_segments, total_duration

    async def _merge_audio_files(self, file_paths: List[str], output_path: str) -> Optional[str]:
        """合并多个音频文件为一个（纯Python实现，不依赖ffmpeg）"""
        try:
            # 方法1: 直接拼接MP3文件（简单但有效）
            # MP3文件可以直接拼接，大多数播放器都能正确播放
            with open(output_path, 'wb') as outfile:
                for file_path in file_paths:
                    if os.path.exists(file_path):
                        with open(file_path, 'rb') as infile:
                            outfile.write(infile.read())

            # 计算合并后文件大小
            file_size = os.path.getsize(output_path)
            print(f"音频合并成功: {output_path}, 大小: {file_size/1024:.1f}KB")
            return output_path
        except Exception as e:
            print(f"音频合并错误: {e}")
            return None

    def _markdown_to_plain(self, markdown_text: str) -> str:
        """将Markdown转为纯文本"""
        text = re.sub(r'#+\s+', '', markdown_text)
        text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
        text = re.sub(r'\*(.+?)\*', r'\1', text)
        text = re.sub(r'\[(.+?)\]\(.+?\)', r'\1', text)
        text = re.sub(r'`(.+?)`', r'\1', text)
        text = re.sub(r'>\s+', '', text)
        text = re.sub(r'-\s+', '', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()

    def _estimate_duration(self, text: str, speed: str, language: str) -> int:
        """估算播客时长（秒）"""
        if language.startswith("zh"):
            chars_per_minute = {"slow": 180, "normal": 240, "fast": 300}.get(speed, 240)
            char_count = len(text)
            duration_minutes = char_count / chars_per_minute
        else:
            words_per_minute = {"slow": 120, "normal": 160, "fast": 200}.get(speed, 160)
            word_count = len(text.split())
            duration_minutes = word_count / words_per_minute

        return int(duration_minutes * 60)
