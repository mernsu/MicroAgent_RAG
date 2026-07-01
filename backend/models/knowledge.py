"""文档与检索相关 Pydantic 模型。"""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class DocumentStatus(str, Enum):
    PENDING = "pending"
    INDEXING = "indexing"
    READY = "ready"
    FAILED = "failed"


class DocumentResponse(BaseModel):
    """文档元数据响应。"""

    id: str
    filename: str
    knowledge_base_id: str
    chunk_count: int
    size_bytes: int
    status: DocumentStatus
    mime_type: str
    created_at: datetime


class DocumentListResponse(BaseModel):
    """文档分页列表响应。"""

    data: list[DocumentResponse]
    pagination: dict


class SearchQuery(BaseModel):
    """语义搜索请求 —— 支持跨知识库检索。"""

    query: str = Field(..., min_length=1, description="搜索查询文本")
    top_k: int = Field(default=5, ge=1, le=50, description="返回结果数量")
    knowledge_base_ids: list[str] = Field(
        default_factory=list, description="限定搜索的知识库 ID 列表，为空则搜索所有"
    )
    score_threshold: float = Field(
        default=0.0, ge=0.0, le=1.0, description="相似度最低阈值，低于此分数的结果将被过滤"
    )


class SearchResult(BaseModel):
    """单条语义搜索结果。"""

    content: str = Field(..., description="匹配的文档片段内容")
    metadata: dict = Field(default_factory=dict, description="源文档元数据（文件名、页码等）")
    score: float = Field(..., description="余弦相似度分数")
    document_id: str | None = Field(None, description="来源文档 ID")
    knowledge_base_id: str | None = Field(None, description="来源知识库 ID")


class SearchResponse(BaseModel):
    """语义搜索响应。"""

    data: list[SearchResult]
    query: str
    took_ms: float = Field(..., description="检索耗时（毫秒）")
