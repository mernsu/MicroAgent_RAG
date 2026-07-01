"""Document ORM 模型 —— 记录已索引文档的元数据，外键关联知识库。"""

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.db.base import Base, TimestampMixin


class DocumentModel(Base, TimestampMixin):
    """已索引文档的元数据记录。

    文档原始内容经分块（chunking）→ Embedding 后存入 ChromaDB，
    本表仅记录文档级元信息，向量数据在 ChromaDB 中管理。
    """

    __tablename__ = "documents"

    filename: Mapped[str] = mapped_column(String(255), nullable=False, comment="原始文件名")
    knowledge_base_id: Mapped[str] = mapped_column(
        ForeignKey("knowledge_bases.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="所属知识库 ID",
    )
    chunk_count: Mapped[int] = mapped_column(Integer, default=0, comment="分块数量")
    size_bytes: Mapped[int] = mapped_column(Integer, default=0, comment="原始文件大小（字节）")
    status: Mapped[str] = mapped_column(
        String(20), default="pending", comment="状态：pending | indexing | ready | failed"
    )
    mime_type: Mapped[str] = mapped_column(
        String(100), default="text/plain", comment="文件 MIME 类型"
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True, comment="索引失败时的错误信息")

    # ORM 关系（仅用于导航，不参与业务逻辑）
    knowledge_base = relationship("KnowledgeBaseModel", backref="documents")
