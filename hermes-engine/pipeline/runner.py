from __future__ import annotations
import logging
from datetime import datetime

from models.task import Task
from models.message import Message, EventType
from pipeline.config import PipelineConfig
from pipeline.state import PipelineState, StageState, PipelineStatus

logger = logging.getLogger(__name__)

PIPELINE_PHASES = [
    {"order": 0, "role": "script_writer", "parallel": False},
    {"order": 1, "role": "voice", "parallel": True},
    {"order": 1, "role": "designer", "parallel": True},
    {"order": 2, "role": "editor", "parallel": False},
    {"order": 3, "role": "publisher", "parallel": False},
]


class PipelineRunner:
    def __init__(self, config: PipelineConfig | None = None, db_writer=None) -> None:
        self.config = config or PipelineConfig()
        self._bus = None
        self._db = db_writer
        self._active_pipelines: dict[str, PipelineStatus] = {}
        self._subtask_map: dict[str, str] = {}  # subtask_id -> parent_task_id
        self._last_heartbeat: dict[str, datetime] = {}
        self._urge_counts: dict[str, int] = {}

    def set_bus(self, bus) -> None:
        self._bus = bus

    def set_db(self, db_writer) -> None:
        self._db = db_writer

    # -- Public API --------------------------------------------------------

    async def start_pipeline(self, parent_task_id: str, subtasks: list[Task]) -> dict:
        status = PipelineStatus(
            pipeline_id=f"pipe-{parent_task_id}",
            parent_task_id=parent_task_id,
        )
        for st in subtasks:
            phase = self._get_phase(st.assigned_to)
            status.add_stage(
                role=st.assigned_to or "unknown",
                pipeline_order=phase["order"] if phase else 99,
                subtask_id=st.id,
            )
            self._subtask_map[st.id] = parent_task_id

        status.state = PipelineState.RUNNING
        status.started_at = datetime.utcnow()
        self._active_pipelines[parent_task_id] = status

        await self._publish(Message(
            event_type=EventType.PIPELINE_START,
            source="runner",
            target="ceo",
            payload={
                "parent_task_id": parent_task_id,
                "stage_count": len(status.stages),
                "stages": [s["role"] for s in status.stages],
                "ceo_decision_mode": self.config.ceo_decision_mode.value,
            },
        ))

        await self._dispatch_current_phase(parent_task_id, subtasks)
        return {"status": "running", "pipeline_id": status.pipeline_id}

    # -- Event handlers ----------------------------------------------------

    async def on_subtask_heartbeat(self, msg: Message) -> None:
        subtask_id = msg.payload.get("task_id", "")
        now = datetime.utcnow()
        role = msg.source
        self._last_heartbeat[role] = now
        self._urge_counts[role] = 0

        parent_id = self._subtask_map.get(subtask_id)
        if parent_id and parent_id in self._active_pipelines:
            self._active_pipelines[parent_id].update_stage(
                role, progress=msg.payload.get("progress", 0)
            )

    async def on_subtask_complete(self, msg: Message) -> None:
        subtask_id = msg.payload.get("task_id", "")
        parent_id = self._subtask_map.get(subtask_id)
        if not parent_id or parent_id not in self._active_pipelines:
            return

        status = self._active_pipelines[parent_id]
        role = msg.source
        status.update_stage(role, state=StageState.COMPLETED, progress=100.0)

        await self._publish_status(parent_id)

        if self._all_stages_terminal(status):
            status.state = PipelineState.COMPLETED
            status.completed_at = datetime.utcnow()
            await self._publish(Message(
                event_type=EventType.PIPELINE_COMPLETE,
                source="runner",
                target="ceo",
                payload={
                    "parent_task_id": parent_id,
                    "state": "completed",
                    "overall_progress": 100.0,
                    "stages": status.stages,
                },
            ))
        else:
            await self._advance_pipeline(parent_id)

    async def on_subtask_failed(self, msg: Message) -> None:
        subtask_id = msg.payload.get("task_id", "")
        parent_id = self._subtask_map.get(subtask_id)
        if not parent_id or parent_id not in self._active_pipelines:
            return

        status = self._active_pipelines[parent_id]
        role = msg.source
        retry_count = msg.payload.get("retry_count", 0)

        if retry_count >= self.config.max_retries:
            status.update_stage(role, state=StageState.FAILED)
            await self._publish_status(parent_id)
            await self._escalate_to_ceo(parent_id, subtask_id, role, retry_count)
        else:
            status.update_stage(role, state=StageState.PENDING, progress=0,
                                retry_count=retry_count + 1)
            await self._publish(Message(
                event_type=EventType.RUNNER_RETRY,
                source="runner",
                target=role,
                payload={
                    "subtask_id": subtask_id,
                    "retry_count": retry_count + 1,
                    "max_retries": self.config.max_retries,
                },
            ))

    async def handle_ceo_override(self, msg: Message) -> None:
        """CEO decided to skip/retry/change a failed subtask."""
        action = msg.payload.get("action", "skip")
        subtask_id = msg.payload.get("subtask_id", "")
        parent_id = self._subtask_map.get(subtask_id)
        if not parent_id or parent_id not in self._active_pipelines:
            return

        role = msg.payload.get("role", "unknown")
        if action == "skip":
            self._active_pipelines[parent_id].update_stage(role, state=StageState.SKIPPED)
            await self._publish_status(parent_id)
            await self._advance_pipeline(parent_id)
        elif action == "retry":
            self._active_pipelines[parent_id].update_stage(
                role, state=StageState.PENDING, progress=0, retry_count=0
            )
            await self._advance_pipeline(parent_id)

    # -- Monitoring --------------------------------------------------------

    async def run_monitoring_cycle(self) -> None:
        for parent_id in list(self._active_pipelines.keys()):
            if self._active_pipelines[parent_id].state.is_terminal:
                continue
            await self._check_heartbeat_timeouts(parent_id)

    # -- Internal ----------------------------------------------------------

    @staticmethod
    def _get_phase(role: str | None) -> dict | None:
        if role is None:
            return None
        for p in PIPELINE_PHASES:
            if p["role"] == role:
                return p
        return None

    def _all_stages_terminal(self, status: PipelineStatus) -> bool:
        return all(StageState(s["state"]).is_terminal for s in status.stages)

    async def _advance_pipeline(self, parent_id: str) -> None:
        """Find subtasks for the pipeline and dispatch the next pending phase."""
        # Re-discover subtasks from the subtask map
        subtask_ids = [
            sid for sid, pid in self._subtask_map.items() if pid == parent_id
        ]
        # Build task objects from stored stage info
        status = self._active_pipelines[parent_id]
        await self._dispatch_current_phase(parent_id, [])

    async def _dispatch_current_phase(self, parent_id: str, subtasks: list[Task]) -> None:
        if parent_id not in self._active_pipelines:
            return
        status = self._active_pipelines[parent_id]

        pending_stages = [
            s for s in status.stages
            if s["state"] == StageState.PENDING
        ]
        if not pending_stages:
            return
        current_order = pending_stages[0]["pipeline_order"]
        current_batch = [s for s in pending_stages if s["pipeline_order"] == current_order]

        for stage_info in current_batch:
            role = stage_info["role"]
            matching = [st for st in subtasks if st.assigned_to == role]
            subtask = matching[0] if matching else Task(
                title=f"阶段{current_order}-{role}",
                assigned_to=role,
                parent_task_id=parent_id,
                id=stage_info.get("subtask_id", ""),
            )
            if not stage_info.get("subtask_id"):
                stage_info["subtask_id"] = subtask.id
                self._subtask_map[subtask.id] = parent_id

            status.update_stage(role, state=StageState.IN_PROGRESS)
            self._last_heartbeat[role] = datetime.utcnow()

            await self._publish(Message(
                event_type=EventType.TASK_ASSIGN,
                source="runner",
                target=role,
                payload={"task": subtask.model_dump()},
            ))

    async def _check_heartbeat_timeouts(self, parent_id: str) -> None:
        now = datetime.utcnow()
        status = self._active_pipelines.get(parent_id)
        if status is None:
            return

        for stage in status.stages:
            role = stage["role"]
            if stage["state"] != StageState.IN_PROGRESS:
                continue

            last_hb = self._last_heartbeat.get(role)
            if last_hb is None:
                continue

            elapsed = (now - last_hb).total_seconds()
            if elapsed > self.config.heartbeat_timeout_s:
                self._urge_counts[role] = self._urge_counts.get(role, 0) + 1

                if self._urge_counts[role] >= 3:
                    retry_count = stage.get("retry_count", 0)
                    if retry_count >= self.config.max_retries:
                        await self._escalate_to_ceo(
                            parent_id, stage["subtask_id"], role, retry_count
                        )
                    else:
                        status.update_stage(role, state=StageState.PENDING,
                                            progress=0, retry_count=retry_count + 1)
                        await self._publish(Message(
                            event_type=EventType.RUNNER_RETRY,
                            source="runner",
                            target=role,
                            payload={
                                "subtask_id": stage["subtask_id"],
                                "retry_count": retry_count + 1,
                                "reason": f"No heartbeat for {elapsed:.0f}s after 3 urges",
                            },
                        ))
                        self._urge_counts[role] = 0
                else:
                    await self._publish(Message(
                        event_type=EventType.RUNNER_URGE,
                        source="runner",
                        target=role,
                        payload={
                            "subtask_id": stage["subtask_id"],
                            "seconds_since_heartbeat": elapsed,
                            "urge_count": self._urge_counts[role],
                        },
                    ))

    async def _escalate_to_ceo(self, parent_id: str, subtask_id: str,
                               role: str, retry_count: int) -> None:
        await self._publish(Message(
            event_type=EventType.RUNNER_ESCALATE,
            source="runner",
            target="ceo",
            payload={
                "parent_task_id": parent_id,
                "subtask_id": subtask_id,
                "role": role,
                "retry_count": retry_count,
                "message": f"Agent {role} failed after {retry_count} retries.",
            },
        ))

    async def _publish_status(self, parent_id: str) -> None:
        status = self._active_pipelines.get(parent_id)
        if status is None:
            return
        await self._publish(Message(
            event_type=EventType.PIPELINE_STATUS,
            source="runner",
            target="ceo",
            payload={
                "parent_task_id": parent_id,
                "state": status.state.value,
                "overall_progress": status.overall_progress,
                "stages": status.stages,
            },
        ))

    async def _publish(self, msg: Message) -> None:
        if self._bus is not None:
            await self._bus.publish(msg)
        if self._db is not None:
            await self._db.save_pipeline_event(msg)
        logger.info("PipelineRunner published %s → %s", msg.event_type.value, msg.target)