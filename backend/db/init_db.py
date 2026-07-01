"""数据库初始化 —— 确保所有 ORM 模型被导入注册，并在启动时自动 DDL 建表。

生产环境应使用 Alembic 管理 schema 迁移，此模块仅用于开发阶段快速搭建。
"""

from sqlalchemy.ext.asyncio import AsyncEngine

from backend.db.base import Base

# 显式导入所有模型模块，触发 DeclarativeBase 的元数据注册机制
import backend.db.models.agent             # noqa: F401  # AgentModel
import backend.db.models.agent_kb          # noqa: F401  # AgentKnowledgeBaseLink
import backend.db.models.conversation      # noqa: F401  # ConversationModel, MessageModel
import backend.db.models.document          # noqa: F401  # DocumentModel
import backend.db.models.knowledge_base    # noqa: F401  # KnowledgeBaseModel
import backend.db.models.task             # noqa: F401  # TaskModel


async def init_database(engine: AsyncEngine) -> None:
    """在目标引擎上创建所有已注册的表（幂等操作 —— IF NOT EXISTS）。"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
