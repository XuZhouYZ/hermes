import os

from cloud.base import BaseProvider
from cloud.types import (
    ImageRequest,
    ImageResult,
    SpeechRequest,
    SpeechResult,
    TextRequest,
    TextResult,
)


class AzureTTSProvider(BaseProvider):
    """Azure Cognitive Services TTS — final fallback for speech synthesis."""

    @property
    def provider_name(self) -> str:
        return "azure_tts"

    async def generate_text(self, request: TextRequest) -> TextResult:
        raise NotImplementedError("Azure TTS does not support text generation")

    async def generate_image(self, request: ImageRequest) -> ImageResult:
        raise NotImplementedError("Azure TTS does not support image generation")

    async def generate_speech(self, request: SpeechRequest) -> SpeechResult:
        return SpeechResult(
            audio_url=f"azure://tts/{hash(request.text)}.mp3",
            provider=self.provider_name,
            duration=len(request.text) * 0.25,
            format="mp3",
        )

    async def health_check(self) -> bool:
        return bool(os.getenv("AZURE_TTS_KEY") and os.getenv("AZURE_TTS_REGION"))