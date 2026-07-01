"""MicroAgent 后端入口 —— FastAPI 应用工厂。

启动方式（两种等价）：
  1. 项目根目录:  uvicorn backend.main:app --reload
  2. backend 目录: python main.py

启动时自动创建所有数据库表（DDL），后续可替换为 Alembic 迁移方案。
"""

import os
import sys

# 确保项目根目录在 sys.path 中，支持从 backend/ 目录内直接运行
_project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.v1.router import router as v1_router
from backend.core.config import settings
from backend.core.exceptions import AppException
from backend.core.exception_handlers import app_exception_handler
from backend.db.init_db import init_database
from backend.db.session import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理：启动时初始化 DB schema，关闭时释放连接池。"""
    await init_database(engine)
    yield
    await engine.dispose()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局异常处理
app.add_exception_handler(AppException, app_exception_handler)

# 挂载 v1 API 路由
app.include_router(v1_router)

# --------------------------------------------------------------------------- #
#  直接运行入口                                                               #
# --------------------------------------------------------------------------- #
if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
