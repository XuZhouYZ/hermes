from dataclasses import dataclass
from enum import Enum


class CEODecisionMode(str, Enum):
    ENDPOINTS_ONLY = "endpoints_only"
    KEY_NODES = "key_nodes"
    EXCEPTION_ONLY = "exception_only"


@dataclass
class PipelineConfig:
    ceo_decision_mode: CEODecisionMode = CEODecisionMode.EXCEPTION_ONLY
    review_enabled: bool = True
    heartbeat_timeout_s: int = 30
    max_retries: int = 2
    heartbeat_interval_s: int = 5
    stall_threshold_s: int = 180
    urge_interval_s: int = 30

    @classmethod
    def from_dict(cls, data: dict) -> "PipelineConfig":
        valid_keys = {
            "ceo_decision_mode", "review_enabled",
            "heartbeat_timeout_s", "max_retries",
            "heartbeat_interval_s", "stall_threshold_s",
            "urge_interval_s",
        }
        filtered = {k: v for k, v in data.items() if k in valid_keys}
        if "ceo_decision_mode" in filtered and isinstance(filtered["ceo_decision_mode"], str):
            filtered["ceo_decision_mode"] = CEODecisionMode(filtered["ceo_decision_mode"])
        return cls(**filtered)