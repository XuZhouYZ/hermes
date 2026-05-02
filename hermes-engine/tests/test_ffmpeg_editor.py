import pytest
from editors.ffmpeg_editor import FFmpegEditor


@pytest.mark.asyncio
async def test_editor_name():
    editor = FFmpegEditor()
    assert editor.editor_name == "ffmpeg"


@pytest.mark.asyncio
async def test_compose_returns_video_result():
    editor = FFmpegEditor()
    result = await editor.compose(
        script="测试脚本",
        assets=["/tmp/img1.png", "/tmp/bgm.mp3"],
        voice="default_female",
        subtitles={"font": "Arial", "size": 24, "position": "bottom"},
    )
    assert result.format == "mp4"
    assert result.url.startswith("file://")


@pytest.mark.asyncio
async def test_compose_with_empty_assets():
    editor = FFmpegEditor()
    result = await editor.compose("script", [], "voice1", {})
    assert result.format == "mp4"
    assert result.duration > 0


@pytest.mark.asyncio
async def test_compose_different_voice_profiles():
    editor = FFmpegEditor()
    r1 = await editor.compose("s", ["/tmp/a.png"], "male_deep", {})
    r2 = await editor.compose("s", ["/tmp/a.png"], "female_soft", {})
    assert r1.url != r2.url