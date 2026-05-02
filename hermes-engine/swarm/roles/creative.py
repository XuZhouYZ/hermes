from swarm.base import BaseAgent
from models.agent import AgentRole
from models.task import Task


class CreativeAgent(BaseAgent):
    def __init__(self):
        super().__init__("创意Agent", AgentRole.CREATIVE, ["brainstorming", "storyboarding", "trend_analysis"])

    async def execute(self, task: Task) -> dict:
        return {
            "concept": "视频创意方案",
            "storyboard": [f"分镜1: 引入 {task.title}", "分镜2: 核心内容", "分镜3: 总结"],
            "style": "科技感/数据可视化风格",
            "message": "创意Agent: 分镜构思完成，后续接入AI模型生成详细分镜图"
        }