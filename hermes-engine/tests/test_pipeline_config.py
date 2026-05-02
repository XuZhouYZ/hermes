import pytest
from pipeline.config import PipelineConfig, CEODecisionMode


def test_config_defaults():
    cfg = PipelineConfig()
    assert cfg.ceo_decision_mode == CEODecisionMode.EXCEPTION_ONLY
    assert cfg.review_enabled is True
    assert cfg.heartbeat_timeout_s == 30
    assert cfg.max_retries == 2
    assert cfg.heartbeat_interval_s == 5
    assert cfg.stall_threshold_s == 180
    assert cfg.urge_interval_s == 30


def test_config_custom_values():
    cfg = PipelineConfig(
        ceo_decision_mode="endpoints_only",
        review_enabled=False,
        heartbeat_timeout_s=15,
        max_retries=1,
    )
    assert cfg.ceo_decision_mode == CEODecisionMode.ENDPOINTS_ONLY
    assert cfg.review_enabled is False
    assert cfg.heartbeat_timeout_s == 15
    assert cfg.max_retries == 1
    assert cfg.heartbeat_interval_s == 5
    assert cfg.stall_threshold_s == 180


def test_ceo_decision_mode_values():
    assert CEODecisionMode.ENDPOINTS_ONLY == "endpoints_only"
    assert CEODecisionMode.KEY_NODES == "key_nodes"
    assert CEODecisionMode.EXCEPTION_ONLY == "exception_only"


def test_config_from_dict():
    cfg = PipelineConfig.from_dict({"ceo_decision_mode": "key_nodes", "review_enabled": False})
    assert cfg.ceo_decision_mode == CEODecisionMode.KEY_NODES
    assert cfg.review_enabled is False


def test_config_from_dict_ignores_unknown():
    cfg = PipelineConfig.from_dict({"ceo_decision_mode": "exception_only", "bogus": 999})
    assert cfg.ceo_decision_mode == CEODecisionMode.EXCEPTION_ONLY
