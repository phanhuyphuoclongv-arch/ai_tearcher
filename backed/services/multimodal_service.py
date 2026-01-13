"""
Multimodal Service - 多模态AI服务
支持图片理解、题目识别、手写批改等功能
对应课程第9章：看图说话/多模态NLP
"""
import base64
import json
import logging
import uuid
from typing import Optional, List, Dict, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
import httpx

from config import settings

logger = logging.getLogger(__name__)


class ImageType(str, Enum):
    """支持的图片类型"""
    PNG = "png"
    JPG = "jpg"
    JPEG = "jpeg"
    GIF = "gif"
    WEBP = "webp"


class SubjectType(str, Enum):
    """学科类型"""
    MATH = "math"
    PHYSICS = "physics"
    CHEMISTRY = "chemistry"
    BIOLOGY = "biology"
    COMPUTER_SCIENCE = "computer_science"
    GENERAL = "general"


@dataclass
class ImageInput:
    """图片输入模型"""
    image_base64: str  # Base64编码的图片
    image_type: ImageType = ImageType.PNG
    prompt: Optional[str] = None  # 用户的文字问题


@dataclass
class ImageAnalysisResult:
    """图片分析结果"""
    description: str  # 图片描述
    detected_text: Optional[str] = None  # 识别出的文字
    detected_objects: List[str] = field(default_factory=list)  # 检测到的对象
    confidence: float = 0.0  # 置信度
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class QuestionSolution:
    """题目解答结果"""
    question_text: str  # 识别出的题目文本
    solution: str  # 解答过程
    answer: str  # 最终答案
    steps: List[Dict[str, str]] = field(default_factory=list)  # 解题步骤
    confidence: float = 0.0  # 置信度
    subject: SubjectType = SubjectType.GENERAL


@dataclass
class HandwritingGradeResult:
    """手写批改结果"""
    recognized_text: str  # 识别出的手写内容
    score: int  # 得分
    max_score: int  # 满分
    feedback: str  # 详细反馈
    errors: List[Dict[str, str]] = field(default_factory=list)  # 错误列表
    is_correct: bool = False


class MultimodalService:
    """
    多模态服务 - 处理图片+文本混合输入

    支持的功能:
    1. 图片内容分析
    2. 图片题目识别与解答
    3. 手写答案批改
    4. 多模态对话
    """

    # 支持视觉的模型列表
    VISION_MODELS = [
        "gpt-4o",
        "gpt-4o-mini",
        "gpt-4-vision-preview",
        "gpt-4-turbo",
        "qwen-vl-plus",
        "qwen-vl-max",
        "glm-4v",
        "claude-3-opus",
        "claude-3-sonnet",
        "claude-3-5-sonnet",
        "claude-sonnet-4-5-20250929",
    ]

    def __init__(self, model_name: Optional[str] = None):
        """
        初始化多模态服务

        Args:
            model_name: 支持视觉的模型名称，默认使用配置中的模型
        """
        self.model_name = model_name or getattr(settings, 'VISION_MODEL_NAME', 'gpt-4o')
        self.api_key = getattr(settings, 'OPENAI_API_KEY', '')
        self.base_url = getattr(settings, 'OPENAI_BASE_URL', 'https://api.openai.com/v1')
        self.timeout = 120.0  # 多模态请求需要更长超时

        # 检查API Key是否配置
        if not self.api_key:
            logger.warning("OPENAI_API_KEY未配置，多模态功能将无法正常使用")

        logger.info(f"MultimodalService initialized with model: {self.model_name}, base_url: {self.base_url}")

    def _build_image_content(self, image_input: ImageInput) -> Dict[str, Any]:
        """构建图片内容格式（OpenAI Vision API格式）"""
        # 确保base64数据格式正确
        image_data = image_input.image_base64
        if not image_data.startswith("data:"):
            media_type = f"image/{image_input.image_type.value}"
            image_data = f"data:{media_type};base64,{image_data}"

        return {
            "type": "image_url",
            "image_url": {
                "url": image_data,
                "detail": "high"  # 高清模式，更好识别细节
            }
        }

    def _build_messages(
        self,
        image_input: ImageInput,
        system_prompt: str,
        user_prompt: str
    ) -> List[Dict[str, Any]]:
        """构建多模态消息格式"""
        messages = [
            {"role": "system", "content": system_prompt}
        ]

        # 构建用户消息（图片+文字）
        user_content = []

        # 添加图片
        user_content.append(self._build_image_content(image_input))

        # 添加文字提示
        if image_input.prompt:
            user_content.append({
                "type": "text",
                "text": f"{user_prompt}\n\n用户问题: {image_input.prompt}"
            })
        else:
            user_content.append({
                "type": "text",
                "text": user_prompt
            })

        messages.append({"role": "user", "content": user_content})

        return messages

    async def _call_vision_api(
        self,
        messages: List[Dict[str, Any]],
        max_tokens: int = 4096
    ) -> Tuple[str, Dict[str, Any]]:
        """
        调用视觉API

        Returns:
            (响应文本, 元数据)
        """
        # 检查API Key是否配置
        if not self.api_key:
            logger.error("OPENAI_API_KEY未配置，无法调用多模态API")
            raise RuntimeError("多模态功能未配置：请在.env文件中设置OPENAI_API_KEY")

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model_name,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": 0.3  # 较低温度保证准确性
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload
                )

                # 处理HTTP错误
                if response.status_code == 401:
                    logger.error("API Key无效或已过期")
                    raise RuntimeError("API Key无效，请检查OPENAI_API_KEY配置")
                elif response.status_code == 403:
                    logger.error("API访问被拒绝，可能是权限问题")
                    raise RuntimeError("API访问被拒绝，请检查API Key权限")
                elif response.status_code == 429:
                    logger.error("API请求频率超限")
                    raise RuntimeError("请求过于频繁，请稍后重试")
                elif response.status_code == 503:
                    logger.error("API服务暂时不可用")
                    raise RuntimeError("AI服务暂时不可用，请稍后重试")

                response.raise_for_status()

                result = response.json()
                content = result["choices"][0]["message"]["content"]

                metadata = {
                    "model": result.get("model"),
                    "usage": result.get("usage", {}),
                    "finish_reason": result["choices"][0].get("finish_reason")
                }

                return content, metadata

        except httpx.TimeoutException:
            logger.error("Vision API timeout")
            raise TimeoutError("多模态API请求超时，请稍后重试")
        except httpx.HTTPStatusError as e:
            logger.error(f"Vision API HTTP error: {e.response.status_code}, response: {e.response.text[:500]}")
            raise RuntimeError(f"多模态API请求失败: {e.response.status_code}")
        except httpx.ConnectError:
            logger.error(f"无法连接到API服务器: {self.base_url}")
            raise RuntimeError(f"无法连接到AI服务，请检查网络或API地址配置")
        except Exception as e:
            logger.error(f"Vision API error: {str(e)}")
            raise RuntimeError(f"多模态API调用异常: {str(e)}")

    async def analyze_image(
        self,
        image_input: ImageInput,
        system_prompt: Optional[str] = None
    ) -> ImageAnalysisResult:
        """
        分析图片内容

        Args:
            image_input: 图片输入
            system_prompt: 系统提示词

        Returns:
            ImageAnalysisResult: 分析结果
        """
        trace_id = str(uuid.uuid4())
        logger.info(f"[{trace_id}] Analyzing image")

        default_system = """你是一个专业的图像分析助手。请仔细分析图片内容，提供详细描述。
如果图片中包含文字，请识别并提取出来。
如果图片中包含特定对象（如公式、图表、代码等），请特别指出。"""

        user_prompt = "请分析这张图片的内容，包括：\n1. 图片的整体描述\n2. 图片中的文字内容（如果有）\n3. 图片中的关键对象"

        messages = self._build_messages(
            image_input,
            system_prompt or default_system,
            user_prompt
        )

        content, metadata = await self._call_vision_api(messages)

        # 解析响应
        result = ImageAnalysisResult(
            description=content,
            confidence=0.85,  # 默认置信度
            metadata={"trace_id": trace_id, **metadata}
        )

        return result

    async def solve_image_question(
        self,
        image_input: ImageInput,
        subject: SubjectType = SubjectType.GENERAL
    ) -> QuestionSolution:
        """
        解答图片中的题目

        Args:
            image_input: 包含题目的图片
            subject: 学科类型

        Returns:
            QuestionSolution: 解答结果
        """
        trace_id = str(uuid.uuid4())
        logger.info(f"[{trace_id}] Solving image question, subject: {subject.value}")

        subject_prompts = {
            SubjectType.MATH: "数学",
            SubjectType.PHYSICS: "物理",
            SubjectType.CHEMISTRY: "化学",
            SubjectType.BIOLOGY: "生物",
            SubjectType.COMPUTER_SCIENCE: "计算机科学",
            SubjectType.GENERAL: "综合"
        }

        subject_name = subject_prompts.get(subject, "综合")

        system_prompt = f"""你是一位专业的{subject_name}教师，擅长解答各类题目。
请仔细分析图片中的题目，并提供详细的解答过程。

要求：
1. 首先准确识别题目内容
2. 分步骤展示解题过程，每一步都要有清晰的说明
3. 解释每一步的思路和原理
4. 给出最终答案
5. 如果有多种解法，展示最优解法"""

        user_prompt = f"""请分析并解答图片中的{subject_name}题目。

请按以下JSON格式输出（确保是有效的JSON）：
{{
    "question_text": "识别出的完整题目内容",
    "solution": "完整的解答过程说明",
    "answer": "最终答案",
    "steps": [
        {{"step": 1, "description": "步骤说明", "work": "具体计算或推导过程"}},
        {{"step": 2, "description": "步骤说明", "work": "具体计算或推导过程"}}
    ],
    "confidence": 0.95
}}"""

        messages = self._build_messages(image_input, system_prompt, user_prompt)
        content, metadata = await self._call_vision_api(messages)

        # 解析JSON响应
        try:
            # 清理可能的markdown代码块
            content_clean = content.strip()
            if content_clean.startswith("```json"):
                content_clean = content_clean[7:]
            if content_clean.startswith("```"):
                content_clean = content_clean[3:]
            if content_clean.endswith("```"):
                content_clean = content_clean[:-3]

            result_json = json.loads(content_clean.strip())

            return QuestionSolution(
                question_text=result_json.get("question_text", "无法识别题目"),
                solution=result_json.get("solution", ""),
                answer=result_json.get("answer", ""),
                steps=result_json.get("steps", []),
                confidence=result_json.get("confidence", 0.8),
                subject=subject
            )
        except json.JSONDecodeError:
            # 降级处理：直接返回原始响应
            logger.warning(f"[{trace_id}] Failed to parse JSON, using raw response")
            return QuestionSolution(
                question_text="题目识别中...",
                solution=content,
                answer="请查看解答过程",
                steps=[],
                confidence=0.6,
                subject=subject
            )

    async def grade_handwritten_answer(
        self,
        image_input: ImageInput,
        standard_answer: str,
        question: str,
        max_score: int = 100
    ) -> HandwritingGradeResult:
        """
        批改手写答案

        Args:
            image_input: 手写答案图片
            standard_answer: 标准答案
            question: 原题目
            max_score: 满分分值

        Returns:
            HandwritingGradeResult: 批改结果
        """
        trace_id = str(uuid.uuid4())
        logger.info(f"[{trace_id}] Grading handwritten answer")

        system_prompt = """你是一位经验丰富的教师，擅长批改学生的手写作业。
请仔细识别图片中的手写内容，并与标准答案进行对比评分。

评分要求：
1. 首先准确识别手写内容
2. 与标准答案进行对比
3. 指出错误的位置和原因
4. 给出合理的分数和详细反馈"""

        user_prompt = f"""请批改图片中的手写答案。

原题目：{question}

标准答案：{standard_answer}

满分：{max_score}分

请按以下JSON格式输出（确保是有效的JSON）：
{{
    "recognized_text": "识别出的手写内容",
    "score": 85,
    "feedback": "详细的批改反馈，包括正确的部分和需要改进的地方",
    "errors": [
        {{"position": "错误位置描述", "error": "错误内容", "correct": "正确答案"}}
    ],
    "is_correct": false
}}"""

        messages = self._build_messages(image_input, system_prompt, user_prompt)
        content, metadata = await self._call_vision_api(messages)

        # 解析JSON响应
        try:
            content_clean = self._clean_json_response(content)
            result_json = json.loads(content_clean)

            return HandwritingGradeResult(
                recognized_text=result_json.get("recognized_text", "无法识别"),
                score=min(result_json.get("score", 0), max_score),
                max_score=max_score,
                feedback=result_json.get("feedback", ""),
                errors=result_json.get("errors", []),
                is_correct=result_json.get("is_correct", False)
            )
        except json.JSONDecodeError:
            logger.warning(f"[{trace_id}] Failed to parse grading JSON")
            return HandwritingGradeResult(
                recognized_text="识别失败",
                score=0,
                max_score=max_score,
                feedback=content,
                errors=[],
                is_correct=False
            )

    async def multimodal_chat(
        self,
        image_input: Optional[ImageInput],
        message: str,
        conversation_history: Optional[List[Dict[str, Any]]] = None,
        system_prompt: Optional[str] = None
    ) -> Tuple[str, Dict[str, Any]]:
        """
        多模态对话（支持图片+文字混合）

        Args:
            image_input: 图片输入（可选）
            message: 用户文字消息
            conversation_history: 对话历史
            system_prompt: 系统提示词

        Returns:
            (回复内容, 元数据)
        """
        trace_id = str(uuid.uuid4())
        logger.info(f"[{trace_id}] Multimodal chat, has_image: {image_input is not None}")

        default_system = """你是一个智能助教，可以理解图片和文字内容。
请根据用户的问题和提供的图片（如果有）给出详细、准确的回答。
如果用户上传了图片，请先描述图片内容，然后回答问题。"""

        messages = [
            {"role": "system", "content": system_prompt or default_system}
        ]

        # 添加对话历史
        if conversation_history:
            for msg in conversation_history[-10:]:  # 最多保留10轮历史
                messages.append({
                    "role": msg.get("role", "user"),
                    "content": msg.get("content", "")
                })

        # 构建当前用户消息
        if image_input:
            user_content = [
                self._build_image_content(image_input),
                {"type": "text", "text": message}
            ]
        else:
            user_content = message

        messages.append({"role": "user", "content": user_content})

        content, metadata = await self._call_vision_api(messages)
        metadata["trace_id"] = trace_id

        return content, metadata

    def _clean_json_response(self, content: str) -> str:
        """清理JSON响应中的markdown代码块"""
        content_clean = content.strip()
        if content_clean.startswith("```json"):
            content_clean = content_clean[7:]
        if content_clean.startswith("```"):
            content_clean = content_clean[3:]
        if content_clean.endswith("```"):
            content_clean = content_clean[:-3]
        return content_clean.strip()

    @staticmethod
    def encode_image_file(file_path: str) -> Tuple[str, ImageType]:
        """
        将图片文件编码为base64

        Args:
            file_path: 图片文件路径

        Returns:
            (base64编码, 图片类型)
        """
        import os

        ext = os.path.splitext(file_path)[1].lower().lstrip('.')
        image_type = ImageType(ext) if ext in [e.value for e in ImageType] else ImageType.PNG

        with open(file_path, "rb") as f:
            image_data = base64.b64encode(f.read()).decode("utf-8")

        return image_data, image_type

    @staticmethod
    def encode_image_bytes(image_bytes: bytes, image_type: ImageType = ImageType.PNG) -> str:
        """
        将图片字节编码为base64

        Args:
            image_bytes: 图片字节数据
            image_type: 图片类型

        Returns:
            base64编码字符串
        """
        return base64.b64encode(image_bytes).decode("utf-8")


# 全局服务实例
_multimodal_service: Optional[MultimodalService] = None


def get_multimodal_service() -> MultimodalService:
    """获取多模态服务单例"""
    global _multimodal_service
    if _multimodal_service is None:
        _multimodal_service = MultimodalService()
    return _multimodal_service
