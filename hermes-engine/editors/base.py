from abc import ABC, abstractmethod

from pydantic import BaseModel


class VideoResult(BaseModel):
    url: str
    duration: float = 0.0
    format: str = "mp4"


class BaseEditor(ABC):
    """Abstract interface for video editing engines."""

    @property
    @abstractmethod
    def editor_name(self) -> str:
        ...

    @abstractmethod
    async def compose(
        self,
        script: str,
        assets: list[str],
        voice: str,
        subtitles: dict,
    ) -> VideoResult:
        """Assemble a video from a script, assets, voice profile, and subtitle config.

        Returns a VideoResult with the output URL.
        """
        ...