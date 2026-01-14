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

【重要要求】：
1. 必须使用纯口语化表达，就像在和朋友聊天一样
2. 禁止使用任何Markdown格式（不要用**加粗**、*斜体*、#标题、列表符号等）
3. 开场要自然亲切，比如"嘿，大家好呀，欢迎收听本期节目"
4. 适当加入语气词，如"嗯"、"对吧"、"你想想看"、"说实话"、"其实呢"
5. 可以有自然的停顿和思考，如"让我想想怎么说..."、"这个嘛..."
6. 用"你"来称呼听众，增加亲切感
7. 结尾要有互动引导，如"你觉得呢？欢迎留言告诉我"
8. 每段控制在3-5句话，不要太长

输出示例风格：
嘿，大家好呀！欢迎收听本期节目。今天咱们来聊一个特别有意思的话题。说实话，我自己研究这个的时候也觉得挺神奇的。你想想看，如果...对吧？所以呢，接下来我就给大家好好讲讲这里面的门道...

源内容：
{content[:3000]}

播客稿本："""

        response, _ = self.ai_service.chat(prompt)
        script_md = normalize_llm_output(response)
        script_plain = self._markdown_to_plain(script_md)

        return {
            "markdown": script_md,
            "plain_text": script_plain,
            "segments": [{"speaker": "host", "text": self._clean_speech_text(script_plain)}]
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
- 主持人A（小明）：负责引导话题、提问，语气活泼好奇
- 主持人B（小红）：负责解答、补充观点，语气专业亲切

【重要要求】：
1. 必须使用纯口语化表达，就像两个朋友在聊天
2. 禁止使用任何Markdown格式（不要用**加粗**、*斜体*、#标题等）
3. 适当加入语气词，如"嗯"、"哎"、"对对对"、"哈哈"、"是吧"、"你说呢"
4. 可以有自然的停顿、思考，如"让我想想..."、"这个嘛..."
5. 每人每次发言控制在2-4句话，不要太长
6. 对话要有来有往，有互动感，可以互相打断或接话
7. 用[A]和[B]标记说话人，标记后直接写对话内容

输出格式示例：
[A] 嘿，欢迎大家收听我们的节目！今天咱们聊点有意思的话题。
[B] 对对对，我早就想聊这个了！你知道吗，最近好多人都在问这个问题。
[A] 是吧？那你给大家讲讲呗，我也挺好奇的。
[B] 好嘞，那我就简单说说哈...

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
            # 清理文本：去掉[A]、[B]标记和Markdown格式
            clean_text = self._clean_speech_text(text.strip())
            if clean_text:  # 只添加非空文本
                segments.append({
                    "speaker": "host" if speaker == "A" else "guest",
                    "text": clean_text
                })

        return segments if segments else [{"speaker": "host", "text": self._clean_speech_text(script)}]

    def _clean_speech_text(self, text: str) -> str:
        """清理语音文本，去掉不应该朗读的内容"""
        original_text = text  # 保存原始文本用于调试

        # 去掉[A]、[B]等说话人标记
        text = re.sub(r'\[[AB]\]\s*', '', text)

        # 去掉 **主持人A:** 或 **主持人B:** 等格式
        text = re.sub(r'\*\*主持人[AB][:：]\*\*\s*', '', text)
        text = re.sub(r'\*\*Host\s*[AB][:：]\*\*\s*', '', text, flags=re.IGNORECASE)
        text = re.sub(r'\*\*Speaker\s*[AB][:：]\*\*\s*', '', text, flags=re.IGNORECASE)

        # 去掉 主持人A: 或 主持人B: 等格式（不带星号）
        text = re.sub(r'主持人[AB][:：]\s*', '', text)
        text = re.sub(r'Host\s*[AB][:：]\s*', '', text, flags=re.IGNORECASE)
        text = re.sub(r'Speaker\s*[AB][:：]\s*', '', text, flags=re.IGNORECASE)

        # 去掉**粗体**标记 - 使用更宽松的匹配，处理跨行情况
        text = re.sub(r'\*\*([^*]*?)\*\*', r'\1', text, flags=re.DOTALL)

        # 去掉*斜体*标记 - 使用更宽松的匹配
        text = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', r'\1', text)

        # 去掉__粗体__标记
        text = re.sub(r'__([^_]+)__', r'\1', text)

        # 去掉_斜体_标记
        text = re.sub(r'(?<!_)_([^_]+)_(?!_)', r'\1', text)

        # 去掉所有剩余的星号（包括单个、双个、多个）
        text = re.sub(r'\*+', '', text)

        # 去掉所有剩余的下划线连续符号
        text = re.sub(r'_{2,}', '', text)

        # 去掉`代码`标记
        text = re.sub(r'`([^`]+)`', r'\1', text)
        # 去掉代码块 ```code```
        text = re.sub(r'```[\s\S]*?```', '', text)
        # 去掉单独的反引号
        text = re.sub(r'`+', '', text)

        # 去掉Markdown标题标记
        text = re.sub(r'^#+\s*', '', text, flags=re.MULTILINE)

        # 去掉Markdown链接，保留文本
        text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)

        # 去掉Markdown列表标记
        text = re.sub(r'^\s*[-*+]\s+', '', text, flags=re.MULTILINE)
        text = re.sub(r'^\s*\d+\.\s+', '', text, flags=re.MULTILINE)

        # 去掉引用标记
        text = re.sub(r'^\s*>\s*', '', text, flags=re.MULTILINE)

        # 去掉多余的空行
        text = re.sub(r'\n{2,}', '\n', text)

        # 最终清理：确保没有遗漏的星号和特殊符号
        text = text.replace('*', '')
        text = text.replace('#', '')

        # 去掉首尾空白
        result = text.strip()

        # 调试日志：如果清理前后不同，打印出来
        if '*' in original_text or '**' in original_text:
            print(f"[TTS清理] 原文含星号: {original_text[:100]}...")
            print(f"[TTS清理] 清理后: {result[:100]}...")

        return result

    async def _generate_single_audio(
        self, text: str, voice_id: str, speed: str
    ) -> Tuple[Optional[str], int]:
        """生成单人音频"""
        # 清理文本，确保没有星号等Markdown格式
        clean_text = self._clean_speech_text(text)
        print(f"[TTS单人] 原文长度: {len(text)}, 清理后长度: {len(clean_text)}")

        filename = await self.tts_service.synthesize(
            text=clean_text,
            voice_profile_id=voice_id,
            speed=speed
        )

        if filename:
            duration = self._estimate_duration(clean_text, speed, "zh")
            return f"/static/audio/{filename}", duration

        return None, self._estimate_duration(clean_text, speed, "zh")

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
            # 再次清理文本，确保没有星号等Markdown格式
            clean_text = self._clean_speech_text(segment["text"])
            print(f"[TTS段落{i}] 原文: {segment['text'][:50]}...")
            print(f"[TTS段落{i}] 清理后: {clean_text[:50]}...")

            filename = await self.tts_service.synthesize(
                text=clean_text,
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

# 触发重新加载 - 修复星号问题 v2
