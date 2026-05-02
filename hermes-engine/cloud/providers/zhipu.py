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

ZHIPU_BASE_URL = "https://open.bigmodel.cn/api/paas/v4"
ZHIPU_MODEL = "glm-4-flash"


class ZhipuProvider(BaseProvider):
    """ZhipuAI (智谱GLM) — third-tier fallback for text generation."""

    @property
    def provider_name(self) -> str:
        return "zhipu"

    def _get_client(self) -> OpenAI | None:
        key = os.getenv("ZHIPU_API_KEY")
        if not key:
            return None
        return OpenAI(base_url=ZHIPU_BASE_URL, api_key=key)

    async def generate_text(self, request: TextRequest) -> TextResult:
        client = self._get_client()
        if client is None:
            raise RuntimeError("ZHIPU_API_KEY not configured")
        messages = []
        if request.system_prompt:
            messages.append({"role": "system", "content": request.system_prompt})
        messages.append({"role": "user", "content": request.prompt})
        resp = client.chat.completions.create(
            model=ZHIPU_MODEL,
            messages=messages,
            max_tokens=request.max_tokens,
            temperature=request.temperature,
        )
        return TextResult(
            content=resp.choices[0].message.content or "",
            model=ZHIPU_MODEL,
            provider=self.provider_name,
            tokens_used=resp.usage.total_tokens if resp.usage else 0,
        )

    async def generate_image(self, request: ImageRequest) -> ImageResult:
        raise NotImplementedError("Zhipu image generation not yet implemented")

    async def generate_speech(self, request: SpeechRequest) -> SpeechResult:
        raise NotImplementedError("Zhipu speech generation not yet implemented")

    async def health_check(self) -> bool:
        return self._get_client() is not None