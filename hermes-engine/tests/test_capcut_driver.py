import pytest
from editors.capcut_driver import CapCutDriver, CapCutNotAvailableError


@pytest.mark.asyncio
async def test_editor_name():
    driver = CapCutDriver(template_id="tmpl-001")
    assert driver.editor_name == "capcut"


@pytest.mark.asyncio
async def test_template_id_stored():
    driver = CapCutDriver(template_id="my-template-42")
    assert driver.template_id == "my-template-42"


@pytest.mark.asyncio
async def test_compose_no_browser_available():
    driver = CapCutDriver(template_id="tmpl-001")
    with pytest.raises(CapCutNotAvailableError, match="Playwright MCP"):
        await driver.compose("script", ["asset1.png"], "voice1", {})


@pytest.mark.asyncio
async def test_build_operations_sequence():
    driver = CapCutDriver(template_id="tmpl-001")
    ops = driver.build_operations(
        script="测试脚本内容",
        assets=["/tmp/img1.png", "/tmp/bgm.mp3"],
        voice="female_narrator",
        subtitles={"font": "Arial", "size": 24},
    )
    assert isinstance(ops, list)
    assert len(ops) >= 4
    assert any("capcut.com" in str(op) for op in ops)
    assert any("tmpl-001" in str(op) for op in ops)