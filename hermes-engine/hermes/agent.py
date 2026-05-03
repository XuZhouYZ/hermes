"""HermesAgent: top-level master agent for the Hermes Swarm Engine.

HermesAgent is the user-facing entry point.  It accepts natural-language
commands, wraps them as :class:`Task` objects, and either dispatches them
to the CEO (auto mode) or holds them for user approval (manual mode).
"""

import logging
from datetime import datetime, timedelta

from models.agent import AgentRole
from models.message import EventType, Message
from models.task import Task, TaskStatus, TaskPriority
from swarm.base import BaseAgent
from hermes.supervisor import Supervisor
from hermes.mode_manager import ModeManager, SystemMode

logger = logging.getLogger(__name__)


class HermesAgent(BaseAgent):
    """Master agent that orchestrates the entire Hermes swarm.

    Parameters
    ----------
    name : str
        Human-readable name (default ``"hermes"``).
    """

    def __init__(self, name: str = "hermes") -> None:
        super().__init__(name=name, role=AgentRole.HERMES, capabilities=["orchestrate"])
        self.supervisor = Supervisor()
        self.mode_manager = ModeManager()
        self._active_tasks: list[Task] = []
        self._db = None

    def set_db(self, db_writer) -> None:
        self._db = db_writer

    # ------------------------------------------------------------------
    # Core execution -- decides dispatch based on current mode
    # ------------------------------------------------------------------

    async def execute(self, task: Task) -> dict:
        """Execute (dispatch) *task* according to the current system mode.

        - **Auto mode**: publishes ``HERMES_TASK_CREATE`` to the CEO and
          tracks the task as active.
        - **Manual mode**: returns a ``pending_user_action`` result so the
          caller can surface it for manual approval.
        """
        # Register as active so the supervisor can track it.
        self._active_tasks.append(task)
        if self._db:
            await self._db.save_task(task)

        if self.mode_manager.is_manual:
            logger.info("Manual mode -- task %s held for user action", task.id)
            return {
                "status": "pending_user_action",
                "message": (
                    f"Manual mode active. Task '{task.title}' requires "
                    f"explicit user approval before dispatch."
                ),
                "task_id": task.id,
            }

        # Auto mode -- dispatch to CEO
        return await self._dispatch_to_ceo(task)

    # ------------------------------------------------------------------
    # User command entry point
    # ------------------------------------------------------------------

    def handle_user_command(
        self, command: str, deadline_hours: int = 24
    ) -> Task:
        """Wrap a free-text *command* into a :class:`Task` and begin
        execution.

        Parameters
        ----------
        command : str
            Natural-language instruction (e.g. "写一篇 Docker 运维文章").
        deadline_hours : int
            Deadline in hours from now (default 24).

        Returns
        -------
        Task
            The newly created task.
        """
        deadline = datetime.utcnow() + timedelta(hours=deadline_hours)
        task = Task(
            title=command,
            priority=TaskPriority.NORMAL,
            deadline=deadline,
        )
        logger.info(
            "Hermes received user command; created task %s (deadline %s)",
            task.id,
            task.deadline.isoformat() if task.deadline else "none",
        )
        return task

    # ------------------------------------------------------------------
    # Mode management
    # ------------------------------------------------------------------

    def set_mode(self, mode: SystemMode | str) -> None:
        """Switch the system to *mode* (AUTO or MANUAL)."""
        if not isinstance(mode, SystemMode):
            mode = SystemMode(mode.lower())
        self.mode_manager.switch(mode)
        logger.info("Hermes mode switched to %s", mode.value)

    # ------------------------------------------------------------------
    # Supervision cycle
    # ------------------------------------------------------------------

    async def run_supervision_cycle(self, bus) -> None:
        """Inspect every active task and urge any that are overdue or
        approaching their deadline.

        Completed and failed tasks are pruned from the active list after
        the cycle so they are not repeatedly checked.
        """
        still_active: list[Task] = []
        for task in self._active_tasks:
            if task.status in (TaskStatus.COMPLETED, TaskStatus.FAILED):
                continue

            await self.supervisor.urge_async(task, bus)
            still_active.append(task)

        self._active_tasks = still_active
        logger.debug(
            "Supervision cycle complete; %d active tasks remain",
            len(self._active_tasks),
        )

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    async def _dispatch_to_ceo(self, task: Task) -> dict:
        """Publish a HERMES_TASK_CREATE message to the CEO."""
        msg = Message(
            event_type=EventType.HERMES_TASK_CREATE,
            source=self._info.name,
            target="ceo",
            payload={
                "task_id": task.id,
                "title": task.title,
                "description": task.description,
                "priority": task.priority.value,
                "deadline": task.deadline.isoformat() if task.deadline else None,
            },
        )
        if self._bus is not None:
            await self._bus.publish(msg)
        logger.info(
            "Hermes dispatched task %s (%s) to CEO", task.id, task.title
        )
        if self._db:
            await self._db.update_task_status(task.id, "in_progress", task.progress)
        return {
            "status": "dispatched",
            "task_id": task.id,
            "mode": "auto",
        }