import logging

from cloud.base import BaseProvider
from cloud.types import (
    ImageRequest,
    ImageResult,
    SpeechRequest,
    SpeechResult,
    TextRequest,
    TextResult,
)

logger = logging.getLogger(__name__)


class ModelRouter:
    """Unified entry point for all cloud AI model calls.

    Register providers per model type, each in priority order.  On each
    call the router walks the chain and delegates to the first healthy
    provider.
    """

    def __init__(self) -> None:
        self._text_providers: list[BaseProvider] = []
        self._image_providers: list[BaseProvider] = []
        self._speech_providers: list[BaseProvider] = []

    # -- registration --------------------------------------------------

    def register_text(self, provider: BaseProvider) -> None:
        self._text_providers.append(provider)

    def register_image(self, provider: BaseProvider) -> None:
        self._image_providers.append(provider)

    def register_speech(self, provider: BaseProvider) -> None:
        self._speech_providers.append(provider)

    # -- introspection -------------------------------------------------

    @property
    def provider_counts(self) -> dict[str, int]:
        return {
            "text_providers": len(self._text_providers),
            "image_providers": len(self._image_providers),
            "speech_providers": len(self._speech_providers),
        }

    # -- dispatch ------------------------------------------------------

    async def generate_text(self, request: TextRequest) -> TextResult:
        for p in self._text_providers:
            if await p.health_check():
                logger.info("ModelRouter: text -> %s", p.provider_name)
                return await p.generate_text(request)
        raise RuntimeError("No text provider available")

    async def generate_image(self, request: ImageRequest) -> ImageResult:
        for p in self._image_providers:
            if await p.health_check():
                logger.info("ModelRouter: image -> %s", p.provider_name)
                return await p.generate_image(request)
        raise RuntimeError("No image provider available")

    async def generate_speech(self, request: SpeechRequest) -> SpeechResult:
        for p in self._speech_providers:
            if await p.health_check():
                logger.info("ModelRouter: speech -> %s", p.provider_name)
                return await p.generate_speech(request)
        raise RuntimeError("No speech provider available")