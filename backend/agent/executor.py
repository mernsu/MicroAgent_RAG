"""Agent 执行器 —— 实现 ReAct 循环：规划 → 工具调用 → 观察 → 回复。"""

from typing import AsyncGenerator


class AgentExecutor:
    """执行 Agent 的核心循环，管理工具调用和 LLM 交互。"""

    max_iterations: int = 10

    async def run(self, agent, message: str, context: dict | None = None) -> AsyncGenerator[str, None]:
        """
        执行 Agent 的 ReAct 循环：
        1. 构建消息列表（system prompt + context + user message）
        2. 调用 LLM，解析工具调用
        3. 执行工具，将结果反馈给 LLM
        4. 重复直到产出最终回复或达到最大迭代次数
        """
        # 当前为骨架实现，待 LLM 接入后完善
        yield "Agent 执行引擎已就绪。"
