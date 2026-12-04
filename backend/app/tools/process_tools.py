"""
Process tools (spec section 51).
"""
from __future__ import annotations

import psutil
from app.tools.registry import Tool, ToolResult


class ListProcesses(Tool):
    name = "list_processes"
    description = "List currently running processes matching an optional name."
    parameters = {
        "type": "object",
        "properties": {
            "name_filter": {"type": "string", "description": "Optional string to filter process names."}
        },
    }
    timeout_s = 5.0

    async def run(self, name_filter: str | None = None) -> ToolResult:
        results = []
        for p in psutil.process_iter(['pid', 'name', 'username']):
            try:
                if name_filter is None or (name_filter.lower() in p.info['name'].lower()):
                    results.append(p.info)
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass
        
        return ToolResult(True, self.name, data={"processes": results}, message=f"Found {len(results)} processes.")


class TerminateProcess(Tool):
    name = "terminate_process"
    description = "Terminate a process by PID."
    parameters = {
        "type": "object",
        "properties": {
            "pid": {"type": "integer", "description": "Process ID to terminate."}
        },
        "required": ["pid"]
    }
    timeout_s = 5.0
    risk_level = "HIGH"

    async def run(self, pid: int) -> ToolResult:
        try:
            p = psutil.Process(pid)
            p.terminate()
            p.wait(timeout=3)
            return ToolResult(True, self.name, message=f"Process {pid} terminated.")
        except psutil.NoSuchProcess:
            return ToolResult(False, self.name, message=f"Process {pid} not found.")
        except Exception as e:
            return ToolResult(False, self.name, message=f"Failed to terminate {pid}: {e}")


def build_process_tools() -> list[Tool]:
    return [ListProcesses(), TerminateProcess()]
