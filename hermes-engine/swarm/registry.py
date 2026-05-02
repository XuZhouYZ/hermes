from models.agent import AgentRole, AgentStatus


class AgentRegistry:
    """Simple in-memory registry that stores agents keyed by role.

    Only one agent per role is permitted.  Use ``register`` to add an
    agent and ``get`` to look one up by role.
    """

    def __init__(self) -> None:
        self._agents: dict[AgentRole, object] = {}

    def register(self, agent) -> None:
        """Register an agent under its role.

        If an agent with the same role already exists it will be replaced.
        """
        self._agents[agent.info.role] = agent

    def get(self, role: AgentRole):
        """Return the agent registered for *role*, or ``None``."""
        return self._agents.get(role)

    def list_all(self) -> list:
        """Return every registered agent."""
        return list(self._agents.values())

    def list_by_status(self, status: AgentStatus) -> list:
        """Return all agents whose current status matches *status*."""
        return [a for a in self._agents.values() if a.info.status == status]

    def list_busy(self) -> list:
        """Convenience: return all BUSY agents."""
        return self.list_by_status(AgentStatus.BUSY)