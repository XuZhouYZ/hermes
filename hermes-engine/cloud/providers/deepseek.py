import os

from openai import OpenAI

from cloud.base import BaseProvider
from cloud.types import (
    ImageRequest,
    ImageResult,
    SpeechRequest,
    SpeechResult,
    TextRequest,
    TextResult,
)

DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
DEEPSEEK_MODEL = "deepseek-chat"


class DeepSeekProvider(BaseProvider):
    """DeepSeek API as fallback text-generation provider."""

    @property
    def provider_name(self) -> str:
        return "deepseek"

    def _get_client(self) -> OpenAI | None:
        key = os.getenv("DEEPSEEK_API_KEY")
        if not key:
            return None
        return OpenAI(base_url=DEEPSEEK_BASE_URL, api_key=key)

    async def generate_text(self, request: TextRequest) -> TextResult:
        client = self._get_client()
        if client is None:
            raise RuntimeError("DEEPSEEK_API_KEY not configured")
        messages = []
        if request.system_prompt:
            messages.append({"role": "system", "content": request.system_prompt})
        messages.append({"role": "user", "content": request.prompt})
        resp = client.chat.completions.create(
            model=DEEPSEEK_MODEL,
            messages=messages,
            max_tokens=request.max_tokens,
            temperature=request.temperature,
        )
        return TextResult(
            content=resp.choices[0].message.content or "",
            model=DEEPSEEK_MODEL,
            provider=self.provider_name,
            tokens_used=resp.usage.total_tokens if resp.usage else 0,
        )

    async def generate_image(self, request: ImageRequest) -> ImageResult:
        raise NotImplementedError("DeepSeek does not support image generation")

    async def generate_speech(self, request: SpeechRequest) -> SpeechResult:
        raise NotImplementedError("DeepSeek does not support speech generation")

    async def health_check(self) -> bool:
        return self._get_client() is not None