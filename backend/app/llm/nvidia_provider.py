"""
NvidiaProvider -- concrete LLMProvider backed by the NVIDIA NIM
/v1/chat/completions endpoint (OpenAI-compatible), using the model
configured in NovaConfig (default: nemotron-3-nano-omni reasoning model).

Never hard-code the API key -- it is read once via NovaConfig from
the NVIDIA_API_KEY environment variable.
"""
from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import AsyncIterator

from openai import APIError, APITimeoutError, AsyncOpenAI, RateLimitError

from app.core.config import NovaConfig, config as default_config
from app.llm.provider import (
    ChatMessage,
    LLMProvider,
    LLMProviderError,
    ModelResponse,
    ToolCall,
    ToolSchema,
)

logger = logging.getLogger("nova.llm.nvidia")


def _to_openai_messages(messages: list[ChatMessage]) -> list[dict]:
    out = []
    for m in messages:
        entry: dict = {"role": m.role, "content": m.content}
        if m.tool_call_id:
            entry["tool_call_id"] = m.tool_call_id
        if m.name:
            entry["name"] = m.name
        out.append(entry)
    return out


def _to_openai_tools(tools: list[ToolSchema] | None) -> list[dict] | None:
    if not tools:
        return None
    return [
        {
            "type": "function",
            "function": {
                "name": t.name,
                "description": t.description,
                "parameters": t.parameters,
            },
        }
        for t in tools
    ]


class NvidiaProvider(LLMProvider):
    def __init__(self, cfg: NovaConfig | None = None, model: str | None = None):
        self._cfg = cfg or default_config
        self._model = model or self._cfg.llm.model
        if not self._cfg.llm.api_key:
            logger.warning(
                "NVIDIA_API_KEY is not set. Requests to the NVIDIA provider will fail "
                "until it is configured in .env."
            )
        self._client = AsyncOpenAI(
            api_key=self._cfg.llm.api_key or "unset",
            base_url=self._cfg.llm.base_url,
            timeout=self._cfg.llm.request_timeout_s,
        )

    async def chat(
        self,
        messages: list[ChatMessage],
        tools: list[ToolSchema] | None = None,
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> ModelResponse:
        last_err: Exception | None = None
        for attempt in range(self._cfg.llm.max_retries + 1):
            logger.debug("Sending chat request to NVIDIA: %s (tools: %d)", self._model, len(tools) if tools else 0)
            start_time = time.monotonic()
            try:
                resp = await self._client.chat.completions.create(
                    model=self._model,
                    messages=_to_openai_messages(messages),
                    tools=_to_openai_tools(tools),
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                duration = int((time.monotonic() - start_time) * 1000)
                choice = resp.choices[0]
                tool_calls: list[ToolCall] = []
                for tc in getattr(choice.message, "tool_calls", None) or []:
                    try:
                        args = json.loads(tc.function.arguments or "{}")
                    except json.JSONDecodeError as e:
                        raise LLMProviderError(
                            f"Model returned malformed tool arguments for "
                            f"'{tc.function.name}': {e}"
                        ) from e
                    tool_calls.append(
                        ToolCall(id=tc.id, name=tc.function.name, arguments=args)
                    )
                usage = getattr(resp, "usage", None)
                if usage:
                    logger.info("LLM Chat Success | Duration: %dms | Tokens: %s prompt, %s completion | Tool calls: %d", 
                                 duration, usage.prompt_tokens, usage.completion_tokens, len(tool_calls))
                else:
                    logger.info("LLM Chat Success | Duration: %dms | Tool calls: %d", duration, len(tool_calls))
                return ModelResponse(
                    text=choice.message.content,
                    tool_calls=tool_calls,
                    raw=resp,
                    finish_reason=choice.finish_reason,
                )
            except (APITimeoutError, RateLimitError) as e:
                last_err = e
                if attempt < self._cfg.llm.max_retries:
                    await asyncio.sleep(2 ** attempt)
                    continue
            except APIError as e:
                # Do not blindly retry on generic API errors (spec section 55/57):
                # surface immediately so the agent can decide how to recover.
                raise LLMProviderError(f"NVIDIA API error: {e}") from e
        raise LLMProviderError(
            f"NVIDIA API unavailable after retries: {last_err}"
        ) from last_err

    async def stream(
        self,
        messages: list[ChatMessage],
        tools: list[ToolSchema] | None = None,
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> AsyncIterator[str]:
        try:
            stream = await self._client.chat.completions.create(
                model=self._cfg.llm.model,
                messages=_to_openai_messages(messages),
                tools=_to_openai_tools(tools),
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
            )
            async for chunk in stream:
                delta = chunk.choices[0].delta
                if delta and delta.content:
                    yield delta.content
        except (APIError, APITimeoutError, RateLimitError) as e:
            raise LLMProviderError(f"NVIDIA streaming error: {e}") from e
