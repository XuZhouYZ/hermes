from fastapi import APIRouter, Request
from pydantic import BaseModel

router = APIRouter(prefix="/api/hermes", tags=["hermes"])


class CommandRequest(BaseModel):
    command: str
    deadline_hours: float = 24.0


class ModeRequest(BaseModel):
    mode: str


@router.post("/command")
async def send_command(req: CommandRequest, request: Request):
    hermes = request.app.state.hermes
    bus = request.app.state.bus
    db_writer = request.app.state.db_writer
    hermes.set_bus(bus)
    task = await hermes.handle_user_command(req.command, req.deadline_hours)
    await db_writer.save_task(task)
    return await hermes.execute(task)


@router.post("/mode")
async def set_mode(req: ModeRequest, request: Request):
    hermes = request.app.state.hermes
    hermes.set_mode(req.mode)
    return {"mode": hermes.mode_manager.current_mode.value}


@router.get("/mode")
async def get_mode(request: Request):
    hermes = request.app.state.hermes
    return {"mode": hermes.mode_manager.current_mode.value}


@router.get("/models/health")
async def model_health(request: Request):
    router = request.app.state.router
    if router is None:
        return {"error": "ModelRouter not configured"}
    return router.provider_counts


@router.get("/agents")
async def list_agents(request: Request):
    registry = request.app.state.registry
    hermes = request.app.state.hermes
    ceo = request.app.state.ceo
    agents = [
        {"id": hermes.info.id, "name": hermes.info.name, "role": hermes.info.role.value, "status": hermes.info.status.value},
        {"id": ceo.info.id, "name": ceo.info.name, "role": ceo.info.role.value, "status": ceo.info.status.value},
    ]
    for agent in registry.list_all():
        agents.append({
            "id": agent.info.id, "name": agent.info.name,
            "role": agent.info.role.value, "status": agent.info.status.value
        })
    return {"agents": agents}