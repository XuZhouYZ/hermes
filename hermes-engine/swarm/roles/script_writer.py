import asyncio

from swarm.base import BaseAgent
from swarm.prompts import get_prompt
from models.agent import AgentRole
from models.task import Task


class ScriptWriterAgent(BaseAgent):
    def __init__(self):
        super().__init__("文案Agent", AgentRole.SCRIPT_WRITER, ["writing", "editing", "seo"])
        self._system_prompt = get_prompt("script_writer")

    async def execute(self, task: Task) -> dict:
        await self.send_heartbeat(task.id, 0, "开始分析需求")
        await asyncio.sleep(0.05)
        await self.send_heartbeat(task.id, 30, "撰写脚本大纲")
        await asyncio.sleep(0.05)
        await self.send_heartbeat(task.id, 60, "扩充脚本正文")
        await asyncio.sleep(0.05)
        await self.send_heartbeat(task.id, 90, "润色封面文案")
        await self.send_heartbeat(task.id, 100, "脚本完成")
        return {
            "script": f"[AI生成的文案脚本占位] 主题: {task.title}",
            "title": task.title,
            "description": task.description,
            "status": "draft",
            "system_prompt": self._system_prompt[:80] + "...",
            "message": "文案Agent: 脚本草稿已生成，后续接入NVIDIA NIM/DeepSeek实际生成内容"
        }