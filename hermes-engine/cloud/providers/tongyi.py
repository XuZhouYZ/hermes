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

TONGYI_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
TONGYI_MODEL = "qwen-plus"


class TongyiProvider(BaseProvider):
    """Alibaba Tongyi (通义千问) — third-tier fallback for text generation."""

    @property
    def provider_name(self) -> str:
        return "tongyi"

    def _get_client(self) -> OpenAI | None:
        key = os.getenv("TONGYI_API_KEY")
        if not key:
            return None
        return OpenAI(base_url=TONGYI_BASE_URL, api_key=key)

    async def generate_text(self, request: TextRequest) -> TextResult:
        client = self._get_client()
        if client is None:
            raise RuntimeError("TONGYI_API_KEY not configured")
        messages = []
        if request.system_prompt:
            messages.append({"role": "system", "content": request.system_prompt})
        messages.append({"role": "user", "content": request.prompt})
        resp = client.chat.completions.create(
            model=TONGYI_MODEL,
            messages=messages,
            max_tokens=request.max_tokens,
            temperature=request.temperature,
        )
        return TextResult(
            content=resp.choices[0].message.content or "",
            model=TONGYI_MODEL,
            provider=self.provider_name,
            tokens_used=resp.usage.total_tokens if resp.usage else 0,
        )

    async def generate_image(self, request: ImageRequest) -> ImageResult:
        raise NotImplementedError("Tongyi image generation not yet implemented")

    async def generate_speech(self, request: SpeechRequest) -> SpeechResult:
        raise NotImplementedError("Tongyi speech generation not yet implemented")

    async def health_check(self) -> bool:
        return self._get_client() is not None