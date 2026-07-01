"""Agent 基类 —— 定义 Agent 的标准接口和行为。"""

from abc import ABC, abstractmethod
from typing import AsyncGenerator


class BaseAgent(ABC):
    """所有 Agent 的抽象基类。"""

    name: str = "base"
    description: str = "基础 Agent"
    system_prompt: str = "你是一个有用的 AI 助手。请用中文回答用户的问题。"
    tools: list = []

    @abstractmethod
    async def run(self, message: str, context: dict | None = None) -> AsyncGenerator[str, None]:
        """执行 Agent 的核心逻辑，流式产出回复。"""
        yield ""
