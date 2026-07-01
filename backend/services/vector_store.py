"""VectorStore —— ChromaDB 向量存储封装层。

将 ChromaDB PersistentClient 包装为业务无关的向量存储原语，
上层服务（RAGService、KnowledgeBaseService）通过此层操作向量数据。
"""

import chromadb
from chromadb.api.types import EmbeddingFunction

from backend.core.config import settings


class VectorStore:
    """ChromaDB 嵌入式客户端封装。

    使用 PersistentClient 模式，向量数据持久化到本地磁盘（settings.CHROMA_HOST 指定路径），
    无需独立服务进程。
    """

    def __init__(self, persist_directory: str | None = None):
        self._persist_dir = persist_directory or settings.CHROMA_PERSIST_DIR
        self._client = chromadb.PersistentClient(path=self._persist_dir)

    def create_collection(self, name: str, embedding_function: EmbeddingFunction | None = None) -> None:
        """创建向量集合。

        Args:
            name: Collection 名称，使用 kb_{id} 约定命名。
            embedding_function: 可选的 Embedding 函数，若为 None 则在索引时指定。

        Raises:
            ValueError: Collection 已存在时抛出。
        """
        # get_or_create 内部有竞态风险，显式检查后创建
        existing = [c.name for c in self._client.list_collections()]
        if name in existing:
            raise ValueError(f"Collection '{name}' 已存在")
        self._client.create_collection(
            name=name,
            embedding_function=embedding_function,
            metadata={"hnsw:space": "cosine"},
        )

    def delete_collection(self, name: str) -> None:
        """删除向量集合及其所有数据。

        幂等操作：若 Collection 不存在则不报错。
        """
        try:
            self._client.delete_collection(name=name)
        except ValueError:
            # ChromaDB 对不存在的 collection 抛出 ValueError
            pass

    def get_collection(self, name: str):
        """获取 Collection 实例，用于后续的索引和检索操作。"""
        return self._client.get_collection(name=name)

    def list_collection_names(self) -> list[str]:
        """列出所有 Collection 名称。"""
        return [c.name for c in self._client.list_collections()]

    def collection_exists(self, name: str) -> bool:
        """检查 Collection 是否存在。"""
        return name in self.list_collection_names()


# 全局单例 —— 应用生命周期内复用同一个 PersistentClient 连接
vector_store = VectorStore()
