"""
播客生成服务
从聊天历史、答题记录、博客生成播客稿
"""
from sqlalchemy.orm import Session
from models import PodcastEpisode, ChatHistory, QuizAttempt, BlogPost
from services.ai_service import AIService, normalize_llm_output
from typing import Tuple
import uuid
import re


class PodcastService:
    """播客生成服务"""

    def __init__(self, db: Session):
        self.db = db
        self.ai_service = AIService()

    def generate_from_chat(
        self,
        user_id: int,
        conversation_id: str,
        style: str = "lecture",
        language: str = "zh",
        speed: str = "normal"
    ) -> PodcastEpisode:
        """从聊天历史生成播客稿"""

        # 1. 读取对话消息
        messages = self.db.query(ChatHistory).filter(
            ChatHistory.conversation_id == conversation_id,
            ChatHistory.user_id == user_id
        ).order_by(ChatHistory.create_time).all()

        if not messages:
            raise ValueError(f"No messages found for conversation_id: {conversation_id}")

        # 2. 构建对话内容
        conversation_text = ""
        for msg in messages:
            if msg.role == 'user':
                conversation_text += f"学生问: {msg.question}\n"
            elif msg.role == 'assistant':
                conversation_text += f"AI答: {msg.answer}\n"

        # 3. 生成播客标题
        title = self._generate_title(conversation_text, language)

        # 4. 生成播客稿
        script_md = self._generate_podcast_script(
            conversation_text, style, language, speed
        )

        # 5. 转换为纯文本（用于朗读）
        script_plain = self._markdown_to_plain(script_md)

        # 6. 估算时长（按语速）
        duration_est_sec = self._estimate_duration(script_plain, speed, language)

        # 7. 保存到数据库
        episode = PodcastEpisode(
            user_id=user_id,
            source_type='chat',
            source_ref_id=conversation_id,
            title=title,
            script_md=script_md,
            script_plain=script_plain,
            duration_est_sec=duration_est_sec,
            status='draft'
        )

        self.db.add(episode)
        self.db.commit()
        self.db.refresh(episode)

        return episode

    def generate_from_attempt(
        self,
        user_id: int,
        attempt_id: int,
        style: str = "review",
        language: str = "zh",
        speed: str = "normal"
    ) -> PodcastEpisode:
        """从答题记录生成播客稿"""

        # 1. 读取答题记录
        attempt = self.db.query(QuizAttempt).filter(
            QuizAttempt.id == attempt_id,
            QuizAttempt.user_id == user_id
        ).first()

        if not attempt:
            raise ValueError(f"Quiz attempt not found: {attempt_id}")

        # 2. 构建错题内容
        attempt_text = f"答题记录ID: {attempt_id}\n"
        attempt_text += f"得分: {attempt.score}\n"
        # 这里可以扩展读取具体的错题详情

        # 3. 生成播客标题
        title = f"错题复习播客 - 答题记录{attempt_id}"

        # 4. 生成播客稿
        script_md = self._generate_review_script(
            attempt_text, style, language, speed
        )

        # 5. 转换为纯文本
        script_plain = self._markdown_to_plain(script_md)

        # 6. 估算时长
        duration_est_sec = self._estimate_duration(script_plain, speed, language)

        # 7. 保存到数据库
        episode = PodcastEpisode(
            user_id=user_id,
            source_type='attempt',
            source_ref_id=str(attempt_id),
            title=title,
            script_md=script_md,
            script_plain=script_plain,
            duration_est_sec=duration_est_sec,
            status='draft'
        )

        self.db.add(episode)
        self.db.commit()
        self.db.refresh(episode)

        return episode

    def generate_from_blog(
        self,
        user_id: int,
        blog_id: int,
        style: str = "lecture",
        language: str = "zh",
        speed: str = "normal"
    ) -> PodcastEpisode:
        """从博客生成播客稿"""

        # 1. 读取博客
        blog = self.db.query(BlogPost).filter(
            BlogPost.id == blog_id,
            BlogPost.user_id == user_id
        ).first()

        if not blog:
            raise ValueError(f"Blog not found: {blog_id}")

        # 2. 生成播客标题
        title = f"{blog.title} - 播客版"

        # 3. 将博客转为口语化播客稿
        script_md = self._blog_to_podcast_script(
            blog.content_md, blog.title, style, language, speed
        )

        # 4. 转换为纯文本
        script_plain = self._markdown_to_plain(script_md)

        # 5. 估算时长
        duration_est_sec = self._estimate_duration(script_plain, speed, language)

        # 6. 保存到数据库
        episode = PodcastEpisode(
            user_id=user_id,
            source_type='blog',
            source_ref_id=str(blog_id),
            title=title,
            script_md=script_md,
            script_plain=script_plain,
            duration_est_sec=duration_est_sec,
            status='draft'
        )

        self.db.add(episode)
        self.db.commit()
        self.db.refresh(episode)

        return episode

    def _generate_title(self, conversation_text: str, language: str) -> str:
        """生成播客标题"""
        prompt = f"""
根据以下对话内容，生成一个简短的播客标题（10字以内）。
只返回标题文本，不要其他内容。

对话内容：
{conversation_text[:500]}

标题："""

        response, _ = self.ai_service.chat(prompt)
        response = normalize_llm_output(response)
        title = response.strip().replace('"', '').replace("'", '')
        return title[:100]

    def _generate_podcast_script(
        self, conversation_text: str, style: str, language: str, speed: str
    ) -> str:
        """生成播客稿（Markdown格式）"""

        style_desc = "讲解式" if style == "lecture" else "复习式"

        prompt = f"""
你是一位AI助教，需要将以下对话内容转换为适合朗读的播客稿。

要求：
1. 开场：自我介绍"你好，我是你的AI助教，今天我们来聊聊..."
2. 主体：将对话内容转为{style_desc}讲解，使用短句、口语化表达
3. 每段30-60秒内容，适合讲解
4. 结尾：给出3个自测题
5. 输出Markdown格式，但内容要适合朗读
6. 禁止返回dict或list结构，只返回纯文本

对话内容：
{conversation_text[:2000]}

播客稿："""

        response, _ = self.ai_service.chat(prompt)
        response = normalize_llm_output(response)

        return response

    def _generate_review_script(
        self, attempt_text: str, style: str, language: str, speed: str
    ) -> str:
        """生成错题复习播客稿"""

        prompt = f"""
你是一位AI助教，需要将以下答题记录转换为错题复习播客稿。

要求：
1. 开场：自我介绍"你好，我是你的AI助教，今天我们来复习错题..."
2. 错题回顾：逐题讲解错因和正确思路
3. 知识点拓展：相关知识点复习
4. 结尾：给出3个练习题
5. 使用短句、口语化表达
6. 输出Markdown格式，但内容要适合朗读

答题记录：
{attempt_text}

播客稿："""

        response, _ = self.ai_service.chat(prompt)
        response = normalize_llm_output(response)

        return response

    def _blog_to_podcast_script(
        self, blog_content: str, blog_title: str, style: str, language: str, speed: str
    ) -> str:
        """将博客转为播客稿"""

        prompt = f"""
你是一位AI助教，需要将以下博客文章转换为适合朗读的播客稿。

要求：
1. 开场：自我介绍"你好，我是你的AI助教，今天我们来学习{blog_title}..."
2. 将书面语转为口语化表达
3. 保留核心知识点，但用更生动的方式讲解
4. 引用来源可以简单提及，不需要每句都读
5. 结尾：总结要点并给出3个自测题
6. 使用短句、适合朗读
7. 输出Markdown格式

博客内容：
{blog_content[:2000]}

播客稿："""

        response, _ = self.ai_service.chat(prompt)
        response = normalize_llm_output(response)

        return response

    def _markdown_to_plain(self, markdown_text: str) -> str:
        """将Markdown转为纯文本（用于朗读）"""
        # 移除Markdown标记
        text = re.sub(r'#+\s+', '', markdown_text)  # 移除标题标记
        text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)  # 移除粗体
        text = re.sub(r'\*(.+?)\*', r'\1', text)  # 移除斜体
        text = re.sub(r'\[(.+?)\]\(.+?\)', r'\1', text)  # 移除链接
        text = re.sub(r'`(.+?)`', r'\1', text)  # 移除代码标记
        text = re.sub(r'>\s+', '', text)  # 移除引用标记
        text = re.sub(r'-\s+', '', text)  # 移除列表标记
        text = re.sub(r'\n{3,}', '\n\n', text)  # 合并多余空行

        return text.strip()

    def _estimate_duration(self, text: str, speed: str, language: str) -> int:
        """估算播客时长（秒）"""
        # 中文：每分钟约200-300字
        # 英文：每分钟约150-200词

        if language == "zh":
            chars_per_minute = {
                "slow": 180,
                "normal": 240,
                "fast": 300
            }.get(speed, 240)

            char_count = len(text)
            duration_minutes = char_count / chars_per_minute
        else:
            words_per_minute = {
                "slow": 120,
                "normal": 160,
                "fast": 200
            }.get(speed, 160)

            word_count = len(text.split())
            duration_minutes = word_count / words_per_minute

        return int(duration_minutes * 60)

    def get_episode(self, episode_id: int, user_id: int) -> PodcastEpisode:
        """获取播客详情"""
        episode = self.db.query(PodcastEpisode).filter(
            PodcastEpisode.id == episode_id,
            PodcastEpisode.user_id == user_id
        ).first()

        if not episode:
            raise ValueError(f"Podcast episode not found: {episode_id}")

        return episode

    def update_episode(
        self, episode_id: int, user_id: int, title: str = None,
        script_md: str = None, voice: str = None
    ) -> PodcastEpisode:
        """更新播客"""
        episode = self.get_episode(episode_id, user_id)

        if title:
            episode.title = title
        if script_md:
            episode.script_md = script_md
            episode.script_plain = self._markdown_to_plain(script_md)
        if voice:
            episode.voice = voice

        self.db.commit()
        self.db.refresh(episode)

        return episode

    def mark_ready(self, episode_id: int, user_id: int) -> PodcastEpisode:
        """标记播客为可播放状态"""
        episode = self.get_episode(episode_id, user_id)
        episode.status = 'ready'

        self.db.commit()
        self.db.refresh(episode)

        return episode

    def list_episodes(
        self, user_id: int, status: str = None, limit: int = 20
    ) -> list:
        """获取播客列表"""
        query = self.db.query(PodcastEpisode).filter(
            PodcastEpisode.user_id == user_id
        )

        if status:
            query = query.filter(PodcastEpisode.status == status)

        episodes = query.order_by(
            PodcastEpisode.create_time.desc()
        ).limit(limit).all()

        return episodes
