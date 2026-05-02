import pytest
from cloud.types import (
    ImageRequest,
    ImageResult,
    SpeechRequest,
    SpeechResult,
    TextRequest,
    TextResult,
)
from cloud.base import BaseProvider


class StubProvider(BaseProvider):
    @property
    def provider_name(self) -> str:
        return "stub"

    async def generate_text(self, request: TextRequest) -> TextResult:
        return TextResult(
            content=f"echo: {request.prompt}",
            model="stub-v1",
            provider=self.provider_name,
        )

    async def generate_image(self, request: ImageRequest) -> ImageResult:
        return ImageResult(
            urls=["https://stub.local/img.png"],
            provider=self.provider_name,
            model="stub-img-v1",
        )

    async def generate_speech(self, request: SpeechRequest) -> SpeechResult:
        return SpeechResult(
            audio_url="https://stub.local/audio.mp3",
            provider=self.provider_name,
        )

    async def health_check(self) -> bool:
        return True


@pytest.mark.asyncio
async def test_text_request_defaults():
    req = TextRequest(prompt="hello")
    assert req.max_tokens == 1024
    assert req.temperature == 0.7
    assert req.system_prompt is None


@pytest.mark.asyncio
async def test_image_request_defaults():
    req = ImageRequest(prompt="a cat")
    assert req.width == 1024
    assert req.height == 1024
    assert req.num_images == 1


@pytest.mark.asyncio
async def test_speech_request_defaults():
    req = SpeechRequest(text="hello")
    assert req.voice == "default"
    assert req.speed == 1.0


@pytest.mark.asyncio
async def test_stub_provider_generate_text():
    provider = StubProvider()
    result = await provider.generate_text(TextRequest(prompt="hi"))
    assert result.content == "echo: hi"
    assert result.provider == "stub"
    assert result.model == "stub-v1"


@pytest.mark.asyncio
async def test_stub_provider_health_check():
    provider = StubProvider()
    assert await provider.health_check() is True


@pytest.mark.asyncio
async def test_base_provider_is_abstract():
    with pytest.raises(TypeError):
        BaseProvider()  # type: ignore[abstract]