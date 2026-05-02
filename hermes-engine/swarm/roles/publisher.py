import asyncio

from swarm.base import BaseAgent
from swarm.prompts import get_prompt
from models.agent import AgentRole
from models.task import Task


class PublisherAgent(BaseAgent):
    def __init__(self):
        super().__init__("发布Agent", AgentRole.PUBLISHER, ["multi_platform", "scheduling", "account_management"])
        self._system_prompt = get_prompt("publisher")

    async def execute(self, task: Task) -> dict:
        await self.send_heartbeat(task.id, 0, "准备发布清单")
        await asyncio.sleep(0.05)
        await self.send_heartbeat(task.id, 30, "上传视频到各平台")
        await asyncio.sleep(0.05)
        await self.send_heartbeat(task.id, 70, "设置标题和标签")
        await asyncio.sleep(0.05)
        await self.send_heartbeat(task.id, 100, "发布完成")
        return {
            "platforms": [
                {"name": "B站", "status": "ready", "account": "默认账号"},
                {"name": "抖音", "status": "ready", "account": "默认账号"},
                {"name": "YouTube", "status": "ready", "account": "默认账号"},
                {"name": "微信公众号", "status": "ready", "account": "默认账号"},
                {"name": "今日头条", "status": "ready", "account": "默认账号"},
                {"name": "快手", "status": "ready", "account": "默认账号"},
                {"name": "西瓜视频", "status": "ready", "account": "默认账号"},
            ],
            "schedule": "立即发布",
            "system_prompt": self._system_prompt[:80] + "...",
            "message": "发布Agent: 发布清单已准备，后续子系统6实现实际平台API对接"
        }