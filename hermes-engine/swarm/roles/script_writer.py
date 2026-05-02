from swarm.base import BaseAgent
from models.agent import AgentRole
from models.task import Task


class ScriptWriterAgent(BaseAgent):
    def __init__(self):
        super().__init__("文案Agent", AgentRole.SCRIPT_WRITER, ["writing", "editing", "seo"])

    async def execute(self, task: Task) -> dict:
        return {
            "script": f"[AI生成的文案脚本占位] 主题: {task.title}",
            "title": task.title,
            "description": task.description,
            "status": "draft",
            "message": "文案Agent: 脚本草稿已生成，后续子系统2(云模型API)接入后将调用NVIDIA NIM实际生成内容"
        }