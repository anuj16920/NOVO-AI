"""
ToolRegistry (spec section 31-32).

Every capability Nova has is registered here as a Tool with a strongly
typed schema. The LLM never touches the OS directly -- it emits a
ToolCall, which is validated, risk-checked, executed, and turned into
a structured ToolResult.
"""
from __future__ import annotations

import asyncio
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from app.llm.provider import ToolSchema
from app.security.risk import ConfirmationManager, RiskClassifier

import logging
logger = logging.getLogger("nova.tools")
@dataclass
class ToolResult:
    success: bool
    tool: str
    message: str = ""
    data: dict[str, Any] = field(default_factory=dict)
    error_type: str | None = None
    duration_ms: int = 0

    def to_dict(self) -> dict[str, Any]:
        d = {
            "success": self.success,
            "tool": self.tool,
            "message": self.message,
            "duration_ms": self.duration_ms,
        }
        if self.data:
            d["data"] = self.data
        if not self.success and self.error_type:
            d["error_type"] = self.error_type
        return d


class Tool(ABC):
    """Base class every concrete tool implements."""

    name: str
    description: str
    parameters: dict[str, Any]  # JSON schema
    timeout_s: float = 30.0

    @abstractmethod
    async def run(self, **kwargs: Any) -> ToolResult:
        raise NotImplementedError

    def schema(self) -> ToolSchema:
        return ToolSchema(name=self.name, description=self.description, parameters=self.parameters)

    def validate_arguments(self, arguments: dict[str, Any]) -> list[str]:
        """Minimal required-field validation against the declared schema.
        Returns a list of human-readable errors (empty = valid)."""
        errors = []
        required = self.parameters.get("required", [])
        for field_name in required:
            if field_name not in arguments:
                errors.append(f"missing required argument '{field_name}'")
        return errors


class ToolExecutionError(Exception):
    pass


class ToolRegistry:
    def __init__(
        self,
        risk_classifier: RiskClassifier,
        confirmation_manager: ConfirmationManager,
        dry_run: bool = False,
    ):
        self._tools: dict[str, Tool] = {}
        self._risk = risk_classifier
        self._confirm = confirmation_manager
        self._dry_run = dry_run

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"tool '{tool.name}' already registered")
        self._tools[tool.name] = tool

    def register_all(self, tools: list[Tool]) -> None:
        for t in tools:
            self.register(t)

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def schemas(self) -> list[ToolSchema]:
        return [t.schema() for t in self._tools.values()]

    async def execute(self, name: str, arguments: dict[str, Any]) -> ToolResult:
        """
        Full pipeline (spec section 57):
        validate schema -> validate args -> risk check -> confirmation
        -> dry-run short-circuit -> execute with timeout -> structured result.
        """
        tool = self._tools.get(name)
        if tool is None:
            return ToolResult(
                success=False, tool=name, error_type="unknown_tool",
                message=f"No tool named '{name}' is registered.",
            )

        arg_errors = tool.validate_arguments(arguments)
        if arg_errors:
            return ToolResult(
                success=False, tool=name, error_type="invalid_arguments",
                message="; ".join(arg_errors),
            )

        assessment = self._risk.classify_tool_call(name, arguments)
        approved = await self._confirm.confirm(name, arguments, assessment)
        if not approved:
            return ToolResult(
                success=False, tool=name, error_type="confirmation_denied",
                message="User did not confirm this action.",
                data={"risk": assessment.level.name, "reason": assessment.reason},
            )

        if self._dry_run and assessment.level.value >= 2:  # MEDIUM+
            return ToolResult(
                success=True, tool=name,
                message=f"DRY RUN: would execute '{name}' with risk {assessment.level.name}.",
                data={"dry_run": True, "arguments": arguments, "risk": assessment.level.name},
            )

        start = time.monotonic()
        logger.info("Executing Tool: %s | Risk: %s | Args: %s", name, assessment.level.name, {k: v for k, v in arguments.items() if "key" not in k.lower() and "token" not in k.lower() and "password" not in k.lower()})
        try:
            result = await asyncio.wait_for(tool.run(**arguments), timeout=tool.timeout_s)
        except asyncio.TimeoutError:
            result = ToolResult(
                success=False, tool=name, error_type="timeout",
                message=f"Tool '{name}' timed out after {tool.timeout_s}s.",
            )
        except Exception as e:  # noqa: BLE001 -- tool failures must never crash the agent
            result = ToolResult(
                success=False, tool=name, error_type="execution_error",
                message=str(e),
            )
        result.duration_ms = int((time.monotonic() - start) * 1000)
        
        if result.success:
            logger.info("Tool Success: %s | Duration: %dms | Message: %s", name, result.duration_ms, result.message)
        else:
            logger.warning("Tool Failed: %s | Error: %s | Duration: %dms | Message: %s", name, result.error_type, result.duration_ms, result.message)
            
        return result
