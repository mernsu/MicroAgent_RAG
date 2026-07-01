"""Task ORM 模型 —— 异步任务追踪。"""

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.db.base import Base, TimestampMixin


class TaskModel(Base, TimestampMixin):
    __tablename__ = "tasks"

    agent_id: Mapped[str | None] = mapped_column(ForeignKey("agents.id"), nullable=True)
    task_type: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    result_json: Mapped[str] = mapped_column(Text, default="{}")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
