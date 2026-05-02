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

NVIDIA_NIM_BASE_URL = "https://integrate.api.nvidia.com/v1"
NVIDIA_NIM_TEXT_MODEL = "nvidia/llama-3.3-nemotron-70b"


class NvidiaNIMProvider(BaseProvider):
    """NVIDIA NIM provider using OpenAI-compatible API endpoints."""

    @property
    def provider_name(self) -> str:
        return "nvidia_nim"

    def _get_client(self) -> OpenAI | None:
        key = os.getenv("NVIDIA_NIM_KEY")
        if not key:
            return None
        return OpenAI(base_url=NVIDIA_NIM_BASE_URL, api_key=key)

    async def generate_text(self, request: TextRequest) -> TextResult:
        client = self._get_client()
        if client is None:
            raise RuntimeError("NVIDIA_NIM_KEY not configured")
        messages = []
        if request.system_prompt:
            messages.append({"role": "system", "content": request.system_prompt})
        messages.append({"role": "user", "content": request.prompt})
        resp = client.chat.completions.create(
            model=NVIDIA_NIM_TEXT_MODEL,
            messages=messages,
            max_tokens=request.max_tokens,
            temperature=request.temperature,
        )
        return TextResult(
            content=resp.choices[0].message.content or "",
            model=NVIDIA_NIM_TEXT_MODEL,
            provider=self.provider_name,
            tokens_used=resp.usage.total_tokens if resp.usage else 0,
        )

    async def generate_image(self, request: ImageRequest) -> ImageResult:
        raise NotImplementedError("NVIDIA NIM image generation not yet implemented")

    async def generate_speech(self, request: SpeechRequest) -> SpeechResult:
        raise NotImplementedError("NVIDIA NIM speech generation not yet implemented")

    async def health_check(self) -> bool:
        return self._get_client() is not None