"""LLMService —— 大语言模型调用服务。

基于 LangChain ChatOpenAI 统一 OpenAI / DeepSeek 等 OpenAI 兼容 API，
支持流式（SSE）和非流式两种调用模式。
"""

from typing import AsyncGenerator

from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage, AIMessage

from backend.core.config import settings


class LLMService:
    """LLM 调用封装。

    通过替换 base_url 支持任意 OpenAI 兼容的服务端点，
    包括但不限于：OpenAI、DeepSeek、本地 vLLM / Ollama 部署。
    """

    def __init__(
        self,
        model: str | None = None,
        api_key: str | None = None,
        base_url: str | None = None,
        temperature: float = 0.7,
    ):
        self._model = model or settings.LLM_MODEL
        self._api_key = api_key or settings.LLM_API_KEY
        self._base_url = base_url or settings.LLM_API_BASE
        self._temperature = temperature

    def _build_llm(self, streaming: bool = False) -> ChatOpenAI:
        kwargs = {
            "model": self._model,
            "temperature": self._temperature,
            "streaming": streaming,
        }
        if self._api_key:
            kwargs["openai_api_key"] = self._api_key
        if self._base_url:
            kwargs["openai_api_base"] = self._base_url
        return ChatOpenAI(**kwargs)

    # ------------------------------------------------------------------ #
    #  Public API                                                         #
    # ------------------------------------------------------------------ #

    async def chat(
        self,
        messages: list[dict],
        system_prompt: str | None = None,
    ) -> str:
        """非流式对话 —— 等待完整回复后返回。"""
        llm = self._build_llm(streaming=False)
        lc_messages = self._to_langchain_messages(messages, system_prompt)
        response = await llm.ainvoke(lc_messages)
        return response.content

    async def chat_stream(
        self,
        messages: list[dict],
        system_prompt: str | None = None,
    ) -> AsyncGenerator[str, None]:
        """流式对话 —— 逐 token 产出，适合 SSE 推送。

        用法:
            async for token in llm_service.chat_stream(messages, system_prompt):
                yield f"data: {token}\\n\\n"
        """
        llm = self._build_llm(streaming=True)
        lc_messages = self._to_langchain_messages(messages, system_prompt)
        async for chunk in llm.astream(lc_messages):
            if chunk.content:
                yield chunk.content

    # ------------------------------------------------------------------ #
    #  Internal                                                           #
    # ------------------------------------------------------------------ #

    def _to_langchain_messages(
        self, messages: list[dict], system_prompt: str | None
    ) -> list[BaseMessage]:
        converted: list[BaseMessage] = []
        if system_prompt:
            converted.append(SystemMessage(content=system_prompt))
        for m in messages:
            role = m.get("role", "user")
            content = m.get("content", "")
            if role == "system":
                converted.append(SystemMessage(content=content))
            elif role == "assistant":
                converted.append(AIMessage(content=content))
            else:
                converted.append(HumanMessage(content=content))
        return converted


# 全局默认实例
llm_service = LLMService()
