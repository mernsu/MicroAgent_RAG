"""知识库 Pydantic Schema —— 请求校验与响应序列化。"""

from datetime import datetime

from pydantic import BaseModel, Field


class KnowledgeBaseCreate(BaseModel):
    """创建知识库请求体。"""

    name: str = Field(..., min_length=1, max_length=200, description="知识库名称，全局唯一")
    description: str = Field(default="", max_length=2000, description="知识库描述")
    embedding_model: str = Field(
        default="text-embedding-3-small", description="Embedding 模型标识，由前端下拉框选择"
    )


class KnowledgeBaseUpdate(BaseModel):
    """更新知识库请求体 —— 仅更新元数据，不影响已索引的向量数据。"""

    name: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = Field(None, max_length=2000)
    embedding_model: str | None = Field(None, min_length=1, max_length=100)


class KnowledgeBaseSummary(BaseModel):
    """知识库摘要 —— 用于列表展示。"""

    id: str
    name: str
    description: str
    embedding_model: str
    doc_count: int
    status: str
    created_at: datetime
    updated_at: datetime


class KnowledgeBaseResponse(BaseModel):
    """知识库详情响应 —— 含完整元数据与统计信息。"""

    id: str
    name: str
    description: str
    embedding_model: str
    doc_count: int
    chunk_count: int
    total_size_bytes: int
    status: str
    created_at: datetime
    updated_at: datetime


class KnowledgeBaseListResponse(BaseModel):
    """知识库分页列表响应。"""

    data: list[KnowledgeBaseSummary]
    pagination: dict
