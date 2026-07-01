"""v1 API 路由聚合 —— 将所有子路由挂载到 /api/v1 前缀下。"""

from fastapi import APIRouter

from backend.api.v1 import agents, conversations, knowledge, tasks, health

router = APIRouter(prefix="/api/v1")

router.include_router(health.router, tags=["健康检查"])
router.include_router(agents.router, tags=["Agent 管理"])
router.include_router(conversations.router, tags=["对话管理"])
router.include_router(knowledge.router, tags=["知识库"])
router.include_router(tasks.router, tags=["任务管理"])
