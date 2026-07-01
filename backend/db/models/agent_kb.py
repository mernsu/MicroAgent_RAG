"""Agent ↔ KnowledgeBase 多对多关联表（Join Table）。

Agent 按需绑定多个知识库，对话时并行检索所有关联知识库后注入上下文。
"""

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from backend.db.base import Base


class AgentKnowledgeBaseLink(Base):
    """Agent 与知识库的 M:N 桥接表。"""

    __tablename__ = "agent_knowledge_bases"
    __table_args__ = (
        UniqueConstraint("agent_id", "knowledge_base_id", name="uq_agent_kb"),
    )

    agent_id: Mapped[str] = mapped_column(
        ForeignKey("agents.id", ondelete="CASCADE"), primary_key=True, comment="Agent ID"
    )
    knowledge_base_id: Mapped[str] = mapped_column(
        ForeignKey("knowledge_bases.id", ondelete="CASCADE"), primary_key=True, comment="知识库 ID"
    )
