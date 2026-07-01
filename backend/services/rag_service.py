"""RAGService —— 检索增强生成管线。

编排文档摄取全流程：
  Parse → Chunk（RecursiveCharacterTextSplitter）→ Embed → Index（ChromaDB）

检索流程：
  Embed Query → Vector Search（cosine similarity）→ Score Filter → Rank → Return

ChromaDB 中每条的 metadata 记录来源信息以实现引用溯源（provenance tracing）。
"""

from langchain_text_splitters import RecursiveCharacterTextSplitter

from backend.core.config import settings
from backend.models.knowledge import SearchResult
from backend.services.embedding_service import embedding_service
from backend.services.vector_store import vector_store


class RAGService:
    """RAG 管线服务，负责文档索引和语义检索。"""

    def __init__(self):
        self._text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            separators=["\n\n", "\n", "。", "！", "？", "；", " ", ""],
            length_function=len,
        )

    # ------------------------------------------------------------------ #
    #  Document Indexing                                                  #
    # ------------------------------------------------------------------ #

    async def index_document(
        self,
        content: bytes,
        filename: str,
        document_id: str,
        collection_name: str,
    ) -> dict:
        """将文档分块、向量化并写入 ChromaDB Collection。

        Args:
            content: 原始文件字节。
            filename: 原始文件名（存于 metadata 中以备溯源）。
            document_id: DB 中的 Document ID，作为 ChromaDB 每条 chunk 的来源标识。
            collection_name: 目标 Collection 名（kb_{kb_id}）。

        Returns:
            {"chunk_count": int, "collection_name": str}
        """
        text = self._parse_text(content, filename)
        chunks = self._text_splitter.split_text(text)
        if not chunks:
            return {"chunk_count": 0, "collection_name": collection_name}

        # 生成 Embedding 向量
        embeddings = await embedding_service.embed_documents(chunks)

        # 构建 ChromaDB 记录（id、document、embedding、metadata）
        collection = vector_store.get_collection(collection_name)
        chunk_ids = [f"{document_id}_chunk_{i}" for i in range(len(chunks))]
        metadatas = [
            {
                "document_id": document_id,
                "filename": filename,
                "chunk_index": i,
                "chunk_total": len(chunks),
            }
            for i in range(len(chunks))
        ]

        collection.add(
            ids=chunk_ids,
            documents=chunks,
            embeddings=embeddings,
            metadatas=metadatas,
        )

        return {
            "chunk_count": len(chunks),
            "collection_name": collection_name,
        }

    # ------------------------------------------------------------------ #
    #  Semantic Retrieval                                                 #
    # ------------------------------------------------------------------ #

    async def search(
        self,
        query: str,
        collection_names: list[str],
        top_k: int = 5,
        score_threshold: float = 0.0,
    ) -> list[SearchResult]:
        """跨多个 Collection 的语义检索。

        Args:
            query: 用户查询文本。
            collection_names: 待检索的 Collection 名称列表。
            top_k: 每个 Collection 返回的最大结果数。
            score_threshold: 余弦相似度最低阈值（0~1）。

        Returns:
            SearchResult 列表，按相似度降序排列。
        """
        if not collection_names:
            return []

        query_embedding = await embedding_service.embed_query(query)

        all_results: list[SearchResult] = []

        for col_name in collection_names:
            try:
                collection = vector_store.get_collection(col_name)
            except Exception:
                continue

            chroma_results = collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                include=["documents", "metadatas", "distances"],
            )

            # ChromaDB query 返回的是列表的列表（外层是 query 批次）
            docs = chroma_results.get("documents", [[]])[0]
            metas = chroma_results.get("metadatas", [[]])[0]
            distances = chroma_results.get("distances", [[]])[0]

            for doc, meta, dist in zip(docs, metas, distances):
                # ChromaDB cosine distance → similarity：
                #   distance ∈ [0, 2]，similarity = 1 - distance/2
                score = 1.0 - (dist / 2.0)
                if score < score_threshold:
                    continue
                all_results.append(
                    SearchResult(
                        content=doc,
                        metadata=meta or {},
                        score=round(score, 4),
                        document_id=meta.get("document_id") if meta else None,
                        knowledge_base_id=col_name,
                    )
                )

        # 按相似度降序排列
        all_results.sort(key=lambda r: r.score, reverse=True)
        return all_results[:top_k]

    # ------------------------------------------------------------------ #
    #  Document Deletion                                                  #
    # ------------------------------------------------------------------ #

    def delete_document(self, document_id: str, collection_name: str) -> None:
        """从 ChromaDB Collection 中删除指定文档的所有 chunk。

        ChromaDB 支持按 metadata filter 批量删除。
        """
        try:
            collection = vector_store.get_collection(collection_name)
            collection.delete(where={"document_id": document_id})
        except Exception:
            # 幂等 —— Collection 不存在或 chunks 已删除均不报错
            pass

    # ------------------------------------------------------------------ #
    #  Internal helpers                                                   #
    # ------------------------------------------------------------------ #

    def _parse_text(self, content: bytes, filename: str) -> str:
        """从字节内容中提取纯文本。

        按文件扩展名路由到对应解析器，当前支持：
          - .txt / .md / .py / .json / .yaml 等纯文本格式
          - .pdf  基础提取（建议生产环境引入 PyPDF2 或 pymupdf）
        """
        text = content.decode("utf-8", errors="replace")

        # PDF basic extraction —— look for text between stream/endstream
        if filename.lower().endswith(".pdf"):
            text = self._extract_pdf_text(content)

        return text

    def _extract_pdf_text(self, content: bytes) -> str:
        """PDF 文本的简单提取。

        此为 fallback 实现，仅处理未压缩的文本流。
        生产环境建议替换为 PyMuPDF（fitz）或 pypdf 以获得完整 PDF 支持。
        """
        text = content.decode("latin-1", errors="replace")
        import re

        # 尝试提取 stream 对象中的文本
        streams = re.findall(rb"stream\n(.*?)\nendstream", content, re.DOTALL)
        parts = []
        for s in streams:
            try:
                parts.append(s.decode("utf-8", errors="replace"))
            except Exception:
                continue
        return "\n".join(parts) if parts else text
