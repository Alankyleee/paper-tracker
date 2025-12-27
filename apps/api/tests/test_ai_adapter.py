"""AI 适配器测试"""
import pytest
from unittest.mock import Mock, patch, AsyncMock

from app.services.ai_adapter import OpenAIAdapter, get_ai_adapter


class TestAIAdapter:
    """AI 适配器测试"""

    def test_openai_adapter_init(self):
        """测试 OpenAI 适配器初始化"""
        adapter = OpenAIAdapter(
            model="gpt-4",
            api_key="sk-test",
            base_url="https://api.openai.com/v1"
        )
        assert adapter.model == "gpt-4"
        assert adapter.api_key == "sk-test"
        assert adapter.base_url == "https://api.openai.com/v1"

    def test_get_ai_adapter_openai(self):
        """测试获取 OpenAI 适配器"""
        adapter = get_ai_adapter("openai", "gpt-4", "sk-test")
        assert isinstance(adapter, OpenAIAdapter)

    def test_get_ai_adapter_unsupported(self):
        """测试不支持的提供商"""
        with pytest.raises(ValueError, match="Unsupported AI provider"):
            get_ai_adapter("unsupported", "model", "key")

    @pytest.mark.asyncio
    async def test_openai_chat_completion_non_stream(self):
        """测试 OpenAI 非流式聊天"""
        adapter = OpenAIAdapter(model="gpt-4", api_key="sk-test")

        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "Test response"

        with patch.object(adapter.client.chat.completions, "create", new=AsyncMock(return_value=mock_response)):
            messages = [{"role": "user", "content": "Hello"}]
            response = await adapter.chat_completion(messages, stream=False)

            assert response == "Test response"

    @pytest.mark.asyncio
    async def test_openai_generate_embedding(self):
        """测试生成嵌入向量"""
        adapter = OpenAIAdapter(model="gpt-4", api_key="sk-test")

        mock_response = Mock()
        mock_response.data = [Mock()]
        mock_response.data[0].embedding = [0.1, 0.2, 0.3]

        with patch.object(adapter.client, "embeddings", new=AsyncMock(return_value=mock_response)):
            embedding = await adapter.generate_embedding("test text")

            assert embedding == [0.1, 0.2, 0.3]
