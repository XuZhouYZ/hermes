import asyncio

from swarm.base import BaseAgent
from swarm.prompts import get_prompt
from models.agent import AgentRole
from models.task import Task


class DesignerAgent(BaseAgent):
    def __init__(self):
        super().__init__("设计Agent", AgentRole.DESIGNER, ["image_generation", "cover_design", "visual_assets"])
        self._system_prompt = get_prompt("designer")

    async def execute(self, task: Task) -> dict:
        await self.send_heartbeat(task.id, 0, "分析封面需求")
        await asyncio.sleep(0.05)
        await self.send_heartbeat(task.id, 40, "生成封面草图")
        await asyncio.sleep(0.05)
        await self.send_heartbeat(task.id, 80, "精修封面图")
        await self.send_heartbeat(task.id, 100, "封面完成")
        return {
            "assets": {"cover": "封面图URL占位", "thumbnails": []},
            "system_prompt": self._system_prompt[:80] + "...",
            "message": "设计Agent: 素材清单已准备，后续接入NVIDIA Sana/Flux生成实际素材"
        }