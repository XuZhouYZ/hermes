from swarm.base import BaseAgent
from models.agent import AgentRole
from models.task import Task


class GeneralistAgent(BaseAgent):
    def __init__(self):
        super().__init__("主事Agent", AgentRole.GENERALIST, ["anything", "backup", "coordination"])

    async def execute(self, task: Task) -> dict:
        return {
            "action": f"万金油处理: {task.title}",
            "note": "承接未被其他Agent覆盖的任务",
            "message": "主事Agent: 已兜底处理"
        }