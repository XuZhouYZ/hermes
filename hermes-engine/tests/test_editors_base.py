import pytest
from editors.base import BaseEditor, VideoResult


class StubEditor(BaseEditor):
    @property
    def editor_name(self) -> str:
        return "stub_editor"

    async def compose(self, script, assets, voice, subtitles):
        return VideoResult(url="https://stub.local/video.mp4", duration=60.0)


@pytest.mark.asyncio
async def test_video_result_defaults():
    vr = VideoResult(url="file:///tmp/out.mp4")
    assert vr.format == "mp4"
    assert vr.duration == 0.0


@pytest.mark.asyncio
async def test_stub_editor():
    editor = StubEditor()
    result = await editor.compose("script", [], "voice1", {})
    assert result.url == "https://stub.local/video.mp4"
    assert result.duration == 60.0


@pytest.mark.asyncio
async def test_base_editor_is_abstract():
    with pytest.raises(TypeError):
        BaseEditor()  # type: ignore[abstract]