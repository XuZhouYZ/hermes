import pytest
from pipeline.state import PipelineState, StageState, PipelineStatus


def test_pipeline_state_transitions():
    assert PipelineState.PENDING.next() == PipelineState.RUNNING
    assert PipelineState.RUNNING.next() == PipelineState.RUNNING
    for s in (PipelineState.COMPLETED, PipelineState.FAILED, PipelineState.CANCELLED):
        assert s.next() == s


def test_pipeline_state_terminal():
    assert PipelineState.COMPLETED.is_terminal is True
    assert PipelineState.FAILED.is_terminal is True
    assert PipelineState.CANCELLED.is_terminal is True
    assert PipelineState.PENDING.is_terminal is False
    assert PipelineState.RUNNING.is_terminal is False


def test_stage_state_transitions():
    assert StageState.PENDING.next() == StageState.IN_PROGRESS
    assert StageState.IN_PROGRESS.next() == StageState.COMPLETED
    assert StageState.COMPLETED.next() == StageState.COMPLETED
    assert StageState.FAILED.next() == StageState.FAILED
    assert StageState.SKIPPED.next() == StageState.SKIPPED


def test_stage_state_terminal():
    assert StageState.COMPLETED.is_terminal is True
    assert StageState.FAILED.is_terminal is True
    assert StageState.SKIPPED.is_terminal is True
    assert StageState.PENDING.is_terminal is False
    assert StageState.IN_PROGRESS.is_terminal is False


def test_pipeline_status_initial():
    status = PipelineStatus(pipeline_id="pipe-1", parent_task_id="task-1")
    assert status.state == PipelineState.PENDING
    assert status.stages == []
    assert status.overall_progress == 0.0


def test_pipeline_status_add_stage():
    status = PipelineStatus(pipeline_id="pipe-1", parent_task_id="task-1")
    status.add_stage("script_writing", pipeline_order=0)
    assert len(status.stages) == 1
    assert status.stages[0]["role"] == "script_writing"
    assert status.stages[0]["state"] == StageState.PENDING


def test_pipeline_status_update_stage():
    status = PipelineStatus(pipeline_id="pipe-1", parent_task_id="task-1")
    status.add_stage("script_writing", pipeline_order=0)
    status.add_stage("voice", pipeline_order=1)
    status.update_stage("script_writing", state=StageState.IN_PROGRESS)
    assert status.stages[0]["state"] == StageState.IN_PROGRESS


def test_pipeline_status_overall_progress():
    status = PipelineStatus(pipeline_id="pipe-1", parent_task_id="task-1")
    status.add_stage("script_writing", pipeline_order=0)
    status.add_stage("voice", pipeline_order=1)
    status.add_stage("editor", pipeline_order=2)
    status.update_stage("script_writing", state=StageState.COMPLETED, progress=100)
    assert status.overall_progress == pytest.approx(33.333, rel=1e-2)
    status.update_stage("voice", state=StageState.IN_PROGRESS, progress=50)
    assert status.overall_progress == pytest.approx(50.0, rel=1e-2)
