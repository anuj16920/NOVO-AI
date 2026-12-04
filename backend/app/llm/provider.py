"""
LLMProvider abstraction (spec section 56).

Any concrete provider (NVIDIA today, others later) implements this
interface. AgentCore, ToolRegistry, TaskManager, Security, UI, and
Memory never talk to a provider SDK directly -- only to this interface.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, AsyncIterator, Literal


@dataclass
class ToolSchema:
    """Machine-readable description of a tool the model may call."""
    name: str
    description: str
    parameters: dict[str, Any]  # JSON schema for the tool's arguments


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class ChatMessage:
    role: Literal["system", "user", "assistant", "tool"]
    content: str | list[dict[str, Any]]  # str for text-only, list for multimodal parts
    tool_call_id: str | None = None
    name: str | None = None


@dataclass
class ModelResponse:
    text: str | None
    tool_calls: list[ToolCall] = field(default_factory=list)
    raw: Any = None
    finish_reason: str | None = None


class LLMProviderError(Exception):
    """Raised for provider-level failures (network, auth, malformed response)."""


class LLMProvider(ABC):
    """Abstract interface every model backend must implement."""

    @abstractmethod
    async def chat(
        self,
        messages: list[ChatMessage],
        tools: list[ToolSchema] | None = None,
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> ModelResponse:
        """Single non-streaming completion, with optional tool-calling."""
        raise NotImplementedError

    @abstractmethod
    async def stream(
        self,
        messages: list[ChatMessage],
        tools: list[ToolSchema] | None = None,
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> AsyncIterator[str]:
        """Streaming completion, yielding text chunks as they arrive."""
        raise NotImplementedError
        yield ""  # pragma: no cover  (keeps this an async generator for type checkers)
