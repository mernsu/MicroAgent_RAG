"""Agent 相关 Pydantic 模型 —— 请求体和响应体。"""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field

from backend.models.knowledge_base import KnowledgeBaseSummary


class AgentStatus(str, Enum):
    ACTIVE = "active"
    IDLE = "idle"
    OFFLINE = "offline"


class AgentCreate(BaseModel):
    """创建 Agent 请求。"""

    name: str = Field(..., min_length=1, max_length=100, description="Agent 名称")
    description: str = Field(default="", max_length=500, description="Agent 描述")
    agent_type: str = Field(default="general", description="Agent 类型标识（general | rag | code_reviewer）")
    config: dict = Field(default_factory=dict, description="Agent 自定义配置（LLM 参数等）")
    knowledge_base_ids: list[str] = Field(
        default_factory=list, description="绑定的知识库 ID 列表"
    )


class AgentUpdate(BaseModel):
    """更新 Agent 请求。"""

    name: str | None = Field(None, min_length=1, max_length=100)
    description: str | None = Field(None, max_length=500)
    config: dict | None = None
    status: AgentStatus | None = None
    knowledge_base_ids: list[str] | None = Field(None, description="绑定的知识库 ID 列表（全量替换）")


class AgentResponse(BaseModel):
    """Agent 详情响应。"""

    id: str
    name: str
    description: str
    agent_type: str
    status: AgentStatus
    config: dict
    knowledge_bases: list[KnowledgeBaseSummary] = []
    task_count: int = 0
    created_at: datetime
    updated_at: datetime


class AgentSummary(BaseModel):
    """Agent 列表摘要响应。"""

    id: str
    name: str
    description: str
    agent_type: str
    status: AgentStatus
    task_count: int
    created_at: datetime
