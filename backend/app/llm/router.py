"""
AgentRouter (spec section 54).

Creates a configurable model router that allows switching between
different LLM providers (e.g., Nvidia, GLM, etc.) without altering
the rest of the agent logic.
"""
from __future__ import annotations

import logging
from typing import AsyncIterator

from app.core.config import NovaConfig, config as default_config
from app.llm.provider import ChatMessage, LLMProvider, ModelResponse, ToolSchema

logger = logging.getLogger("nova.llm.router")


class AgentRouter(LLMProvider):
    def __init__(self, cfg: NovaConfig | None = None):
        self._cfg = cfg or default_config
        self._provider_name = self._cfg.agent.provider.lower()
        
        logger.info("Initializing AgentRouter with provider: %s", self._provider_name)
        
        if self._provider_name == "nvidia" or self._provider_name == "glm":
            # Both use the OpenAI compatible endpoint via NvidiaProvider
            from app.llm.nvidia_provider import NvidiaProvider
            # Note: We pass the agent model explicitly
            self._impl: LLMProvider = NvidiaProvider(cfg=self._cfg, model=self._cfg.agent.model)
        else:
            logger.warning("Unknown provider '%s', falling back to nvidia.", self._provider_name)
            from app.llm.nvidia_provider import NvidiaProvider
            self._impl = NvidiaProvider(cfg=self._cfg, model=self._cfg.agent.model)

    async def chat(
        self,
        messages: list[ChatMessage],
        tools: list[ToolSchema] | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> ModelResponse:
        # Use config defaults if not explicitly provided
        temp = temperature if temperature is not None else self._cfg.agent.temperature
        tokens = max_tokens if max_tokens is not None else self._cfg.agent.max_tokens
        
        return await self._impl.chat(messages, tools, temp, tokens)

    async def stream(
        self,
        messages: list[ChatMessage],
        tools: list[ToolSchema] | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        temp = temperature if temperature is not None else self._cfg.agent.temperature
        tokens = max_tokens if max_tokens is not None else self._cfg.agent.max_tokens
        
        async for chunk in self._impl.stream(messages, tools, temp, tokens):
            yield chunk
