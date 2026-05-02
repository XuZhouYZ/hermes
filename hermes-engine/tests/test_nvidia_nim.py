import pytest
from cloud.types import TextRequest, ImageRequest, SpeechRequest
from cloud.providers.nvidia_nim import NvidiaNIMProvider


@pytest.mark.asyncio
async def test_provider_name():
    provider = NvidiaNIMProvider()
    assert provider.provider_name == "nvidia_nim"


@pytest.mark.asyncio
async def test_health_check_false_when_no_api_key(monkeypatch):
    monkeypatch.delenv("NVIDIA_NIM_KEY", raising=False)
    provider = NvidiaNIMProvider()
    assert await provider.health_check() is False


@pytest.mark.asyncio
async def test_health_check_true_when_api_key_set(monkeypatch):
    monkeypatch.setenv("NVIDIA_NIM_KEY", "nv-test-key")
    provider = NvidiaNIMProvider()
    assert await provider.health_check() is True


@pytest.mark.asyncio
async def test_generate_text_returns_text_result(monkeypatch):
    monkeypatch.setenv("NVIDIA_NIM_KEY", "nv-test-key")

    class FakeCompletions:
        @staticmethod
        def create(**kwargs):
            class FakeChoice:
                def __init__(self):
                    self.message = type("msg", (), {"content": "NIM says hello"})()
            return type("resp", (), {"choices": [FakeChoice()], "usage": type("u", (), {"total_tokens": 42})()})()

    class FakeChat:
        def __init__(self):
            self.completions = FakeCompletions()

    class FakeClient:
        def __init__(self, **kwargs):
            self.chat = FakeChat()

    monkeypatch.setattr("cloud.providers.nvidia_nim.OpenAI", FakeClient)
    provider = NvidiaNIMProvider()
    result = await provider.generate_text(TextRequest(prompt="hi"))
    assert result.content == "NIM says hello"
    assert result.provider == "nvidia_nim"
    assert result.tokens_used == 42


@pytest.mark.asyncio
async def test_generate_image_not_implemented():
    provider = NvidiaNIMProvider()
    with pytest.raises(NotImplementedError):
        await provider.generate_image(ImageRequest(prompt="a cat"))


@pytest.mark.asyncio
async def test_generate_speech_not_implemented():
    provider = NvidiaNIMProvider()
    with pytest.raises(NotImplementedError):
        await provider.generate_speech(SpeechRequest(text="hello"))