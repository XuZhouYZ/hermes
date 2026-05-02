import pytest
from cloud.types import TextRequest
from cloud.providers.deepseek import DeepSeekProvider


@pytest.mark.asyncio
async def test_provider_name():
    provider = DeepSeekProvider()
    assert provider.provider_name == "deepseek"


@pytest.mark.asyncio
async def test_health_check_false_when_no_api_key(monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    provider = DeepSeekProvider()
    assert await provider.health_check() is False


@pytest.mark.asyncio
async def test_health_check_true_when_api_key_set(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-test")
    provider = DeepSeekProvider()
    assert await provider.health_check() is True


@pytest.mark.asyncio
async def test_generate_text_returns_result(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-test")

    class FakeCompletions:
        @staticmethod
        def create(**kwargs):
            class FakeChoice:
                def __init__(self):
                    self.message = type("msg", (), {"content": "DeepSeek reply"})()
            return type("resp", (), {"choices": [FakeChoice()], "usage": type("u", (), {"total_tokens": 18})()})()

    class FakeChat:
        def __init__(self):
            self.completions = FakeCompletions()

    class FakeClient:
        def __init__(self, **kwargs):
            self.chat = FakeChat()

    monkeypatch.setattr("cloud.providers.deepseek.OpenAI", FakeClient)
    provider = DeepSeekProvider()
    result = await provider.generate_text(TextRequest(prompt="hello"))
    assert result.content == "DeepSeek reply"
    assert result.provider == "deepseek"
    assert result.tokens_used == 18