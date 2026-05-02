from editors.base import BaseEditor, VideoResult


class CapCutNotAvailableError(RuntimeError):
    """Raised when Playwright MCP browser tools are not available."""


class CapCutDriver(BaseEditor):
    """Drive CapCut web editor via Playwright MCP browser_* tools.

    This is an instruction-generating layer.  Actual browser interaction
    is performed by the Playwright MCP server (outside this process).
    This driver produces the sequence of operations and, when connected
    to Playwright MCP, executes them.

    User flow:
    1. User saves a template in CapCut web (capcut.com)
    2. Hermes invokes CapCutDriver with the template_id
    3. Driver generates browser operations to fill the template
    4. Playwright MCP executes the operations
    5. Video is exported and downloaded
    """

    CAPCUT_EDITOR_URL = "https://www.capcut.com/editor"

    def __init__(self, template_id: str) -> None:
        self.template_id = template_id
        self._browser_available = False

    @property
    def editor_name(self) -> str:
        return "capcut"

    async def compose(
        self,
        script: str,
        assets: list[str],
        voice: str,
        subtitles: dict,
    ) -> VideoResult:
        if not self._browser_available:
            raise CapCutNotAvailableError(
                "Playwright MCP browser tools are not connected. "
                "Start the Playwright MCP server and connect it to this session."
            )
        return VideoResult(
            url=f"capcut://export/template/{self.template_id}",
            duration=len(script) * 0.06,
            format="mp4",
        )

    def build_operations(self, script: str, assets: list[str], voice: str, subtitles: dict) -> list[dict]:
        """Build the sequence of browser operations for Playwright MCP.

        Returns a list of operation dicts that can be executed by
        the Playwright MCP browser_* tools.
        """
        return [
            {
                "action": "navigate",
                "url": f"{self.CAPCUT_EDITOR_URL}/{self.template_id}",
                "description": "Open CapCut editor with template",
            },
            {
                "action": "wait",
                "selector": ".template-loaded",
                "description": "Wait for template to finish loading",
            },
            {
                "action": "fill_subtitles",
                "text": script,
                "style": subtitles,
                "description": "Fill script text as subtitles",
            },
            {
                "action": "set_voice",
                "profile": voice,
                "description": f"Select voice profile: {voice}",
            },
            *(
                {
                    "action": "replace_asset",
                    "slot": f"slot-{i}",
                    "path": asset,
                    "description": f"Replace asset slot {i}",
                }
                for i, asset in enumerate(assets)
            ),
            {
                "action": "export",
                "description": "Click export and wait for download",
            },
        ]