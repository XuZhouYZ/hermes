from fastapi import APIRouter, Request
from sqlalchemy import select, func, desc

from db.models import TaskRecord, AgentSnapshot, PipelineEvent, ApiUsageLog

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

# Provider pricing constants (USD per 1K tokens)
PRICING = {
    "nvidia_nim": 0.0,
    "deepseek": 0.0014,
    "tongyi": 0.004,
    "zhipu": 0.001,
    "volcengine_tts": 0.01,
    "azure_tts": 0.016,
}


@router.get("/tasks/summary")
async def tasks_summary(request: Request):
    sf = request.app.state.db_session_factory
    async with sf() as session:
        total_result = await session.execute(
            select(func.count()).select_from(TaskRecord)
        )
        total = total_result.scalar() or 0

        status_result = await session.execute(
            select(TaskRecord.status, func.count()).group_by(TaskRecord.status)
        )
        by_status = {row[0]: row[1] for row in status_result}

    return {"total": total, "by_status": by_status, "daily_trend": []}


@router.get("/agents")
async def agents_status(request: Request):
    sf = request.app.state.db_session_factory
    async with sf() as session:
        sub = select(
            AgentSnapshot.agent_id,
            AgentSnapshot.agent_name,
            AgentSnapshot.role,
            AgentSnapshot.status,
            AgentSnapshot.current_task_id,
            AgentSnapshot.capabilities,
            func.row_number().over(
                partition_by=AgentSnapshot.agent_id,
                order_by=desc(AgentSnapshot.snapshot_at),
            ).label("rn"),
        ).subquery()

        stmt = select(
            sub.c.agent_name,
            sub.c.role,
            sub.c.status,
            sub.c.current_task_id,
            sub.c.capabilities,
        ).where(sub.c.rn == 1)

        result = await session.execute(stmt)
        agents = [
            {
                "name": row[0],
                "role": row[1],
                "status": row[2],
                "current_task_id": row[3],
                "capabilities": row[4],
            }
            for row in result
        ]

    return {"agents": agents}


@router.get("/pipelines/{task_id}")
async def pipeline_detail(task_id: str, request: Request):
    sf = request.app.state.db_session_factory
    async with sf() as session:
        stmt = (
            select(PipelineEvent)
            .where(PipelineEvent.parent_task_id == task_id)
            .order_by(PipelineEvent.timestamp)
        )
        result = await session.execute(stmt)
        events = [
            {
                "event_type": e.event_type,
                "source": e.source,
                "target": e.target,
                "payload": e.payload,
                "timestamp": str(e.timestamp),
            }
            for e in result.scalars().all()
        ]

    return {"task_id": task_id, "events": events}


@router.get("/api-usage")
async def api_usage(request: Request):
    sf = request.app.state.db_session_factory
    async with sf() as session:
        stmt = select(
            ApiUsageLog.provider,
            func.count().label("calls"),
            func.sum(ApiUsageLog.success).label("successes"),
            func.sum(ApiUsageLog.tokens_used).label("total_tokens"),
        ).group_by(ApiUsageLog.provider)

        result = await session.execute(stmt)
        providers = []
        for row in result:
            calls = row[1] or 0
            successes = row[2] or 0
            providers.append({
                "name": row[0],
                "calls": calls,
                "success_rate": round(successes / calls * 100, 1) if calls else 0,
                "total_tokens": row[3] or 0,
            })

    return {"providers": providers}


@router.get("/alerts")
async def alerts(request: Request):
    sf = request.app.state.db_session_factory
    async with sf() as session:
        failed_tasks = await session.execute(
            select(TaskRecord)
            .where(TaskRecord.status == "failed")
            .order_by(desc(TaskRecord.created_at))
            .limit(20)
        )
        escalations = await session.execute(
            select(PipelineEvent)
            .where(PipelineEvent.event_type == "runner:escalate")
            .order_by(desc(PipelineEvent.timestamp))
            .limit(20)
        )

        alert_list = []
        for t in failed_tasks.scalars().all():
            alert_list.append({
                "type": "task_failed",
                "task_id": t.id,
                "message": t.error_message or "Task failed",
                "timestamp": str(t.created_at),
            })
        for e in escalations.scalars().all():
            alert_list.append({
                "type": "escalate",
                "task_id": e.parent_task_id,
                "message": e.payload,
                "timestamp": str(e.timestamp),
            })

    return {"alerts": alert_list}


@router.get("/cost")
async def cost(request: Request):
    sf = request.app.state.db_session_factory
    async with sf() as session:
        stmt = select(
            ApiUsageLog.provider,
            func.count().label("calls"),
            func.sum(ApiUsageLog.tokens_used).label("total_tokens"),
        ).group_by(ApiUsageLog.provider)

        result = await session.execute(stmt)
        monthly = []
        for row in result:
            provider = row[0]
            tokens = row[2] or 0
            rate = PRICING.get(provider, 0.0)
            monthly.append({
                "provider": provider,
                "calls": row[1] or 0,
                "tokens": tokens,
                "estimated_cost": round(tokens / 1000 * rate, 4),
            })

    return {"monthly": monthly}
