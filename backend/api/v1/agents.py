"""Agent 管理 API —— CRUD + RAG 流式对话（SSE）。

SSE 事件类型:
  - event: context   检索到的知识库文档片段（前端可展示引用来源）
  - event: token     LLM 生成的逐 token 输出
  - event: done      对话完成，含 conversation_id 和 message_id
  - event: error     错误信息
"""

import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.session import get_db
from backend.models.agent import AgentCreate, AgentResponse, AgentSummary, AgentUpdate
from backend.models.common import PaginatedResponse
from backend.models.conversation import MessageCreate
from backend.services.agent_service import AgentService

router = APIRouter(prefix="/agents", tags=["Agent 管理"])


@router.get("", response_model=PaginatedResponse[AgentSummary])
async def list_agents(
    page: int = 1,
    size: int = 20,
    agent_type: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """获取 Agent 分页列表，支持按类型筛选。"""
    service = AgentService(db)
    items, pagination = await service.list_agents(
        page=page, size=size, agent_type=agent_type
    )
    return PaginatedResponse(data=items, pagination=pagination)


@router.post("", response_model=AgentResponse, status_code=201)
async def create_agent(
    data: AgentCreate,
    db: AsyncSession = Depends(get_db),
):
    """创建 Agent 并绑定知识库。"""
    service = AgentService(db)
    return await service.create(data)


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: str,
    db: AsyncSession = Depends(get_db),
):
    """获取 Agent 详情，含绑定的知识库列表。"""
    service = AgentService(db)
    return await service.get(agent_id)


@router.put("/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: str,
    data: AgentUpdate,
    db: AsyncSession = Depends(get_db),
):
    """更新 Agent 配置和/或知识库绑定。"""
    service = AgentService(db)
    return await service.update(agent_id, data)


@router.delete("/{agent_id}", status_code=204)
async def delete_agent(
    agent_id: str,
    db: AsyncSession = Depends(get_db),
):
    """删除 Agent（CASCADE 解绑知识库关联）。"""
    service = AgentService(db)
    await service.delete(agent_id)


@router.post("/{agent_id}/chat")
async def chat_with_agent(
    agent_id: str,
    body: MessageCreate,
    conversation_id: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """与 Agent 进行 RAG 增强的流式对话（SSE over POST）。

    请求体: {"content": "用户消息", "attachments": []}
    查询参数: conversation_id（可选，继续已有对话）

    响应: text/event-stream，包含 context / token / done 三种事件。
    """
    service = AgentService(db)

    async def event_stream():
        try:
            async for sse_msg in service.chat_stream(
                agent_id=agent_id,
                message=body.content,
                conversation_id=conversation_id,
            ):
                yield sse_msg
        except Exception as exc:
            yield f"event: error\ndata: {json.dumps({'message': str(exc)})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
