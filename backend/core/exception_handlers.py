"""全局异常处理器 —— 将 AppException 转换为统一的 JSON 错误响应。"""

from fastapi import Request
from fastapi.responses import JSONResponse

from backend.core.exceptions import AppException


async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "detail": exc.detail,
            }
        },
    )
