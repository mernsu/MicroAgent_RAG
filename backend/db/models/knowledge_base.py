"""KnowledgeBase ORM 模型 —— 知识库元数据表，底层与 ChromaDB Collection 一一映射。"""

from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.db.base import Base, TimestampMixin


class KnowledgeBaseModel(Base, TimestampMixin):
    """知识库实体。

    每个知识库在 ChromaDB 中对应一个 Collection（命名约定：kb_{id}），
    关系型层仅存储业务元数据，向量层负责语义检索。
    """

    __tablename__ = "knowledge_bases"

    name: Mapped[str] = mapped_column(String(200), unique=True, nullable=False, comment="知识库名称，全局唯一")
    description: Mapped[str] = mapped_column(Text, default="", comment="知识库描述")
    embedding_model: Mapped[str] = mapped_column(
        String(100), default="text-embedding-3-small", comment="用户选定的 Embedding 模型标识"
    )
    doc_count: Mapped[int] = mapped_column(Integer, default=0, comment="已索引文档数量")
    chunk_count: Mapped[int] = mapped_column(Integer, default=0, comment="向量块总数")
    total_size_bytes: Mapped[int] = mapped_column(Integer, default=0, comment="原始文档累计大小（字节）")
    status: Mapped[str] = mapped_column(
        String(20), default="active", comment="状态：active | indexing | error"
    )

    @property
    def collection_name(self) -> str:
        """约定式 Collection 命名 —— 统一前缀隔离，避免与其他来源的 Collection 冲突。"""
        return f"kb_{self.id}"

    @property
    def vector_store_key(self) -> str:
        """外部通过此 key 定位 ChromaDB Collection。"""
        return self.collection_name
