"""ConversationService —— 对话与消息持久化管理。"""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.exceptions import ConversationNotFoundError
from backend.db.models.conversation import ConversationModel, MessageModel
from backend.models.conversation import ConversationResponse, MessageResponse


class ConversationService:
    """对话管理服务 —— CRUD + 消息历史。"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_conversations(
        self, agent_id: str | None = None, page: int = 1, size: int = 20,
    ) -> tuple[list[ConversationResponse], int]:
        query = select(ConversationModel)
        if agent_id:
            query = query.where(ConversationModel.agent_id == agent_id)

        count_q = select(func.count()).select_from(query.subquery())
        total = (await self.session.execute(count_q)).scalar() or 0

        query = query.order_by(ConversationModel.updated_at.desc())
        query = query.offset((page - 1) * size).limit(size)
        result = await self.session.execute(query)
        items = list(result.scalars().all())

        responses = [
            ConversationResponse(
                id=item.id,
                title=item.title,
                agent_id=item.agent_id,
                message_count=item.message_count,
                created_at=item.created_at,
                updated_at=item.updated_at,
            )
            for item in items
        ]
        return responses, total

    async def create_conversation(
        self, title: str = "新对话", agent_id: str | None = None,
    ) -> ConversationResponse:
        conv = ConversationModel(title=title, agent_id=agent_id)
        self.session.add(conv)
        await self.session.flush()
        return ConversationResponse(
            id=conv.id,
            title=conv.title,
            agent_id=conv.agent_id,
            message_count=0,
            created_at=conv.created_at,
            updated_at=conv.updated_at,
        )

    async def get_conversation(self, conversation_id: str) -> ConversationResponse:
        conv = await self.session.get(ConversationModel, conversation_id)
        if not conv:
            raise ConversationNotFoundError(f"对话 {conversation_id} 不存在")
        return ConversationResponse(
            id=conv.id,
            title=conv.title,
            agent_id=conv.agent_id,
            message_count=conv.message_count,
            created_at=conv.created_at,
            updated_at=conv.updated_at,
        )

    async def delete_conversation(self, conversation_id: str) -> None:
        conv = await self.session.get(ConversationModel, conversation_id)
        if not conv:
            raise ConversationNotFoundError(f"对话 {conversation_id} 不存在")
        await self.session.delete(conv)
        await self.session.flush()

    async def list_messages(
        self, conversation_id: str, page: int = 1, size: int = 50,
    ) -> tuple[list[MessageResponse], int]:
        query = (
            select(MessageModel)
            .where(MessageModel.conversation_id == conversation_id)
        )
        count_q = select(func.count()).select_from(query.subquery())
        total = (await self.session.execute(count_q)).scalar() or 0

        query = query.order_by(MessageModel.created_at.asc())
        query = query.offset((page - 1) * size).limit(size)
        result = await self.session.execute(query)
        items = list(result.scalars().all())

        responses = [
            MessageResponse(
                id=item.id,
                conversation_id=item.conversation_id,
                role=item.role,
                content=item.content,
                tokens_used=item.tokens_used,
                created_at=item.created_at,
            )
            for item in items
        ]
        return responses, total
