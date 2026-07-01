"""Agent Repository —— Agent 数据访问层，含知识库关联查询。"""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.db.models.agent import AgentModel
from backend.db.repositories.base import BaseRepository


class AgentRepository(BaseRepository[AgentModel]):
    """Agent Repository —— CRUD + 关联查询。"""

    model = AgentModel

    def __init__(self, session: AsyncSession):
        super().__init__(session)

    async def list_all(
        self, page: int = 1, size: int = 20, agent_type: str | None = None,
    ) -> tuple[list[AgentModel], int]:
        """分页列出 Agent，预加载知识库关联避免 N+1。"""
        query = select(AgentModel).options(selectinload(AgentModel.knowledge_bases))

        if agent_type:
            query = query.where(AgentModel.agent_type == agent_type)

        count_q = select(func.count()).select_from(query.subquery())
        total = (await self.session.execute(count_q)).scalar() or 0

        query = query.order_by(AgentModel.created_at.desc())
        query = query.offset((page - 1) * size).limit(size)
        result = await self.session.execute(query)
        items = list(result.scalars().all())

        return items, total

    async def get_by_id_with_kb(self, agent_id: str) -> AgentModel | None:
        """获取 Agent 详情并预加载关联的知识库。"""
        stmt = (
            select(AgentModel)
            .options(selectinload(AgentModel.knowledge_bases))
            .where(AgentModel.id == agent_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
