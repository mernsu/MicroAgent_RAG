"""对话管理 API —— 对话列表/详情/删除 + 消息历史。"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.session import get_db
from backend.models.common import PaginatedResponse
from backend.models.conversation import (
    ConversationCreate,
    ConversationResponse,
    MessageResponse,
)
from backend.services.conversation_service import ConversationService

router = APIRouter(prefix="/conversations", tags=["对话管理"])


@router.get("", response_model=PaginatedResponse[ConversationResponse])
async def list_conversations(
    agent_id: str | None = None,
    page: int = 1,
    size: int = 20,
    db: AsyncSession = Depends(get_db),
):
    """获取对话列表，支持按 Agent 筛选。"""
    service = ConversationService(db)
    items, total = await service.list_conversations(
        agent_id=agent_id, page=page, size=size
    )
    return PaginatedResponse(
        data=items,
        pagination={
            "page": page,
            "size": size,
            "total": total,
            "pages": (total + size - 1) // size if size > 0 else 0,
        },
    )


@router.post("", response_model=ConversationResponse, status_code=201)
async def create_conversation(
    data: ConversationCreate,
    db: AsyncSession = Depends(get_db),
):
    """创建新对话。"""
    service = ConversationService(db)
    return await service.create_conversation(
        title=data.title, agent_id=data.agent_id
    )


@router.get("/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db),
):
    """获取对话详情。"""
    service = ConversationService(db)
    return await service.get_conversation(conversation_id)


@router.delete("/{conversation_id}", status_code=204)
async def delete_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db),
):
    """删除对话及其全部消息（CASCADE）。"""
    service = ConversationService(db)
    await service.delete_conversation(conversation_id)


@router.get("/{conversation_id}/messages", response_model=PaginatedResponse[MessageResponse])
async def list_messages(
    conversation_id: str,
    page: int = 1,
    size: int = 50,
    db: AsyncSession = Depends(get_db),
):
    """获取对话的消息历史（按时间正序分页）。"""
    service = ConversationService(db)
    items, total = await service.list_messages(
        conversation_id, page=page, size=size
    )
    return PaginatedResponse(
        data=items,
        pagination={
            "page": page,
            "size": size,
            "total": total,
            "pages": (total + size - 1) // size if size > 0 else 0,
        },
    )
