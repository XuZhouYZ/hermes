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


class VolcengineTTSProvider(BaseProvider):
    """Volcengine (火山引擎) TTS — first fallback for speech synthesis."""

    @property
    def provider_name(self) -> str:
        return "volcengine_tts"

    async def generate_text(self, request: TextRequest) -> TextResult:
        raise NotImplementedError("Volcengine does not support text generation")

    async def generate_image(self, request: ImageRequest) -> ImageResult:
        raise NotImplementedError("Volcengine does not support image generation")

    async def generate_speech(self, request: SpeechRequest) -> SpeechResult:
        return SpeechResult(
            audio_url=f"volcengine://tts/{hash(request.text)}.mp3",
            provider=self.provider_name,
            duration=len(request.text) * 0.3,
            format="mp3",
        )

    async def health_check(self) -> bool:
        return bool(os.getenv("VOLCENGINE_APP_ID") and os.getenv("VOLCENGINE_TOKEN"))