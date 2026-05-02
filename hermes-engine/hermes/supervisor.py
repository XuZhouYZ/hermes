"""Supervisor: deadline-based task checking and urging.

The Supervisor periodically inspects active tasks and determines whether
they need a reminder, a warning, or an escalation based on how much of
their allotted time has elapsed.
"""

import logging
from datetime import datetime, timedelta

from models.message import EventType, Message
from models.task import Task, TaskStatus

logger = logging.getLogger(__name__)


class Supervisor:
    """Monitors task deadlines and publishes urge messages when thresholds are
    crossed.

    Parameters
    ----------
    check_interval : int
        Number of seconds between supervision cycles (default 30).
    """

    # Thresholds as fractions of the total task window
    REMINDER_THRESHOLD = 0.8   # 80% elapsed → "reminder"
    WARNING_THRESHOLD = 1.0    # 100% elapsed → "warning"

    def __init__(self, check_interval: int = 30) -> None:
        self.check_interval = check_interval

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def check(self, task: Task) -> str | None:
        """Evaluate a single task and return the required action string.

        Returns
        -------
        str or None
            ``"reminder"``, ``"warning"``, ``"escalate"``, or ``None`` when no
            action is needed.
        """
        # Terminal states -- nothing to supervise.
        if task.status in (TaskStatus.COMPLETED, TaskStatus.FAILED):
            return None

        # No deadline means no urgency to track.
        if task.deadline is None:
            return None

        now = datetime.utcnow()

        # No creation time -- fall back to a simple deadline check.
        if task.created_at is None:
            return "escalate" if task.deadline < now else None

        total_window = task.deadline - task.created_at
        if total_window <= timedelta(0):
            # Zero or negative window means the task was created at-or-after
            # its deadline.
            return "escalate"

        elapsed = now - task.created_at
        fraction = elapsed / total_window

        if fraction >= self.WARNING_THRESHOLD:
            # Once 100 % of the window has elapsed the task is at least
            # "warning".  If the deadline has actually passed we escalate.
            if task.deadline < now:
                return "escalate"
            return "warning"

        if fraction >= self.REMINDER_THRESHOLD:
            return "reminder"

        return None

    def urge(self, task: Task, bus) -> None:
        """Check *task* and publish a ``HERMES_URGE`` message on *bus* if an
        action is required.

        The message is published synchronously (the bus is expected to handle
        any async transport internally).  Callers that need async behaviour
        should call :meth:`urge_async` instead.
        """
        action = self.check(task)
        if action is None:
            return

        self._publish_urge(task, action, bus)

    async def urge_async(self, task: Task, bus) -> None:
        """Async variant of :meth:`urge` that awaits the bus publish."""
        action = self.check(task)
        if action is None:
            return

        await self._publish_urge_async(task, action, bus)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _build_urge_message(self, task: Task, action: str) -> Message:
        return Message(
            event_type=EventType.HERMES_URGE,
            source="hermes",
            target=task.assigned_to or "ceo",
            payload={
                "task_id": task.id,
                "action": action,
                "title": task.title,
                "deadline": task.deadline.isoformat() if task.deadline else None,
            },
        )

    def _publish_urge(self, task: Task, action: str, bus) -> None:
        msg = self._build_urge_message(task, action)
        bus.publish(msg)
        logger.info(
            "Supervisor urged %s for task %s (%s)", action, task.id, task.title
        )

    async def _publish_urge_async(self, task: Task, action: str, bus) -> None:
        msg = self._build_urge_message(task, action)
        await bus.publish(msg)
        logger.info(
            "Supervisor urged %s for task %s (%s)", action, task.id, task.title
        )