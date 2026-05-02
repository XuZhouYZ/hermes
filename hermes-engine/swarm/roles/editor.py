import asyncio

from swarm.base import BaseAgent
from swarm.prompts import get_prompt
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
        self._system_prompt = get_prompt("editor")

    async def execute(self, task: Task) -> dict:
        await self.send_heartbeat(task.id, 0, "加载素材和脚本")
        await asyncio.sleep(0.05)

        payload = task.payload
        edit_mode = payload.get("edit_mode", "cloud")
        assets = payload.get("assets", [])
        voice = payload.get("voice", "default_female")
        subtitles = payload.get("subtitles", {"font": "Arial", "size": 24, "position": "bottom"})

        await self.send_heartbeat(task.id, 25, f"准备剪辑 ({edit_mode} 模式)")
        await asyncio.sleep(0.05)

        if edit_mode == "capcut":
            result = await self._execute_capcut(task, payload, assets, voice, subtitles)
        else:
            result = await self._execute_cloud(task, assets, voice, subtitles)

        await self.send_heartbeat(task.id, 100, "剪辑完成")
        return result

    async def _execute_cloud(self, task: Task, assets: list, voice: str, subtitles: dict) -> dict:
        await self.send_heartbeat(task.id, 50, "执行FFmpeg合成")
        result = await self._ffmpeg.compose(
            script=task.title,
            assets=assets,
            voice=voice,
            subtitles=subtitles,
        )
        await self.send_heartbeat(task.id, 80, "渲染输出")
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
            await self.send_heartbeat(task.id, 50, "连接CapCut MCP")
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
                "system_prompt": self._system_prompt[:80] + "...",
                "message": "Playwright MCP not connected — falling back to operation sequence",
                "operations": driver.build_operations(
                    script=task.title,
                    assets=assets,
                    voice=voice,
                    subtitles=subtitles,
                ),
            }