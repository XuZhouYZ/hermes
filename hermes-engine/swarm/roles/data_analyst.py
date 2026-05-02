import asyncio

from swarm.base import BaseAgent
from swarm.prompts import get_prompt
from models.agent import AgentRole
from models.task import Task


class DataAnalystAgent(BaseAgent):
    def __init__(self):
        super().__init__("数据分析Agent", AgentRole.DATA_ANALYST, ["metrics", "nlp", "recommendations", "reporting"])
        self._system_prompt = get_prompt("data_analyst")

    async def execute(self, task: Task) -> dict:
        await self.send_heartbeat(task.id, 0, "拉取各平台数据")
        await asyncio.sleep(0.05)
        await self.send_heartbeat(task.id, 30, "分析完播率和互动数据")
        await asyncio.sleep(0.05)
        await self.send_heartbeat(task.id, 60, "对标竞品分析")
        await asyncio.sleep(0.05)
        await self.send_heartbeat(task.id, 90, "输出优化建议")
        await self.send_heartbeat(task.id, 100, "复盘完成")
        return {
            "analysis": {
                "metrics": {"播放量": "待回收", "点赞": "待回收", "评论": "待回收"},
                "sentiment": "待分析",
                "recommendation": "数据尚未回收，建议发布时间18:00-20:00",
            },
            "system_prompt": self._system_prompt[:80] + "...",
            "message": "数据分析Agent: 分析框架已就绪，后续接入各平台API拉取实际数据"
        }