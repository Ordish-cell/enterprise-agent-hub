from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class McpToolSpec:
    name: str
    description: str
    input_schema: dict[str, Any] = field(default_factory=dict)
    handler: Callable[..., Any] | None = None


class McpToolRegistry:
    """Minimal MCP-style registry used by the demo ToolExecutorAgent.

    In production, replace this with your real MCP client. Keep the same shape:
    - tool name
    - description
    - JSON schema
    - execution handler or remote MCP call
    """

    def __init__(self) -> None:
        self._tools: dict[str, McpToolSpec] = {}

    def register(self, spec: McpToolSpec) -> None:
        self._tools[spec.name] = spec

    def list_tools(self) -> list[dict[str, Any]]:
        return [
            {
                "name": item.name,
                "description": item.description,
                "input_schema": item.input_schema,
            }
            for item in self._tools.values()
        ]

    def call(self, name: str, **kwargs: Any) -> Any:
        if name not in self._tools:
            raise KeyError(f"Unknown MCP tool: {name}")
        spec = self._tools[name]
        if not spec.handler:
            raise RuntimeError(f"Tool {name} has no local handler. Wire it to a remote MCP server.")
        return spec.handler(**kwargs)
