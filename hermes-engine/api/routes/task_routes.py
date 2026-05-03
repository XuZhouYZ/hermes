from fastapi import APIRouter, Request, Query
from sqlalchemy import select

from db.models import TaskRecord

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


def _to_dict(r):
    return {c.name: getattr(r, c.name) for c in r.__table__.columns}


@router.get("")
async def list_tasks(
    request: Request,
    status: str | None = Query(default=None),
    assigned_to: str | None = Query(default=None),
):
    sf = request.app.state.db_session_factory
    async with sf() as session:
        stmt = select(TaskRecord).order_by(TaskRecord.created_at.desc()).limit(50)
        if status is not None:
            stmt = stmt.where(TaskRecord.status == status)
        if assigned_to is not None:
            stmt = stmt.where(TaskRecord.assigned_to == assigned_to)
        result = await session.execute(stmt)
        tasks = result.scalars().all()
        return {"tasks": [_to_dict(t) for t in tasks]}


@router.get("/{task_id}")
async def get_task(task_id: str, request: Request):
    sf = request.app.state.db_session_factory
    async with sf() as session:
        record = await session.get(TaskRecord, task_id)
        if record is None:
            return {"error": "not found"}
        return {"task": _to_dict(record)}
