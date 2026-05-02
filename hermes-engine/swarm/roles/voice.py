import asyncio

from swarm.base import BaseAgent
from swarm.prompts import get_prompt
from models.agent import AgentRole
from models.task import Task


class VoiceAgent(BaseAgent):
    def __init__(self):
        super().__init__("配音Agent", AgentRole.VOICE, ["tts", "voice_cloning", "audio_editing"])
        self._system_prompt = get_prompt("voice")

    async def execute(self, task: Task) -> dict:
        await self.send_heartbeat(task.id, 0, "分析脚本文本")
        await asyncio.sleep(0.05)
        await self.send_heartbeat(task.id, 50, "生成语音合成")
        await asyncio.sleep(0.05)
        await self.send_heartbeat(task.id, 100, "配音完成")
        return {
            "tts_text": f"待配音文本: {task.title}",
            "voice_profile": "男性-专业沉稳",
            "speed": 1.0,
            "system_prompt": self._system_prompt[:80] + "...",
            "message": "配音Agent: 配音参数已配置，后续接入NVIDIA TTS或火山引擎TTS生成实际音频"
        }