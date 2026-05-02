import logging

from models.agent import AgentInfo, AgentRole, AgentStatus
from models.message import EventType, Message
from models.task import Task

logger = logging.getLogger(__name__)


class BaseAgent:
    """Base class for all Hermes swarm agents.

    Every specialised agent (ScriptWriter, Designer, Voice, etc.) inherits
    from BaseAgent and implements ``execute(task) -> dict``.
    """

    def __init__(self, name: str, role: AgentRole, capabilities: list[str]) -> None:
        self._info = AgentInfo(name=name, role=role, capabilities=capabilities)
        self._bus = None

    # ------------------------------------------------------------------
    # Public properties
    # ------------------------------------------------------------------

    @property
    def info(self) -> AgentInfo:
        return self._info

    @property
    def bus(self):
        return self._bus

    # ------------------------------------------------------------------
    # Bus wiring
    # ------------------------------------------------------------------

    def set_bus(self, bus) -> None:
        """Inject the message bus so the agent can publish events."""
        self._bus = bus

    # ------------------------------------------------------------------
    # Lifecycle hooks
    # ------------------------------------------------------------------

    async def on_task_assign(self, task: Task) -> dict:
        """Called when the CEO assigns a task to this agent.

        Sets the agent status to BUSY, invokes the concrete ``execute``
        implementation, and returns the result dict.  It does *not* call
        ``deliver`` automatically so that callers can choose when to
        finalise delivery (e.g. after receiving the result).
        """
        self._info.status = AgentStatus.BUSY
        self._info.current_task_id = task.id
        logger.info(
            "Agent %s (%s) assigned task %s", self._info.name, self._info.role.value, task.id
        )
        result = await self.execute(task)
        return result

    # ------------------------------------------------------------------
    # Abstract execution contract
    # ------------------------------------------------------------------

    async def execute(self, task: Task) -> dict:
        """Execute the given task.  Subclasses MUST override this method.

        Returns
        -------
        dict
            Arbitrary result dictionary (e.g. ``{"status": "ok",
            "content": "..."}``).
        """
        raise NotImplementedError(
            f"{self.__class__.__name__} must implement execute(task)"
        )

    # ------------------------------------------------------------------
    # Messaging helpers
    # ------------------------------------------------------------------

    async def report_progress(self, task_id: str, pct: float) -> None:
        """Publish a TASK_PROGRESS event on the bus."""
        if self._bus is None:
            return
        msg = Message(
            event_type=EventType.TASK_PROGRESS,
            source=self._info.name,
            target="ceo",
            payload={"task_id": task_id, "progress": pct},
        )
        await self._bus.publish(msg)
        logger.debug("Reported progress %s%% for task %s", pct, task_id)

    async def request_help(self, task_id: str, help_msg: str) -> None:
        """Publish a TASK_BLOCKED event on the bus and set status to BLOCKED."""
        self._info.status = AgentStatus.BLOCKED
        if self._bus is None:
            return
        msg = Message(
            event_type=EventType.TASK_BLOCKED,
            source=self._info.name,
            target="ceo",
            payload={"task_id": task_id, "message": help_msg},
        )
        await self._bus.publish(msg)
        logger.info("Agent %s requested help for task %s", self._info.name, task_id)

    async def send_heartbeat(self, task_id: str, progress: float, stage_desc: str = "") -> None:
        """Publish a SUBTASK_HEARTBEAT event to the Runner."""
        if self._bus is None:
            return
        msg = Message(
            event_type=EventType.SUBTASK_HEARTBEAT,
            source=self._info.role.value,
            target="runner",
            payload={
                "task_id": task_id,
                "progress": progress,
                "stage": stage_desc or f"{self._info.name} executing",
            },
        )
        await self._bus.publish(msg)
        logger.debug("Heartbeat from %s: %.1f%%", self._info.name, progress)

    async def deliver(self, task_id: str, result: dict) -> None:
        """Publish a TASK_COMPLETE event and set the agent back to IDLE."""
        self._info.status = AgentStatus.IDLE
        self._info.current_task_id = None
        if self._bus is None:
            logger.info(
                "Agent %s delivered task %s (no bus attached)", self._info.name, task_id
            )
            return
        msg = Message(
            event_type=EventType.TASK_COMPLETE,
            source=self._info.name,
            target="ceo",
            payload={"task_id": task_id, "result": result},
        )
        await self._bus.publish(msg)
        logger.info("Agent %s delivered task %s", self._info.name, task_id)