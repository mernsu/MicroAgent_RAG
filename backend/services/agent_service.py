"""AgentService —— Agent 生命周期管理与 RAG 驱动对话。

RAG Chat 管线:
  1. 加载 Agent 配置及其绑定的知识库
  2. 检索相关上下文（RAGService.search）
  3. 构建增强 System Prompt（注入检索到的文档片段）
  4. 调用 LLM 流式生成（SSE）
  5. 持久化消息到对话记录
"""

import json
import time
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.exceptions import (
    AgentNotFoundError,
    ConversationNotFoundError,
)
from backend.db.models.agent import AgentModel
from backend.db.models.conversation import ConversationModel, MessageModel
from backend.db.models.knowledge_base import KnowledgeBaseModel
from backend.db.repositories.agent import AgentRepository
from backend.models.agent import (
    AgentCreate,
    AgentResponse,
    AgentSummary,
    AgentUpdate,
)
from backend.models.knowledge_base import KnowledgeBaseSummary
from backend.services.llm_service import LLMService, llm_service
from backend.services.rag_service import RAGService


class AgentService:
    """Agent 管理 + RAG 对话服务。"""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = AgentRepository(session)
        self.rag = RAGService()
        self.llm = llm_service

    # ------------------------------------------------------------------ #
    #  Agent CRUD                                                        #
    # ------------------------------------------------------------------ #

    async def create(self, data: AgentCreate) -> AgentResponse:
        agent = AgentModel(
            name=data.name,
            description=data.description,
            agent_type=data.agent_type,
            config_json=json.dumps(data.config, ensure_ascii=False),
        )
        # 绑定知识库
        if data.knowledge_base_ids:
            kbs = await self._fetch_knowledge_bases(data.knowledge_base_ids)
            agent.knowledge_bases = kbs

        agent = await self.repo.create(agent)
        return _agent_to_response(agent)

    async def list_agents(
        self, page: int = 1, size: int = 20, agent_type: str | None = None,
    ) -> tuple[list[AgentSummary], dict]:
        items, total = await self.repo.list_all(page=page, size=size, agent_type=agent_type)
        summaries = [
            AgentSummary(
                id=item.id,
                name=item.name,
                description=item.description,
                agent_type=item.agent_type,
                status=item.status,
                task_count=item.task_count,
                created_at=item.created_at,
            )
            for item in items
        ]
        pagination = {
            "page": page,
            "size": size,
            "total": total,
            "pages": (total + size - 1) // size if size > 0 else 0,
        }
        return summaries, pagination

    async def get(self, agent_id: str) -> AgentResponse:
        agent = await self.repo.get_by_id_with_kb(agent_id)
        if not agent:
            raise AgentNotFoundError(f"Agent {agent_id} 不存在")
        return _agent_to_response(agent)

    async def update(self, agent_id: str, data: AgentUpdate) -> AgentResponse:
        agent = await self.repo.get_by_id_with_kb(agent_id)
        if not agent:
            raise AgentNotFoundError(f"Agent {agent_id} 不存在")

        if data.name is not None:
            agent.name = data.name
        if data.description is not None:
            agent.description = data.description
        if data.config is not None:
            agent.config_json = json.dumps(data.config, ensure_ascii=False)
        if data.status is not None:
            agent.status = data.status.value
        if data.knowledge_base_ids is not None:
            agent.knowledge_bases = await self._fetch_knowledge_bases(data.knowledge_base_ids)

        agent = await self.repo.update(agent)
        return _agent_to_response(agent)

    async def delete(self, agent_id: str) -> None:
        agent = await self.repo.get_by_id(agent_id)
        if not agent:
            raise AgentNotFoundError(f"Agent {agent_id} 不存在")
        await self.repo.delete(agent)

    # ------------------------------------------------------------------ #
    #  RAG-powered Chat                                                   #
    # ------------------------------------------------------------------ #

    async def chat_stream(
        self,
        agent_id: str,
        message: str,
        conversation_id: str | None = None,
    ) -> AsyncGenerator[str, None]:
        """RAG 增强的流式对话。

        Yields:
            SSE 格式的事件字符串。
            - event: context  → 检索到的文档上下文（前端可展示引用来源）
            - event: token    → LLM 生成的 token
            - event: done     → 对话完成信号
        """
        # 1. 加载 Agent + 关联知识库
        agent = await self.repo.get_by_id_with_kb(agent_id)
        if not agent:
            yield _sse("error", json.dumps({"message": f"Agent {agent_id} 不存在"}))
            return

        # 2. 管理对话记录（创建或获取已有）
        conversation = await self._ensure_conversation(agent_id, message, conversation_id)

        # 3. 保存用户消息
        user_msg = MessageModel(
            conversation_id=conversation.id,
            role="user",
            content=message,
        )
        self.session.add(user_msg)
        await self.session.flush()

        # 4. RAG 检索 —— 从 Agent 绑定的知识库中搜索
        kb_context = ""
        context_items: list[dict] = []

        if agent.knowledge_bases:
            collection_names = [kb.collection_name for kb in agent.knowledge_bases]
            t0 = time.perf_counter()
            search_results = await self.rag.search(
                query=message,
                collection_names=collection_names,
                top_k=5,
                score_threshold=0.5,
            )
            took_ms = (time.perf_counter() - t0) * 1000

            # 构建 RAG 上下文文本块
            if search_results:
                parts = []
                for i, r in enumerate(search_results, 1):
                    parts.append(
                        f"[来源 {i}] 文件: {r.metadata.get('filename', '未知')}\n{r.content}"
                    )
                kb_context = "\n\n---\n".join(parts)
                for r in search_results:
                    context_items.append({
                        "content": r.content[:200],
                        "filename": r.metadata.get("filename", ""),
                        "score": r.score,
                    })

            # 推送上下文事件（前端展示检索结果）
            yield _sse("context", json.dumps({
                "items": context_items,
                "took_ms": round(took_ms, 2),
            }, ensure_ascii=False))

        # 5. 构建 System Prompt（注入 RAG 上下文 + 对话历史）
        config = json.loads(agent.config_json) if agent.config_json else {}
        system_prompt = self._build_rag_prompt(
            agent_name=agent.name,
            agent_description=agent.description,
            kb_context=kb_context,
            custom_prompt=config.get("system_prompt", ""),
        )

        # 6. 加载历史消息
        history = await self._load_history(conversation.id)

        # 7. 调用 LLM 流式生成
        full_response = ""
        async for token in self.llm.chat_stream(
            messages=[*history, {"role": "user", "content": message}],
            system_prompt=system_prompt,
        ):
            full_response += token
            yield _sse("token", token)

        # 8. 保存助手消息
        assistant_msg = MessageModel(
            conversation_id=conversation.id,
            role="assistant",
            content=full_response,
            tokens_used=0,  # LLM 未返回 token 数时置 0
        )
        self.session.add(assistant_msg)

        # 更新对话消息计数
        conversation.message_count += 2
        await self.session.flush()

        # 完成信号
        yield _sse("done", json.dumps({
            "conversation_id": conversation.id,
            "message_id": assistant_msg.id,
        }))

    # ------------------------------------------------------------------ #
    #  Internal                                                           #
    # ------------------------------------------------------------------ #

    async def _fetch_knowledge_bases(self, kb_ids: list[str]) -> list[KnowledgeBaseModel]:
        """根据 ID 列表获取 KnowledgeBaseModel 实例列表。"""
        from sqlalchemy import select
        stmt = select(KnowledgeBaseModel).where(KnowledgeBaseModel.id.in_(kb_ids))
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def _ensure_conversation(
        self, agent_id: str, message: str, conversation_id: str | None,
    ) -> ConversationModel:
        if conversation_id:
            conv = await self.session.get(ConversationModel, conversation_id)
            if conv:
                return conv
        conv = ConversationModel(
            title=message[:50] if len(message) > 50 else message,
            agent_id=agent_id,
        )
        self.session.add(conv)
        await self.session.flush()
        return conv

    async def _load_history(self, conversation_id: str) -> list[dict]:
        """加载对话历史（最近 20 条）。"""
        from sqlalchemy import select
        stmt = (
            select(MessageModel)
            .where(MessageModel.conversation_id == conversation_id)
            .order_by(MessageModel.created_at.desc())
            .limit(20)
        )
        result = await self.session.execute(stmt)
        messages = list(result.scalars().all())
        messages.reverse()
        return [{"role": m.role, "content": m.content} for m in messages]

    def _build_rag_prompt(
        self,
        agent_name: str,
        agent_description: str,
        kb_context: str,
        custom_prompt: str,
    ) -> str:
        """构建 RAG 增强的系统提示词。"""
        base = custom_prompt or (
            f"你是 {agent_name}，一个专业的 AI 助手。{agent_description}\n\n"
            "请用中文回答用户问题，保持专业、准确、简洁。"
        )

        if kb_context:
            base += (
                "\n\n## 知识库参考文档\n"
                "以下是从关联知识库中检索到的相关文档片段，"
                "请优先基于这些内容回答用户问题。"
                "如果知识库信息不足以回答问题，请明确指出并基于你的知识补充。\n\n"
                + kb_context
                + "\n\n---\n"
                "在回答中引用知识库来源时，使用格式 [来源: 文件名]。"
            )

        return base


def _sse(event: str, data: str) -> str:
    """格式化 SSE 事件字符串。"""
    return f"event: {event}\ndata: {data}\n\n"


def _agent_to_response(agent: AgentModel) -> AgentResponse:
    return AgentResponse(
        id=agent.id,
        name=agent.name,
        description=agent.description,
        agent_type=agent.agent_type,
        status=agent.status,
        config=json.loads(agent.config_json) if agent.config_json else {},
        knowledge_bases=[
            KnowledgeBaseSummary(
                id=kb.id,
                name=kb.name,
                description=kb.description,
                embedding_model=kb.embedding_model,
                doc_count=kb.doc_count,
                status=kb.status,
                created_at=kb.created_at,
                updated_at=kb.updated_at,
            )
            for kb in agent.knowledge_bases
        ],
        task_count=agent.task_count,
        created_at=agent.created_at,
        updated_at=agent.updated_at,
    )
