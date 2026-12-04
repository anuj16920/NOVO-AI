"""Expose MemoryManager as tools the model can call directly (spec section 28)."""
from __future__ import annotations

from app.memory.manager import CATEGORY_PROJECT_ALIAS, MemoryManager
from app.tools.registry import Tool, ToolResult


class RememberProjectLocation(Tool):
    name = "remember_project_location"
    description = "Save a project alias -> filesystem path so it can be recalled later by name."
    parameters = {
        "type": "object",
        "properties": {"alias": {"type": "string"}, "path": {"type": "string"}},
        "required": ["alias", "path"],
    }
    timeout_s = 5.0

    def __init__(self, memory: MemoryManager):
        self._memory = memory

    async def run(self, alias: str, path: str) -> ToolResult:
        await self._memory.remember_semantic(CATEGORY_PROJECT_ALIAS, alias, path)
        return ToolResult(True, self.name, message=f"Remembered '{alias}' -> {path}")


class RecallProjectLocation(Tool):
    name = "recall_project_location"
    description = "Look up a previously saved project alias to get its filesystem path."
    parameters = {
        "type": "object",
        "properties": {"alias": {"type": "string"}},
        "required": ["alias"],
    }
    timeout_s = 5.0

    def __init__(self, memory: MemoryManager):
        self._memory = memory

    async def run(self, alias: str) -> ToolResult:
        results = await self._memory.semantic_search(alias, limit=1)
        if not results:
            return ToolResult(False, self.name, error_type="not_found",
                               message=f"No project remembered matching '{alias}'.")
        path = results[0].value
        return ToolResult(True, self.name, message=path, data={"path": path, "matched_alias": results[0].key})


class ForgetProjectLocation(Tool):
    name = "forget_project_location"
    description = "Delete a previously saved project alias."
    parameters = {
        "type": "object",
        "properties": {"alias": {"type": "string"}},
        "required": ["alias"],
    }
    timeout_s = 5.0

    def __init__(self, memory: MemoryManager):
        self._memory = memory

    async def run(self, alias: str) -> ToolResult:
        removed = self._memory.forget(CATEGORY_PROJECT_ALIAS, alias)
        return ToolResult(removed, self.name,
                           message="Forgotten." if removed else f"No memory found for '{alias}'.")


def build_memory_tools(memory: MemoryManager) -> list[Tool]:
    return [RememberProjectLocation(memory), RecallProjectLocation(memory), ForgetProjectLocation(memory)]
