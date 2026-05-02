from abc import ABC, abstractmethod

from cloud.types import (
    ImageRequest,
    ImageResult,
    SpeechRequest,
    SpeechResult,
    TextRequest,
    TextResult,
)


class BaseProvider(ABC):
    """Abstract interface for any cloud AI provider."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Human-readable provider identifier (e.g. 'nvidia_nim', 'deepseek')."""
        ...

    @abstractmethod
    async def generate_text(self, request: TextRequest) -> TextResult:
        ...

    @abstractmethod
    async def generate_image(self, request: ImageRequest) -> ImageResult:
        ...

    @abstractmethod
    async def generate_speech(self, request: SpeechRequest) -> SpeechResult:
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """Return True if the provider API is reachable and authenticated."""
        ...