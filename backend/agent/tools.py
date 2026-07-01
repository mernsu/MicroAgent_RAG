"""工具定义 —— Agent 可调用的工具集合。"""

from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class Tool:
    """工具定义：名称、描述、参数 Schema 和可调用对象。"""

    name: str
    description: str
    parameters: dict[str, Any]
    func: Callable


class ToolRegistry:
    """工具注册表 —— 管理 Agent 可用的工具集合。"""

    _tools: dict[str, Tool] = {}

    @classmethod
    def register(cls, tool: Tool):
        cls._tools[tool.name] = tool

    @classmethod
    def get(cls, name: str) -> Tool | None:
        return cls._tools.get(name)

    @classmethod
    def list_all(cls) -> list[Tool]:
        return list(cls._tools.values())

    @classmethod
    def get_schemas(cls) -> list[dict]:
        """生成 OpenAI function-calling 格式的工具 Schema 列表。"""
        return [
            {
                "type": "function",
                "function": {
                    "name": t.name,
                    "description": t.description,
                    "parameters": t.parameters,
                },
            }
            for t in cls._tools.values()
        ]
