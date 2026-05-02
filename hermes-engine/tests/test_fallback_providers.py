import pytest
from cloud.types import TextRequest, ImageRequest, SpeechRequest
from cloud.providers.tongyi import TongyiProvider
from cloud.providers.zhipu import ZhipuProvider
from cloud.providers.volcengine_tts import VolcengineTTSProvider
from cloud.providers.azure_tts import AzureTTSProvider


# --- Tongyi ---

@pytest.mark.asyncio
async def test_tongyi_provider_name():
    assert TongyiProvider().provider_name == "tongyi"


@pytest.mark.asyncio
async def test_tongyi_health_check_no_key(monkeypatch):
    monkeypatch.delenv("TONGYI_API_KEY", raising=False)
    assert await TongyiProvider().health_check() is False


@pytest.mark.asyncio
async def test_tongyi_health_check_with_key(monkeypatch):
    monkeypatch.setenv("TONGYI_API_KEY", "sk-t")
    assert await TongyiProvider().health_check() is True


@pytest.mark.asyncio
async def test_tongyi_generate_text(monkeypatch):
    monkeypatch.setenv("TONGYI_API_KEY", "sk-t")

    class FakeCompletions:
        @staticmethod
        def create(**kwargs):
            class FakeChoice:
                def __init__(self):
                    self.message = type("msg", (), {"content": "通义 reply"})()
            return type("resp", (), {"choices": [FakeChoice()], "usage": type("u", (), {"total_tokens": 10})()})()

    class FakeChat:
        def __init__(self):
            self.completions = FakeCompletions()

    class FakeClient:
        def __init__(self, **kwargs):
            self.chat = FakeChat()

    monkeypatch.setattr("cloud.providers.tongyi.OpenAI", FakeClient)
    result = await TongyiProvider().generate_text(TextRequest(prompt="测试"))
    assert result.content == "通义 reply"
    assert result.provider == "tongyi"


@pytest.mark.asyncio
async def test_tongyi_generate_image_not_implemented():
    with pytest.raises(NotImplementedError):
        await TongyiProvider().generate_image(ImageRequest(prompt="test"))


# --- Zhipu ---

@pytest.mark.asyncio
async def test_zhipu_provider_name():
    assert ZhipuProvider().provider_name == "zhipu"


@pytest.mark.asyncio
async def test_zhipu_health_check_no_key(monkeypatch):
    monkeypatch.delenv("ZHIPU_API_KEY", raising=False)
    assert await ZhipuProvider().health_check() is False


@pytest.mark.asyncio
async def test_zhipu_generate_text(monkeypatch):
    monkeypatch.setenv("ZHIPU_API_KEY", "sk-z")

    class FakeCompletions:
        @staticmethod
        def create(**kwargs):
            class FakeChoice:
                def __init__(self):
                    self.message = type("msg", (), {"content": "智谱 reply"})()
            return type("resp", (), {"choices": [FakeChoice()], "usage": type("u", (), {"total_tokens": 5})()})()

    class FakeChat:
        def __init__(self):
            self.completions = FakeCompletions()

    class FakeClient:
        def __init__(self, **kwargs):
            self.chat = FakeChat()

    monkeypatch.setattr("cloud.providers.zhipu.OpenAI", FakeClient)
    result = await ZhipuProvider().generate_text(TextRequest(prompt="你好"))
    assert result.content == "智谱 reply"


# --- Volcengine TTS ---

@pytest.mark.asyncio
async def test_volcengine_tts_provider_name():
    assert VolcengineTTSProvider().provider_name == "volcengine_tts"


@pytest.mark.asyncio
async def test_volcengine_tts_health_check_no_creds(monkeypatch):
    monkeypatch.delenv("VOLCENGINE_APP_ID", raising=False)
    monkeypatch.delenv("VOLCENGINE_TOKEN", raising=False)
    assert await VolcengineTTSProvider().health_check() is False


@pytest.mark.asyncio
async def test_volcengine_tts_health_check_with_creds(monkeypatch):
    monkeypatch.setenv("VOLCENGINE_APP_ID", "app1")
    monkeypatch.setenv("VOLCENGINE_TOKEN", "tok1")
    assert await VolcengineTTSProvider().health_check() is True


@pytest.mark.asyncio
async def test_volcengine_tts_generate_speech_placeholder():
    result = await VolcengineTTSProvider().generate_speech(SpeechRequest(text="你好世界"))
    assert result.provider == "volcengine_tts"
    assert result.format == "mp3"


# --- Azure TTS ---

@pytest.mark.asyncio
async def test_azure_tts_provider_name():
    assert AzureTTSProvider().provider_name == "azure_tts"


@pytest.mark.asyncio
async def test_azure_tts_health_check_no_key(monkeypatch):
    monkeypatch.delenv("AZURE_TTS_KEY", raising=False)
    monkeypatch.delenv("AZURE_TTS_REGION", raising=False)
    assert await AzureTTSProvider().health_check() is False


@pytest.mark.asyncio
async def test_azure_tts_health_check_with_key(monkeypatch):
    monkeypatch.setenv("AZURE_TTS_KEY", "k1")
    monkeypatch.setenv("AZURE_TTS_REGION", "eastus")
    assert await AzureTTSProvider().health_check() is True


@pytest.mark.asyncio
async def test_azure_tts_generate_speech_placeholder():
    result = await AzureTTSProvider().generate_speech(SpeechRequest(text="hello"))
    assert result.provider == "azure_tts"