from swarm.base import BaseAgent
from models.agent import AgentRole
from models.task import Task
from editors.ffmpeg_editor import FFmpegEditor
from editors.capcut_driver import CapCutDriver, CapCutNotAvailableError


class EditorAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            "剪辑Agent",
            AgentRole.EDITOR,
            ["video_compositing", "transitions", "subtitles", "color_grading", "dual_track"],
        )
        self._ffmpeg = FFmpegEditor()

    async def execute(self, task: Task) -> dict:
        payload = task.payload
        edit_mode = payload.get("edit_mode", "cloud")
        assets = payload.get("assets", [])
        voice = payload.get("voice", "default_female")
        subtitles = payload.get("subtitles", {"font": "Arial", "size": 24, "position": "bottom"})

        if edit_mode == "capcut":
            return await self._execute_capcut(task, payload, assets, voice, subtitles)
        return await self._execute_cloud(task, assets, voice, subtitles)

    async def _execute_cloud(self, task: Task, assets: list, voice: str, subtitles: dict) -> dict:
        result = await self._ffmpeg.compose(
            script=task.title,
            assets=assets,
            voice=voice,
            subtitles=subtitles,
        )
        return {
            "editor": "ffmpeg",
            "edit_mode": "cloud",
            "output_url": result.url,
            "duration": result.duration,
            "format": result.format,
        }

    async def _execute_capcut(self, task: Task, payload: dict, assets: list, voice: str, subtitles: dict) -> dict:
        template_id = payload.get("template_id", "")
        driver = CapCutDriver(template_id=template_id)
        try:
            result = await driver.compose(
                script=task.title,
                assets=assets,
                voice=voice,
                subtitles=subtitles,
            )
            return {
                "editor": "capcut",
                "edit_mode": "capcut",
                "template_id": template_id,
                "output_url": result.url,
                "duration": result.duration,
                "format": result.format,
            }
        except CapCutNotAvailableError:
            return {
                "editor": "capcut",
                "edit_mode": "capcut",
                "template_id": template_id,
                "status": "unavailable",
                "message": "Playwright MCP not connected — falling back to operation sequence",
                "operations": driver.build_operations(
                    script=task.title,
                    assets=assets,
                    voice=voice,
                    subtitles=subtitles,
                ),
            }