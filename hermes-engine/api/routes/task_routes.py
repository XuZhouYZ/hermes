from fastapi import APIRouter, Request

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.get("")
async def list_tasks(request: Request):
    tasks = request.app.state.tasks
    return {"tasks": [t.model_dump() for t in tasks]}


@router.get("/{task_id}")
async def get_task(task_id: str, request: Request):
    for task in request.app.state.tasks:
        if task.id == task_id:
            return {"task": task.model_dump()}
    return {"error": "not found"}, 404