"""异步任务管理接口 —— 查询任务状态和取消任务。"""

from fastapi import APIRouter

router = APIRouter()


@router.get("/tasks")
async def list_tasks():
    """获取近期任务列表（支持按 agent_id、status 筛选，分页）。"""
    return {"data": [], "pagination": {"page": 1, "size": 20, "total": 0, "pages": 0}}


@router.get("/tasks/{task_id}")
async def get_task(task_id: str):
    """获取单个任务的状态和结果。"""
    return {"data": {"id": task_id, "status": "pending"}}


@router.post("/tasks/{task_id}/cancel")
async def cancel_task(task_id: str):
    """取消正在运行的任务。"""
    return {"data": {"id": task_id, "cancelled": True}}
