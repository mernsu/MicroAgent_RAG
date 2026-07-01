"""Agent ORM 模型 —— 对应 agents 表，通过桥接表关联知识库。"""

from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.db.base import Base, TimestampMixin


class AgentModel(Base, TimestampMixin):
    """AI Agent 实体。

    通过 agent_knowledge_bases 桥接表实现与知识库的多对多关联，
    对话时并行检索所有关联知识库并注入上下文窗口。
    """

    __tablename__ = "agents"

    name: Mapped[str] = mapped_column(String(100), nullable=False, comment="Agent 名称")
    description: Mapped[str] = mapped_column(String(500), default="", comment="Agent 描述")
    agent_type: Mapped[str] = mapped_column(
        String(50), default="general", comment="Agent 类型标识（general | rag | code_reviewer 等）"
    )
    status: Mapped[str] = mapped_column(
        String(20), default="idle", comment="Agent 状态：idle | active | offline"
    )
    config_json: Mapped[str] = mapped_column(
        Text, default="{}", comment="Agent 自定义配置（LLM 参数、Temperature 等）"
    )
    task_count: Mapped[int] = mapped_column(Integer, default=0)

    # M:N → KnowledgeBase
    knowledge_bases: Mapped[list["KnowledgeBaseModel"]] = relationship(
        secondary="agent_knowledge_bases",
        backref="agents",
        lazy="selectin",
    )
