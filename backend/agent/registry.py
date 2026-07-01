"""Agent 注册表 —— 管理所有已注册的 Agent 类型。"""

from backend.agent.base import BaseAgent


class AgentRegistry:
    """Agent 类型注册中心，支持按名称查找和实例化 Agent。"""

    _agents: dict[str, type[BaseAgent]] = {}

    @classmethod
    def register(cls, name: str):
        """装饰器：将 Agent 子类注册到注册表。"""

        def decorator(agent_cls: type[BaseAgent]):
            cls._agents[name] = agent_cls
            return agent_cls

        return decorator

    @classmethod
    def create(cls, name: str, **config) -> BaseAgent:
        """根据注册名称创建 Agent 实例。"""
        agent_cls = cls._agents.get(name)
        if agent_cls is None:
            raise ValueError(f"未注册的 Agent 类型: {name}")
        agent = agent_cls()
        for key, value in config.items():
            setattr(agent, key, value)
        return agent

    @classmethod
    def list_types(cls) -> list[str]:
        """列出所有已注册的 Agent 类型名称。"""
        return list(cls._agents.keys())
