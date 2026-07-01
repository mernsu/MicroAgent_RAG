"""对话相关 Pydantic 模型。"""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL = "tool"


class ConversationCreate(BaseModel):
    """创建对话请求。"""

    title: str = Field(default="新对话", max_length=200)
    agent_id: str | None = None


class MessageCreate(BaseModel):
    """发送消息请求。"""

    content: str = Field(..., min_length=1)
    attachments: list[str] = Field(default_factory=list)


class MessageResponse(BaseModel):
    """消息响应。"""

    id: str
    conversation_id: str
    role: MessageRole
    content: str
    tokens_used: int = 0
    created_at: datetime


class ConversationResponse(BaseModel):
    """对话详情响应。"""

    id: str
    title: str
    agent_id: str | None
    message_count: int
    created_at: datetime
    updated_at: datetime
