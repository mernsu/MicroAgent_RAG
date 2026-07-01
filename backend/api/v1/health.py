"""健康检查接口。"""

from datetime import datetime, timezone

from fastapi import APIRouter

from backend.core.config import settings

router = APIRouter()


@router.get("/health")
async def health_check():
    return {
        "status": "ok",
        "version": settings.APP_VERSION,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
