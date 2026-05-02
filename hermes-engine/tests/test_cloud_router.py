import pytest
from cloud.base import BaseProvider
from cloud.router import ModelRouter
from cloud.types import (
    ImageRequest,
    ImageResult,
    SpeechRequest,
    SpeechResult,
    TextRequest,
    TextResult,
)


class HealthyTextProvider(BaseProvider):
    @property
    def provider_name(self) -> str:
        return "healthy_text"

    async def generate_text(self, request: TextRequest) -> TextResult:
        return TextResult(content="healthy", model="h-1", provider=self.provider_name)

    async def generate_image(self, request: ImageRequest) -> ImageResult:
        raise NotImplementedError

    async def generate_speech(self, request: SpeechRequest) -> SpeechResult:
        raise NotImplementedError

    async def health_check(self) -> bool:
        return True


class UnhealthyTextProvider(BaseProvider):
    @property
    def provider_name(self) -> str:
        return "unhealthy_text"

    async def generate_text(self, request: TextRequest) -> TextResult:
        return TextResult(content="should not reach", model="u-1", provider=self.provider_name)

    async def generate_image(self, request: ImageRequest) -> ImageResult:
        raise NotImplementedError

    async def generate_speech(self, request: SpeechRequest) -> SpeechResult:
        raise NotImplementedError

    async def health_check(self) -> bool:
        return False


class FallbackTextProvider(BaseProvider):
    @property
    def provider_name(self) -> str:
        return "fallback_text"

    async def generate_text(self, request: TextRequest) -> TextResult:
        return TextResult(content="fallback", model="f-1", provider=self.provider_name)

    async def generate_image(self, request: ImageRequest) -> ImageResult:
        raise NotImplementedError

    async def generate_speech(self, request: SpeechRequest) -> SpeechResult:
        raise NotImplementedError

    async def health_check(self) -> bool:
        return True


@pytest.mark.asyncio
async def test_router_uses_first_healthy_text_provider():
    router = ModelRouter()
    router.register_text(HealthyTextProvider())
    result = await router.generate_text(TextRequest(prompt="test"))
    assert result.provider == "healthy_text"
    assert result.content == "healthy"


@pytest.mark.asyncio
async def test_router_skips_unhealthy_falls_back():
    router = ModelRouter()
    router.register_text(UnhealthyTextProvider())
    router.register_text(FallbackTextProvider())
    result = await router.generate_text(TextRequest(prompt="test"))
    assert result.provider == "fallback_text"
    assert result.content == "fallback"


@pytest.mark.asyncio
async def test_router_raises_when_no_provider_available():
    router = ModelRouter()
    router.register_text(UnhealthyTextProvider())
    with pytest.raises(RuntimeError, match="No text provider available"):
        await router.generate_text(TextRequest(prompt="test"))


@pytest.mark.asyncio
async def test_router_empty_providers_raises():
    router = ModelRouter()
    with pytest.raises(RuntimeError, match="No text provider available"):
        await router.generate_text(TextRequest(prompt="test"))


@pytest.mark.asyncio
async def test_provider_counts():
    router = ModelRouter()
    router.register_text(HealthyTextProvider())
    router.register_text(FallbackTextProvider())
    assert router.provider_counts == {
        "text_providers": 2,
        "image_providers": 0,
        "speech_providers": 0,
    }