from pydantic import BaseModel


class TextRequest(BaseModel):
    prompt: str
    max_tokens: int = 1024
    temperature: float = 0.7
    system_prompt: str | None = None


class TextResult(BaseModel):
    content: str
    model: str
    provider: str
    tokens_used: int = 0


class ImageRequest(BaseModel):
    prompt: str
    width: int = 1024
    height: int = 1024
    num_images: int = 1


class ImageResult(BaseModel):
    urls: list[str]
    provider: str
    model: str


class SpeechRequest(BaseModel):
    text: str
    voice: str = "default"
    speed: float = 1.0


class SpeechResult(BaseModel):
    audio_url: str
    provider: str
    duration: float = 0.0
    format: str = "mp3"