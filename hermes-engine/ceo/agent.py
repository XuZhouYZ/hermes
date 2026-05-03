from models.agent import AgentRole
from models.task import Task
from models.message import Message, EventType
from swarm.base import BaseAgent
from ceo.planner import CEPlanner
from ceo.scheduler import CEOScheduler
from pipeline.runner import PipelineRunner
from pipeline.config import PipelineConfig


class CEOAgent(BaseAgent):
    def __init__(self, config: PipelineConfig | None = None):
        super().__init__("CEO", AgentRole.CEO, ["planning", "scheduling", "coordination"])
        self.planner = CEPlanner()
        self.scheduler = CEOScheduler()
        self.active_plans: dict[str, list[Task]] = {}
        self.runner = PipelineRunner(config=config)
        self._pipeline_results: dict[str, dict] = {}
        self._db = None

    def set_bus(self, bus) -> None:
        super().set_bus(bus)
        self.runner.set_bus(bus)

    def set_db(self, db_writer) -> None:
        self._db = db_writer
        self.runner.set_db(db_writer)

    async def execute(self, task: Task) -> dict:
        subtasks = self.planner.breakdown(task)
        self.active_plans[task.id] = subtasks

        if self._db:
            for st in subtasks:
                await self._db.save_task(st)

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

        # Dispatch to Pipeline Runner (it handles scheduling, dispatch, monitoring)
        result = await self.runner.start_pipeline(
            parent_task_id=task.id,
            subtasks=subtasks,
        )

        return {
            "status": "planned",
            "pipeline_status": result["status"],
            "pipeline_id": result["pipeline_id"],
            "total_subtasks": len(subtasks),
        }

    # -- Pipeline event handlers -------------------------------------------

    async def handle_pipeline_status(self, msg: Message) -> None:
        parent_id = msg.payload.get("parent_task_id", "")
        progress = msg.payload.get("overall_progress", 0)
        await self.report_progress(parent_id, progress)

    async def handle_pipeline_complete(self, msg: Message) -> None:
        parent_id = msg.payload.get("parent_task_id", "")
        self._pipeline_results[parent_id] = msg.payload
        await self.report_progress(parent_id, 100.0)

    async def handle_runner_escalate(self, msg: Message) -> None:
        """Handle escalation from Runner when a sub-agent has exhausted retries."""
        subtask_id = msg.payload.get("subtask_id", "")
        role = msg.payload.get("role", "unknown")
        if self._bus:
            await self._bus.publish(Message(
                event_type=EventType.CEO_OVERRIDE,
                source="ceo",
                target="runner",
                payload={
                    "subtask_id": subtask_id,
                    "role": role,
                    "action": "skip",
                    "reason": "CEO override — skipping failed stage",
                },
            ))

    async def handle_progress(self, msg: Message):
        await self.report_progress(
            msg.payload.get("task_id", ""),
            msg.payload.get("pct", 0)
        )

    async def handle_complete(self, msg: Message):
        task_id = msg.payload.get("task_id")
        await self.report_progress(task_id, 100.0)