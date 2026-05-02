"""ModeManager: auto / manual mode toggle for the Hermes master agent.

In **auto** mode the HermesAgent automatically dispatches user commands
to the CEO for planning and execution.  In **manual** mode tasks are
held pending until the user explicitly approves them.
"""

from enum import Enum


class SystemMode(str, Enum):
    """Operating mode of the Hermes master agent."""

    AUTO = "auto"
    MANUAL = "manual"


class ModeManager:
    """Manages the current operating mode of the Hermes system.

    Parameters
    ----------
    initial_mode : SystemMode
        The mode to start in.  Defaults to :attr:`SystemMode.AUTO`.
    """

    def __init__(self, initial_mode: SystemMode = SystemMode.AUTO) -> None:
        self._mode = initial_mode

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def current_mode(self) -> SystemMode:
        """Return the currently active system mode."""
        return self._mode

    @property
    def is_manual(self) -> bool:
        """Return ``True`` when the system is in manual mode."""
        return self._mode == SystemMode.MANUAL

    # ------------------------------------------------------------------
    # Mode transitions
    # ------------------------------------------------------------------

    def switch(self, mode: SystemMode) -> None:
        """Switch to the given *mode*."""
        self._mode = mode

    def toggle(self) -> None:
        """Flip between AUTO and MANUAL mode."""
        if self._mode == SystemMode.AUTO:
            self._mode = SystemMode.MANUAL
        else:
            self._mode = SystemMode.AUTO