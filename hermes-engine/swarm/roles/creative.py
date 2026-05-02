import asyncio

from swarm.base import BaseAgent
from swarm.prompts import get_prompt
from models.agent import AgentRole
from models.task import Task


class CreativeAgent(BaseAgent):
    def __init__(self):
        super().__init__("创意Agent", AgentRole.CREATIVE, ["brainstorming", "storyboarding", "trend_analysis"])
        self._system_prompt = get_prompt("creative")

    async def execute(self, task: Task) -> dict:
        await self.send_heartbeat(task.id, 0, "分析主题找切入角度")
        await asyncio.sleep(0.05)
        await self.send_heartbeat(task.id, 40, "构思差异化创意方向")
        await asyncio.sleep(0.05)
        await self.send_heartbeat(task.id, 80, "输出分镜设想")
        await self.send_heartbeat(task.id, 100, "创意完成")
        return {
            "concept": "视频创意方案",
            "storyboard": [f"分镜1: 引入 {task.title}", "分镜2: 核心内容", "分镜3: 总结"],
            "style": "科技感/数据可视化风格",
            "system_prompt": self._system_prompt[:80] + "...",
            "message": "创意Agent: 分镜构思完成，后续接入AI模型生成详细分镜图"
        }