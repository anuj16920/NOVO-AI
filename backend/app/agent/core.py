"""
AgentCore -- the execution loop described in spec section 6:

    UNDERSTAND -> PLAN -> SELECT TOOL -> EXECUTE -> OBSERVE -> VERIFY
      -> (success: CONTINUE) | (failure: ANALYZE -> RECOVER -> RETRY)

This module intentionally contains no OS-specific code -- it only
orchestrates LLMProvider + ToolRegistry + TaskManager + MemoryManager.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

from typing import Callable, Awaitable

from app.agent.task_manager import Task, TaskManager, TaskStatus
from app.llm.provider import ChatMessage, LLMProvider, LLMProviderError, ToolCall
from app.memory.manager import MemoryManager
from app.tools.registry import ToolRegistry

logger = logging.getLogger("nova.agent")

SYSTEM_PROMPT = """You are Nova, a personal computer-control agent.

Your purpose is to understand the user's goal and safely operate the computer
through the tools available to you.

Rules:
- Use deterministic tools for deterministic operations.
- Never claim an action succeeded unless it actually executed or was verified.
- Never bypass permission or confirmation requirements.
- Prefer the least risky tool that can accomplish the task.
- When a tool call fails, read the error and decide whether to retry with a
  corrected approach, or stop and explain the failure to the user.
- Keep responses concise and free of internal reasoning traces.
- If the user asks to stop or cancel, stop immediately and do not call more tools.
- If you have completed the user's goal, reply with plain text and no further
  tool calls, summarizing what actually happened.
"""

MAX_LOOP_ITERATIONS = 12


class AgentCore:
    def __init__(
        self,
        llm: LLMProvider,
        tools: ToolRegistry,
        tasks: TaskManager,
        memory: MemoryManager,
        on_thought: Callable[[str], Awaitable[None]] | None = None,
    ):
        self._llm = llm
        self._tools = tools
        self._tasks = tasks
        self._memory = memory
        self._on_thought = on_thought

    async def handle_request(self, user_text: str) -> str:
        """Entry point for a single user utterance/command."""
        task = self._tasks.create_task(user_text)
        self._tasks.set_status(task.task_id, TaskStatus.PLANNING)
        logger.info("==================================================")
        logger.info("TASK START: [%s] Request: '%s'", task.task_id, user_text)

        messages: list[ChatMessage] = [
            ChatMessage(role="system", content=SYSTEM_PROMPT),
            ChatMessage(role="user", content=user_text),
        ]

        self._tasks.set_status(task.task_id, TaskStatus.RUNNING)

        for i in range(MAX_LOOP_ITERATIONS):
            logger.info("Agent Loop Iteration: %d/%d", i + 1, MAX_LOOP_ITERATIONS)
            if task.cancel_requested:
                logger.warning("Task %s cancelled by user.", task.task_id)
                task.final_result = "Cancelled."
                return task.final_result

            try:
                logger.info("Waiting for LLM response...")
                response = await self._llm.chat(
                    messages=messages, tools=self._tools.schemas(), temperature=0.1
                )
            except LLMProviderError as e:
                logger.error("LLM Provider Error: %s", e)
                self._tasks.set_status(task.task_id, TaskStatus.FAILED)
                task.final_result = f"The AI service is currently unavailable: {e}"
                task.add_step("LLM call failed", result={"error": str(e)})
                return task.final_result

            if not response.tool_calls:
                logger.info("Agent provided final text response without tool calls.")
                # No more actions requested -- the model is giving its final answer.
                self._tasks.set_status(task.task_id, TaskStatus.COMPLETED)
                task.final_result = response.text or "Done."
                logger.info("TASK COMPLETED: [%s] Result: '%s'", task.task_id, task.final_result)
                logger.info("==================================================")
                return task.final_result

            if response.text:
                logger.info("Agent thought: %s", response.text)
                if self._on_thought:
                    await self._on_thought(response.text)
                
                messages.append(
                    ChatMessage(
                        role="assistant",
                        content=response.text,
                    )
                )

            logger.info("Agent requested %d tool call(s).", len(response.tool_calls))
            for call in response.tool_calls:
                if task.cancel_requested:
                    logger.warning("Task %s cancelled before executing %s.", task.task_id, call.name)
                    task.final_result = "Cancelled."
                    return task.final_result

                result = await self._execute_tool_call(task, call)
                messages.append(
                    ChatMessage(
                        role="tool",
                        content=str(result.to_dict()),
                        tool_call_id=call.id,
                        name=call.name,
                    )
                )

        # Loop budget exhausted
        logger.error("Task %s exhausted max loop iterations (%d).", task.task_id, MAX_LOOP_ITERATIONS)
        self._tasks.set_status(task.task_id, TaskStatus.FAILED)
        task.final_result = (
            "This task required more steps than allowed and was stopped to avoid "
            "an unbounded loop. Please check the task history for what completed."
        )
        return task.final_result

    async def _execute_tool_call(self, task: Task, call: ToolCall):
        task.add_step(f"Calling {call.name}", tool=call.name, result=None)
        result = await self._tools.execute(call.name, call.arguments)
        task.add_step(
            f"{'Succeeded' if result.success else 'Failed'}: {call.name}",
            tool=call.name,
            result=result.to_dict(),
        )
        if result.error_type == "confirmation_denied":
            logger.info("User denied confirmation for tool %s", call.name)
            self._tasks.set_status(task.task_id, TaskStatus.WAITING_FOR_USER)
        return result

    def stop(self) -> bool:
        """Voice/UI emergency-stop entry point (spec section 39)."""
        logger.warning("Emergency stop requested.")
        return self._tasks.request_cancel()
