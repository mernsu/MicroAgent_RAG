"""通用模型 —— 分页、错误响应等公共 Pydantic 模型。"""

from typing import Any, Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class PaginationParams(BaseModel):
    """分页请求参数。"""

    page: int = 1
    size: int = 20

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size


class PaginatedResponse(BaseModel, Generic[T]):
    """分页响应封装。"""

    data: list[T]
    pagination: dict[str, int]

    @classmethod
    def of(cls, data: list[T], page: int, size: int, total: int) -> "PaginatedResponse[T]":
        return cls(
            data=data,
            pagination={
                "page": page,
                "size": size,
                "total": total,
                "pages": (total + size - 1) // size if size > 0 else 0,
            },
        )


class ErrorResponse(BaseModel):
    """统一错误响应格式。"""

    code: str
    message: str
    detail: Any = None
