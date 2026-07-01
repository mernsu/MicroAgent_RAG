"""KnowledgeBase Repository —— 知识库数据访问层，封装 CRUD 与聚合查询。"""

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.db.models.knowledge_base import KnowledgeBaseModel
from backend.db.models.document import DocumentModel
from backend.db.repositories.base import BaseRepository


class KnowledgeBaseRepository(BaseRepository[KnowledgeBaseModel]):
    """知识库 Repository，含关联的 Document 聚合统计方法。"""

    model = KnowledgeBaseModel

    def __init__(self, session: AsyncSession):
        super().__init__(session)

    async def get_by_name(self, name: str) -> KnowledgeBaseModel | None:
        """按名称精确查找 —— 创建时用于唯一性校验。"""
        stmt = select(KnowledgeBaseModel).where(KnowledgeBaseModel.name == name)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_with_docs(
        self, kb_id: str
    ) -> KnowledgeBaseModel | None:
        """获取知识库详情，同时预加载关联文档列表以避免 N+1。"""
        stmt = (
            select(KnowledgeBaseModel)
            .options(selectinload(KnowledgeBaseModel.documents))
            .where(KnowledgeBaseModel.id == kb_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_all(
        self, page: int = 1, size: int = 20, **filters: Any
    ) -> tuple[list[KnowledgeBaseModel], int]:
        """分页列出知识库，按创建时间降序。"""
        query = select(KnowledgeBaseModel)
        for field, value in filters.items():
            if value is not None and hasattr(KnowledgeBaseModel, field):
                query = query.where(getattr(KnowledgeBaseModel, field) == value)

        count_query = select(func.count()).select_from(query.subquery())
        total = (await self.session.execute(count_query)).scalar() or 0

        query = query.order_by(KnowledgeBaseModel.created_at.desc())
        query = query.offset((page - 1) * size).limit(size)
        result = await self.session.execute(query)
        items = list(result.scalars().all())

        return items, total

    async def increment_doc_count(self, kb_id: str, chunk_count: int, size_bytes: int) -> None:
        """文档索引成功后更新聚合计数器（原子增量操作）。"""
        stmt = select(KnowledgeBaseModel).where(KnowledgeBaseModel.id == kb_id)
        result = await self.session.execute(stmt)
        kb = result.scalar_one_or_none()
        if kb:
            kb.doc_count += 1
            kb.chunk_count += chunk_count
            kb.total_size_bytes += size_bytes
            await self.session.flush()

    async def decrement_doc_count(self, kb_id: str, chunk_count: int, size_bytes: int) -> None:
        """文档删除后递减聚合计数器。"""
        stmt = select(KnowledgeBaseModel).where(KnowledgeBaseModel.id == kb_id)
        result = await self.session.execute(stmt)
        kb = result.scalar_one_or_none()
        if kb:
            kb.doc_count = max(0, kb.doc_count - 1)
            kb.chunk_count = max(0, kb.chunk_count - chunk_count)
            kb.total_size_bytes = max(0, kb.total_size_bytes - size_bytes)
            await self.session.flush()
