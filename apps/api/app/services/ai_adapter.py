"""AI 提供商适配器 - 统一多种 LLM 接口"""
import asyncio
from abc import ABC, abstractmethod
from typing import Any, AsyncGenerator

import httpx
from anthropic import Anthropic
from openai import AsyncOpenAI

from app.core.config import settings


class AIProviderAdapter(ABC):
    """AI 提供商适配器基类"""

    def __init__(
        self,
        model: str,
        api_key: str,
        base_url: str | None = None,
    ):
        self.model = model
        self.api_key = api_key
        self.base_url = base_url

    @abstractmethod
    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2000,
        stream: bool = False,
    ) -> str | AsyncGenerator[str, None]:
        """聊天补全"""
        pass

    @abstractmethod
    async def generate_embedding(self, text: str) -> list[float]:
        """生成文本嵌入向量"""
        pass


class OpenAIAdapter(AIProviderAdapter):
    """OpenAI 适配器 (兼容 OpenAI 格式的 API)"""

    def __init__(self, model: str, api_key: str, base_url: str | None = None):
        super().__init__(model, api_key, base_url)
        self.client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url or "https://api.openai.com/v1",
            timeout=60.0,
        )

    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2000,
        stream: bool = False,
    ) -> str | AsyncGenerator[str, None]:
        """聊天补全"""
        if stream:
            stream_response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
            )

            async def generator():
                async for chunk in stream_response:
                    if chunk.choices and chunk.choices[0].delta.content:
                        yield chunk.choices[0].delta.content

            return generator()
        else:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=False,
            )
            return response.choices[0].message.content

    async def generate_embedding(self, text: str) -> list[float]:
        """生成嵌入向量"""
        # 使用 text-embedding-3-small 模型
        response = await self.client.embeddings.create(
            model="text-embedding-3-small",
            input=text,
        )
        return response.data[0].embedding


class AnthropicAdapter(AIProviderAdapter):
    """Anthropic Claude 适配器"""

    def __init__(self, model: str, api_key: str, base_url: str | None = None):
        super().__init__(model, api_key, base_url)
        # Anthropic 不支持自定义 base_url
        self.client = Anthropic(api_key=api_key)

    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2000,
        stream: bool = False,
    ) -> str | AsyncGenerator[str, None]:
        """聊天补全"""
        # 转换消息格式 (Anthropic 需要 system 消息单独处理)
        system_message = ""
        user_messages = []

        for msg in messages:
            if msg["role"] == "system":
                system_message = msg["content"]
            else:
                user_messages.append({"role": msg["role"], "content": msg["content"]})

        # 在线程池中运行同步代码
        loop = asyncio.get_event_loop()

        if stream:
            # 流式响应
            with self.client.messages.stream(
                model=self.model,
                system=system_message,
                messages=user_messages,
                temperature=temperature,
                max_tokens=max_tokens,
            ) as stream:

                async def generator():
                    for text in stream.text_stream:
                        yield text

                return generator()
        else:
            # 非流式响应
            response = await loop.run_in_executor(
                None,
                lambda: self.client.messages.create(
                    model=self.model,
                    system=system_message,
                    messages=user_messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                ),
            )
            return response.content[0].text

    async def generate_embedding(self, text: str) -> list[float]:
        """Anthropic 不提供嵌入 API,抛出错误"""
        raise NotImplementedError("Anthropic does not provide embedding API. Use OpenAI-compatible provider.")


class DeepSeekAdapter(AIProviderAdapter):
    """DeepSeek 适配器 (OpenAI 兼容)"""

    def __init__(self, model: str, api_key: str, base_url: str | None = None):
        base_url = base_url or "https://api.deepseek.com/v1"
        super().__init__(model, api_key, base_url)
        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url)

    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2000,
        stream: bool = False,
    ) -> str | AsyncGenerator[str, None]:
        """聊天补全 (使用 OpenAI 兼容接口)"""
        adapter = OpenAIAdapter(self.model, self.api_key, self.base_url)
        return await adapter.chat_completion(messages, temperature, max_tokens, stream)

    async def generate_embedding(self, text: str) -> list[float]:
        """DeepSeek 不提供嵌入 API"""
        raise NotImplementedError("DeepSeek does not provide embedding API. Use OpenAI-compatible provider.")


def get_ai_adapter(
    provider: str,
    model: str,
    api_key: str,
    base_url: str | None = None,
) -> AIProviderAdapter:
    """根据提供商类型获取适配器"""
    provider_lower = provider.lower()

    if provider_lower == "openai":
        return OpenAIAdapter(model, api_key, base_url)
    elif provider_lower == "anthropic":
        return AnthropicAdapter(model, api_key, base_url)
    elif provider_lower == "deepseek":
        return DeepSeekAdapter(model, api_key, base_url)
    elif provider_lower in ("google", "mistral", "custom"):
        # 这些都是 OpenAI 兼容的 API
        return OpenAIAdapter(model, api_key, base_url)
    else:
        raise ValueError(f"Unsupported AI provider: {provider}")
