"""DocumentService —— 文档生命周期管理。

协调文档的上传 → 索引 → 元数据持久化 → 删除全流程，
涉及 SQLite（DocumentModel）、ChromaDB（向量数据）和 KnowledgeBase 聚合计数的三方联动。
"""

from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.exceptions import (
    DocumentNotFoundError,
    KnowledgeBaseNotFoundError,
)
from backend.db.models.document import DocumentModel
from backend.db.models.knowledge_base import KnowledgeBaseModel
from backend.db.repositories.knowledge_base import KnowledgeBaseRepository
from backend.models.knowledge import DocumentResponse
from backend.services.rag_service import RAGService


class DocumentService:
    """文档管理服务。"""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.kb_repo = KnowledgeBaseRepository(session)
        self.rag = RAGService()

    async def upload(
        self,
        kb_id: str,
        filename: str,
        content: bytes,
        mime_type: str = "text/plain",
    ) -> DocumentResponse:
        """上传文档并触发索引管线。

        Flow:
          1. 验证知识库存在
          2. 创建 DocumentModel 记录（status=pending）
          3. 获取 Collection 名称（kb_{kb_id}）
          4. 调用 RAGService 执行 Parse → Chunk → Embed → ChromaDB 写入
          5. 更新 DocumentModel（status=ready, chunk_count）
          6. 更新 KnowledgeBaseModel 聚合计数器
        """
        kb = await self.kb_repo.get_by_id(kb_id)
        if not kb:
            raise KnowledgeBaseNotFoundError(f"知识库 {kb_id} 不存在")

        # 创建文档元数据记录
        doc = DocumentModel(
            filename=filename,
            knowledge_base_id=kb_id,
            size_bytes=len(content),
            status="indexing",
            mime_type=mime_type,
        )
        self.session.add(doc)
        await self.session.flush()

        # 执行索引管线
        try:
            result = await self.rag.index_document(
                content=content,
                filename=filename,
                document_id=doc.id,
                collection_name=kb.collection_name,
            )
        except Exception as exc:
            doc.status = "failed"
            doc.error_message = str(exc)
            await self.session.flush()
            return _doc_to_response(doc)

        # 更新文档状态
        doc.status = "ready"
        doc.chunk_count = result["chunk_count"]
        await self.session.flush()

        # 更新知识库聚合计数器
        await self.kb_repo.increment_doc_count(
            kb_id=kb_id,
            chunk_count=result["chunk_count"],
            size_bytes=len(content),
        )

        return _doc_to_response(doc)

    async def list_documents(
        self, kb_id: str, page: int = 1, size: int = 20
    ) -> tuple[list[DocumentResponse], int]:
        """分页获取知识库下的文档列表。"""
        from sqlalchemy import func, select

        query = select(DocumentModel).where(DocumentModel.knowledge_base_id == kb_id)
        count_q = select(func.count()).select_from(query.subquery())
        total = (await self.session.execute(count_q)).scalar() or 0

        query = query.order_by(DocumentModel.created_at.desc())
        query = query.offset((page - 1) * size).limit(size)
        result = await self.session.execute(query)
        docs = list(result.scalars().all())

        return [_doc_to_response(d) for d in docs], total

    async def get_document(self, document_id: str) -> DocumentResponse:
        """获取单个文档元数据。"""
        doc = await self.session.get(DocumentModel, document_id)
        if not doc:
            raise DocumentNotFoundError(f"文档 {document_id} 不存在")
        return _doc_to_response(doc)

    async def delete(self, document_id: str) -> None:
        """删除文档 —— SQLite 记录 + ChromaDB chunks + 更新 KB 计数器。

        采用 先删向量 后删记录 的顺序，失败时保留 DB 记录用于重试。
        """
        doc = await self.session.get(DocumentModel, document_id)
        if not doc:
            raise DocumentNotFoundError(f"文档 {document_id} 不存在")

        kb = await self.kb_repo.get_by_id(doc.knowledge_base_id)

        # 删除 ChromaDB 中该文档的所有 chunk
        if kb:
            self.rag.delete_document(document_id, kb.collection_name)

        # 递减知识库计数器
        await self.kb_repo.decrement_doc_count(
            kb_id=doc.knowledge_base_id,
            chunk_count=doc.chunk_count,
            size_bytes=doc.size_bytes,
        )

        # 删除 SQLite 记录
        await self.session.delete(doc)
        await self.session.flush()


def _doc_to_response(doc: DocumentModel) -> DocumentResponse:
    return DocumentResponse(
        id=doc.id,
        filename=doc.filename,
        knowledge_base_id=doc.knowledge_base_id,
        chunk_count=doc.chunk_count,
        size_bytes=doc.size_bytes,
        status=doc.status,
        mime_type=doc.mime_type,
        created_at=doc.created_at,
    )
