from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from models.task import TaskStatus, TaskPriority

router = APIRouter(prefix="/api/tasks", tags=["task-actions"])


@router.post("/{task_id}/retry")
async def retry_task(task_id: str, request: Request):
    tasks = request.app.state.tasks
    for task in tasks:
        if task.id == task_id:
            if task.status != TaskStatus.FAILED:
                return JSONResponse({"error": "only failed tasks can be retried"}, status_code=400)
            task.status = TaskStatus.PENDING
            task.progress = 0.0
            task.error_message = None
            task.result = None
            task.started_at = None
            task.completed_at = None
            return {"task": task.model_dump()}
    return JSONResponse({"error": "not found"}, status_code=404)


@router.post("/{task_id}/cancel")
async def cancel_task(task_id: str, request: Request):
    tasks = request.app.state.tasks
    for task in tasks:
        if task.id == task_id:
            if task.status not in (TaskStatus.PENDING, TaskStatus.IN_PROGRESS):
                return JSONResponse({"error": "only pending/in_progress tasks can be cancelled"}, status_code=400)
            task.status = TaskStatus.BLOCKED
            return {"task": task.model_dump()}
    return JSONResponse({"error": "not found"}, status_code=404)


@router.post("/{task_id}/priority")
async def change_priority(task_id: str, request: Request):
    body = await request.json()
    priority = body.get("priority", "normal")
    tasks = request.app.state.tasks
    for task in tasks:
        if task.id == task_id:
            task.priority = TaskPriority(priority)
            return {"task": task.model_dump()}
    return JSONResponse({"error": "not found"}, status_code=404)
