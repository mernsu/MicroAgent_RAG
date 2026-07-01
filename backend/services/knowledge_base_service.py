"""KnowledgeBaseService —— 知识库业务逻辑层。

协调 SQLite（元数据）与 ChromaDB（向量存储）的双写操作，
采用 先写 DB 后写 ChromaDB 的策略，失败时通过补偿操作保证一致性。
"""

from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.exceptions import (
    KnowledgeBaseDuplicateError,
    KnowledgeBaseNotFoundError,
    ChromaDBError,
)
from backend.db.models.knowledge_base import KnowledgeBaseModel
from backend.db.repositories.knowledge_base import KnowledgeBaseRepository
from backend.models.knowledge_base import (
    KnowledgeBaseCreate,
    KnowledgeBaseListResponse,
    KnowledgeBaseResponse,
    KnowledgeBaseSummary,
    KnowledgeBaseUpdate,
)
from backend.services.vector_store import vector_store


class KnowledgeBaseService:
    """知识库生命周期管理。

    create/delete 涉及 SQLite + ChromaDB 双写：
    - Create: 先写 DB 获取 ID → 创建 ChromaDB Collection → 失败时回滚 DB 记录
    - Delete: 先删 ChromaDB Collection → 再删 DB 记录 → 失败时仅残留可被清理的孤儿数据
    """

    def __init__(self, session: AsyncSession):
        self.repo = KnowledgeBaseRepository(session)

    async def create(self, data: KnowledgeBaseCreate) -> KnowledgeBaseResponse:
        # Phase 1: 名称唯一性校验
        existing = await self.repo.get_by_name(data.name)
        if existing:
            raise KnowledgeBaseDuplicateError(f"知识库 '{data.name}' 已存在")

        # Phase 2: 写入 SQLite 元数据，获取 ID
        kb = KnowledgeBaseModel(
            name=data.name,
            description=data.description,
            embedding_model=data.embedding_model,
        )
        kb = await self.repo.create(kb)
        collection_name = kb.collection_name

        # Phase 3: 在 ChromaDB 中创建同名 Collection
        try:
            vector_store.create_collection(collection_name)
        except Exception as exc:
            # 补偿操作：回滚已创建的 DB 记录
            await self.repo.delete(kb)
            raise ChromaDBError(f"创建向量集合失败: {exc}") from exc

        return _to_response(kb)

    async def list_kb(
        self, page: int = 1, size: int = 20, status: str | None = None
    ) -> KnowledgeBaseListResponse:
        items, total = await self.repo.list_all(page=page, size=size, status=status)
        summaries = [
            KnowledgeBaseSummary(
                id=item.id,
                name=item.name,
                description=item.description,
                embedding_model=item.embedding_model,
                doc_count=item.doc_count,
                status=item.status,
                created_at=item.created_at,
                updated_at=item.updated_at,
            )
            for item in items
        ]
        return KnowledgeBaseListResponse(
            data=summaries,
            pagination={
                "page": page,
                "size": size,
                "total": total,
                "pages": (total + size - 1) // size if size > 0 else 0,
            },
        )

    async def get(self, kb_id: str) -> KnowledgeBaseResponse:
        kb = await self.repo.get_by_id(kb_id)
        if not kb:
            raise KnowledgeBaseNotFoundError(f"知识库 {kb_id} 不存在")
        return _to_response(kb)

    async def update(self, kb_id: str, data: KnowledgeBaseUpdate) -> KnowledgeBaseResponse:
        kb = await self.repo.get_by_id(kb_id)
        if not kb:
            raise KnowledgeBaseNotFoundError(f"知识库 {kb_id} 不存在")

        if data.name is not None:
            existing = await self.repo.get_by_name(data.name)
            if existing and existing.id != kb_id:
                raise KnowledgeBaseDuplicateError(f"知识库 '{data.name}' 已存在")
            kb.name = data.name
        if data.description is not None:
            kb.description = data.description
        if data.embedding_model is not None:
            kb.embedding_model = data.embedding_model

        kb = await self.repo.update(kb)
        return _to_response(kb)

    async def delete(self, kb_id: str) -> None:
        kb = await self.repo.get_by_id(kb_id)
        if not kb:
            raise KnowledgeBaseNotFoundError(f"知识库 {kb_id} 不存在")

        # Phase 1: 删除 ChromaDB Collection（幂等，不存在也不报错）
        vector_store.delete_collection(kb.collection_name)

        # Phase 2: 删除 SQLite 记录（CASCADE 自动清理 documents 和桥接表）
        await self.repo.delete(kb)


def _to_response(kb: KnowledgeBaseModel) -> KnowledgeBaseResponse:
    return KnowledgeBaseResponse(
        id=kb.id,
        name=kb.name,
        description=kb.description,
        embedding_model=kb.embedding_model,
        doc_count=kb.doc_count,
        chunk_count=kb.chunk_count,
        total_size_bytes=kb.total_size_bytes,
        status=kb.status,
        created_at=kb.created_at,
        updated_at=kb.updated_at,
    )
