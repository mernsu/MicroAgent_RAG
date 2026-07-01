"""任务相关 Pydantic 模型。"""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskResponse(BaseModel):
    """任务响应。"""

    id: str
    agent_id: str | None = None
    type: str
    status: TaskStatus
    result: dict | None = None
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime
