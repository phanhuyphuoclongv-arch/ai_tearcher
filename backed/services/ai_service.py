import time
import uuid
from typing import Optional, List, Union, Any
import httpx
from config import settings
# 简化版：暂时注释掉RAG相关功能
# from services.vector_store import vector_store_service


def normalize_llm_output(output: Union[str, dict, list, Any]) -> str:
    """
    Normalize LLM output to pure string.
    Handles cases where AI service returns dict/list instead of string.

    Args:
        output: Raw output from LLM (could be str, dict, list, etc.)

    Returns:
        str: Normalized string content
    """
    # If already a string, return as-is
    if isinstance(output, str):
        return output

    # If it's a dict with 'content' key (message format)
    if isinstance(output, dict):
        if 'content' in output:
            return str(output['content'])
        # If it's a dict with 'role' and 'content' (OpenAI message format)
        if 'role' in output and 'content' in output:
            return str(output['content'])
        # Otherwise, convert entire dict to string
        return str(output)

    # If it's a list, try to extract content from first item
    if isinstance(output, list) and len(output) > 0:
        return normalize_llm_output(output[0])

    # Fallback: convert to string
    return str(output)


class AIService:
    """AI对话服务(简化版)"""
    
    def __init__(self):
        # 使用httpx替代openai库
        self.api_key = settings.OPENAI_API_KEY
        self.base_url = settings.OPENAI_BASE_URL
        self.model_name = settings.MODEL_NAME
        
        # 打印配置信息（启动时）
        print("="*50)
        print("[AI服务初始化]")
        print(f"API Key: {self.api_key[:10]}...{self.api_key[-4:] if self.api_key else 'None'}")
        print(f"Base URL: {self.base_url}")
        print(f"Model: {self.model_name}")
        print("="*50)
    
    def chat(
        self, 
        question: str, 
        context: Optional[str] = None,
        system_prompt: Optional[str] = None
    ) -> tuple[str, int]:
        """
        AI对话（同步封装）
        返回: (回答, 使用的token数)
        """
        if not self.api_key:
            return "AI服务未配置，请在.env中设置OPENAI_API_KEY", 0
        
        messages = []
        
        # 系统提示词
        if system_prompt is None:
            system_prompt = """你是一位专业的AI助教,你的职责是帮助学生学习和理解课程内容。
请遵循以下原则:
1. 耐心、友好地回答学生的问题
2. 提供清晰、准确的解释
3. 适当举例帮助理解
4. 鼓励学生独立思考
5. 如果问题涉及课程资料,请基于提供的上下文回答
"""
        
        messages.append({"role": "system", "content": system_prompt})

        # 添加上下文(RAG检索结果)
        if context:
            user_message = f"""参考资料:
{context}

学生问题: {question}

请基于上述参考资料回答学生的问题。如果参考资料中没有相关信息,请根据你的知识回答。"""
            messages.append({"role": "user", "content": user_message})
        else:
            messages.append({"role": "user", "content": question})

        # 同步调用API（使用httpx同步客户端）
        try:
            import httpx
            with httpx.Client(timeout=30.0) as client:
                response = client.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.model_name,
                        "messages": messages,
                        "temperature": 0.7,
                        "max_tokens": 1000
                    }
                )

                if response.status_code == 200:
                    data = response.json()
                    answer = data["choices"][0]["message"]["content"]
                    tokens_used = data.get("usage", {}).get("total_tokens", 0)
                    return answer, tokens_used
                else:
                    return f"API调用失败: {response.status_code}", 0
        except Exception as e:
            print(f"AI调用失败: {e}")
            return f"对不起,我现在遇到了一些技术问题。", 0
    
    async def chat_async(
        self, 
        question: str, 
        context: Optional[str] = None,
        system_prompt: Optional[str] = None
    ) -> tuple[str, int]:
        """
        AI对话（异步版本）
        返回: (回答, 使用的token数)
        """
        if not self.api_key:
            return "AI服务未配置，请在.env中设置OPENAI_API_KEY", 0
        
        messages = []
        
        # 系统提示词
        if system_prompt is None:
            system_prompt = """你是一位专业的AI助教,你的职责是帮助学生学习和理解课程内容。
请遵循以下原则:
1. 耐心、友好地回答学生的问题
2. 提供清晰、准确的解释
3. 适当举例帮助理解
4. 鼓励学生独立思考
5. 如果问题涉及课程资料,请基于提供的上下文回答
"""
        
        messages.append({"role": "system", "content": system_prompt})
        
        # 添加上下文(RAG检索结果)
        if context:
            user_message = f"""参考资料:
{context}

学生问题: {question}

请基于上述参考资料回答学生的问题。如果参考资料中没有相关信息,请根据你的知识回答。"""
            messages.append({"role": "user", "content": user_message})
        else:
            messages.append({"role": "user", "content": question})
        
        # 调用AI模型
        try:
            return await self._async_chat(messages)
        except Exception as e:
            # 如果API调用失败,返回模拟回答
            print(f"AI调用失败: {e}")
            return f"对不起,我现在遇到了一些技术问题。你的问题是: {question}\n\n请稍后再试。", 0
        """异步调用AI"""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                print(f"[AI调用] URL: {self.base_url}/chat/completions")
                print(f"[AI调用] Model: {self.model_name}")
                print(f"[AI调用] Messages: {messages}")
                
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.model_name,
                        "messages": messages,
                        "temperature": 0.7,
                        "max_tokens": 1000
                    }
                )
                
                print(f"[AI调用] Status: {response.status_code}")
                print(f"[AI调用] Response: {response.text[:200]}...")
                
                if response.status_code == 200:
                    data = response.json()
                    answer = data["choices"][0]["message"]["content"]
                    tokens_used = data.get("usage", {}).get("total_tokens", 0)
                    return answer, tokens_used
                else:
                    error_msg = f"API调用失败: {response.status_code} - {response.text}"
                    print(f"[AI错误] {error_msg}")
                    raise Exception(error_msg)
        except Exception as e:
            print(f"[AI异常] {type(e).__name__}: {str(e)}")
            raise
    
    async def _async_chat(self, messages: List[dict]) -> tuple[str, int]:
        """异步调用AI API"""
        async with httpx.AsyncClient(timeout=30.0) as client:
            print(f"[AI调用] URL: {self.base_url}/chat/completions")
            print(f"[AI调用] Model: {self.model_name}")
            print(f"[AI调用] Messages: {messages}")
            
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": self.model_name,
                    "messages": messages,
                    "temperature": 0.7,
                    "max_tokens": 1000
                }
            )
            
            print(f"[AI调用] Status: {response.status_code}")
            print(f"[AI调用] Response: {response.text[:200]}...")
            
            if response.status_code == 200:
                data = response.json()
                answer = data["choices"][0]["message"]["content"]
                tokens_used = data.get("usage", {}).get("total_tokens", 0)
                return answer, tokens_used
            else:
                error_msg = f"API调用失败: {response.status_code} - {response.text}"
                print(f"[AI错误] {error_msg}")
                raise Exception(error_msg)
    
    async def chat_with_rag_async(
        self, 
        question: str,
        collection_name: str = "default",
        k: int = 3
    ) -> tuple[str, List[dict], int]:
        """
        带RAG的对话(异步版本)
        返回: (回答, 引用文档列表, token数)
        """
        # 简化版：直接调用普通对话
        answer, tokens_used = await self.chat_async(question)
        return answer, [], tokens_used


# 全局实例
ai_service = AIService()
