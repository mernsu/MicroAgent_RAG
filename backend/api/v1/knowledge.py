"""知识库 API 端点 —— KB CRUD + 文档子资源 + 语义搜索。

路由结构（RESTful 嵌套）：
  /api/v1/knowledge-bases             KB 列表 + 创建
  /api/v1/knowledge-bases/{id}        KB 详情 + 更新 + 删除
  /api/v1/knowledge-bases/{id}/documents  文档列表 + 上传
  /api/v1/knowledge-bases/{id}/search     语义搜索
  /api/v1/knowledge-bases/documents/{id}  文档删除
"""

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.session import get_db
from backend.models.knowledge import (
    DocumentListResponse,
    DocumentResponse,
    SearchQuery,
    SearchResponse,
)
from backend.models.knowledge_base import (
    KnowledgeBaseCreate,
    KnowledgeBaseListResponse,
    KnowledgeBaseResponse,
    KnowledgeBaseUpdate,
)
from backend.services.document_service import DocumentService
from backend.services.knowledge_base_service import KnowledgeBaseService
from backend.services.rag_service import RAGService

router = APIRouter(prefix="/knowledge-bases", tags=["知识库"])

# --------------------------------------------------------------------------- #
#  KnowledgeBase CRUD                                                        #
# --------------------------------------------------------------------------- #


@router.get("", response_model=KnowledgeBaseListResponse)
async def list_knowledge_bases(
    page: int = 1,
    size: int = 20,
    status: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """分页获取知识库列表，支持按 status 筛选。"""
    service = KnowledgeBaseService(db)
    return await service.list_kb(page=page, size=size, status=status)


@router.post("", response_model=KnowledgeBaseResponse, status_code=201)
async def create_knowledge_base(
    data: KnowledgeBaseCreate,
    db: AsyncSession = Depends(get_db),
):
    """创建知识库 —— 双写 SQLite 元数据 + ChromaDB Collection。"""
    service = KnowledgeBaseService(db)
    return await service.create(data)


@router.get("/{kb_id}", response_model=KnowledgeBaseResponse)
async def get_knowledge_base(
    kb_id: str,
    db: AsyncSession = Depends(get_db),
):
    """获取知识库详情（元数据 + 统计信息）。"""
    service = KnowledgeBaseService(db)
    return await service.get(kb_id)


@router.put("/{kb_id}", response_model=KnowledgeBaseResponse)
async def update_knowledge_base(
    kb_id: str,
    data: KnowledgeBaseUpdate,
    db: AsyncSession = Depends(get_db),
):
    """更新知识库元数据。"""
    service = KnowledgeBaseService(db)
    return await service.update(kb_id, data)


@router.delete("/{kb_id}", status_code=204)
async def delete_knowledge_base(
    kb_id: str,
    db: AsyncSession = Depends(get_db),
):
    """删除知识库 —— 先 ChromaDB 后 SQLite。"""
    service = KnowledgeBaseService(db)
    await service.delete(kb_id)


# --------------------------------------------------------------------------- #
#  Document sub-resource                                                     #
# --------------------------------------------------------------------------- #


@router.get("/{kb_id}/documents", response_model=DocumentListResponse)
async def list_documents(
    kb_id: str,
    page: int = 1,
    size: int = 20,
    db: AsyncSession = Depends(get_db),
):
    """分页获取知识库下的文档列表。"""
    doc_service = DocumentService(db)
    items, total = await doc_service.list_documents(kb_id, page=page, size=size)
    return DocumentListResponse(
        data=items,
        pagination={
            "page": page,
            "size": size,
            "total": total,
            "pages": (total + size - 1) // size if size > 0 else 0,
        },
    )


@router.post("/{kb_id}/documents", response_model=DocumentResponse, status_code=201)
async def upload_document(
    kb_id: str,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """上传文档到知识库并触发索引管线。

    处理流程：解析文件 → 文本分块 → Embedding → 写入 ChromaDB → 更新元数据。
    支持 .txt .md .py .json .yaml .pdf 等格式。
    """
    content = await file.read()
    doc_service = DocumentService(db)
    return await doc_service.upload(
        kb_id=kb_id,
        filename=file.filename or "untitled",
        content=content,
        mime_type=file.content_type or "text/plain",
    )


@router.delete("/documents/{document_id}", status_code=204)
async def delete_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
):
    """删除文档 —— 同时移除 ChromaDB chunks 和 SQLite 记录。"""
    doc_service = DocumentService(db)
    await doc_service.delete(document_id)


# --------------------------------------------------------------------------- #
#  Semantic Search                                                           #
# --------------------------------------------------------------------------- #


@router.post("/{kb_id}/search", response_model=SearchResponse)
async def search_knowledge_base(
    kb_id: str,
    query: SearchQuery,
    db: AsyncSession = Depends(get_db),
):
    """在指定知识库内执行语义搜索。

    支持跨知识库检索（由前端传入 knowledge_base_ids 列表）和相似度阈值过滤。
    """
    import time

    start = time.perf_counter()

    # 确定检索的 Collection 名称
    if query.knowledge_base_ids:
        kb_service = KnowledgeBaseService(db)
        collection_names = []
        for kid in query.knowledge_base_ids:
            try:
                kb = await kb_service.get(kid)
                collection_names.append(f"kb_{kb.id}")
            except Exception:
                continue
    else:
        # 未指定则仅在当前 KB 内搜索
        kb_service = KnowledgeBaseService(db)
        kb = await kb_service.get(kb_id)
        collection_names = [f"kb_{kb.id}"]

    rag = RAGService()
    results = await rag.search(
        query=query.query,
        collection_names=collection_names,
        top_k=query.top_k,
        score_threshold=query.score_threshold,
    )

    took_ms = (time.perf_counter() - start) * 1000

    return SearchResponse(data=results, query=query.query, took_ms=round(took_ms, 2))
