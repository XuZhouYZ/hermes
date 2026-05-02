from models.agent import AgentRole
from models.task import Task
from models.message import Message, EventType
from swarm.base import BaseAgent
from ceo.planner import CEPlanner
from ceo.scheduler import CEOScheduler


class CEOAgent(BaseAgent):
    def __init__(self):
        super().__init__("CEO", AgentRole.CEO, ["planning", "scheduling", "coordination"])
        self.planner = CEPlanner()
        self.scheduler = CEOScheduler()
        self.active_plans: dict[str, list[Task]] = {}

    async def execute(self, task: Task) -> dict:
        subtasks = self.planner.breakdown(task)
        self.active_plans[task.id] = subtasks

        if self._bus:
            plan_msg = Message(
                event_type=EventType.CEO_PLAN,
                source=self.info.role.value,
                target="hermes",
                payload={
                    "task_id": task.id,
                    "parent_task_id": task.id,
                    "subtask_count": len(subtasks),
                    "subtask_ids": [st.id for st in subtasks],
                }
            )
            await self._bus.publish(plan_msg)

            for st in subtasks:
                assign_msg = Message(
                    event_type=EventType.TASK_ASSIGN,
                    source=self.info.role.value,
                    target=st.assigned_to,
                    payload={"task": st.model_dump()}
                )
                await self._bus.publish(assign_msg)

        return {
            "status": "planned",
            "plan": [st.model_dump() for st in subtasks],
            "total_subtasks": len(subtasks),
        }

    async def handle_progress(self, msg: Message):
        await self.report_progress(
            msg.payload.get("task_id", ""),
            msg.payload.get("pct", 0)
        )

    async def handle_complete(self, msg: Message):
        task_id = msg.payload.get("task_id")
        await self.report_progress(task_id, 100.0)