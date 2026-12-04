"""
Application and process control (spec sections 8, 33-34).

Guarded to run on Windows; on other platforms these tools report a
clear "unsupported on this OS" result rather than crashing, so the
rest of the agent (terminal/file tools) stays usable during development
on non-Windows machines.
"""
from __future__ import annotations

import platform
import subprocess
from typing import Any

from app.tools.registry import Tool, ToolResult

IS_WINDOWS = platform.system() == "Windows"

# Natural-language alias -> resolvable command/executable (spec section 34).
# Extend this table (or load user-defined aliases from memory) rather than
# requiring exact application names.
KNOWN_APP_ALIASES: dict[str, str] = {
    "cmd": "cmd.exe",
    "command prompt": "cmd.exe",
    "command line": "cmd.exe",
    "powershell": "powershell.exe",
    "terminal": "wt.exe",
    "windows terminal": "wt.exe",
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "file explorer": "explorer.exe",
    "explorer": "explorer.exe",
    "task manager": "taskmgr.exe",
    "settings": "ms-settings:",
    "vs code": "code",
    "visual studio code": "code",
    "code editor": "code",
    "chrome": "chrome.exe",
    "edge": "msedge.exe",
}


def resolve_app(name: str) -> str:
    key = name.strip().lower()
    return KNOWN_APP_ALIASES.get(key, name)


class OpenApplication(Tool):
    name = "open_application"
    description = (
        "Open a Windows application by common name (e.g. 'notepad', 'vs code', "
        "'cmd', 'chrome'). Resolves natural-language aliases automatically."
    )
    parameters = {
        "type": "object",
        "properties": {"application": {"type": "string"}},
        "required": ["application"],
    }
    timeout_s = 15.0

    async def run(self, application: str) -> ToolResult:
        if not IS_WINDOWS:
            return ToolResult(
                False, self.name, error_type="unsupported_os",
                message="open_application requires Windows.",
            )
        target = resolve_app(application)
        try:
            subprocess.Popen(["cmd", "/c", "start", "", target], shell=False)
        except OSError as e:
            return ToolResult(
                False, self.name, error_type="application_not_found",
                message=f"Could not open '{application}' (resolved to '{target}'): {e}",
            )
        return ToolResult(True, self.name, message=f"Opened {application}.", data={"resolved": target})


class ListProcesses(Tool):
    name = "list_processes"
    description = "List running processes, optionally filtered by name."
    parameters = {
        "type": "object",
        "properties": {"name_filter": {"type": "string"}},
        "required": [],
    }
    timeout_s = 10.0

    async def run(self, name_filter: str | None = None) -> ToolResult:
        try:
            import psutil  # imported lazily; optional dependency
        except ImportError:
            return ToolResult(
                False, self.name, error_type="dependency_missing",
                message="psutil is not installed. Run: pip install psutil",
            )
        procs = []
        for p in psutil.process_iter(["pid", "name"]):
            if name_filter and name_filter.lower() not in (p.info["name"] or "").lower():
                continue
            procs.append({"pid": p.info["pid"], "name": p.info["name"]})
        return ToolResult(True, self.name, message=f"{len(procs)} process(es).", data={"processes": procs})


class TerminateProcess(Tool):
    name = "terminate_process"
    description = "Terminate a process by PID. Requires confirmation (medium risk)."
    parameters = {
        "type": "object",
        "properties": {"pid": {"type": "integer"}},
        "required": ["pid"],
    }
    timeout_s = 10.0

    async def run(self, pid: int) -> ToolResult:
        try:
            import psutil
        except ImportError:
            return ToolResult(
                False, self.name, error_type="dependency_missing",
                message="psutil is not installed. Run: pip install psutil",
            )
        try:
            proc = psutil.Process(pid)
            proc.terminate()
        except psutil.NoSuchProcess:
            return ToolResult(False, self.name, error_type="not_found", message=f"No process with PID {pid}.")
        except psutil.AccessDenied:
            return ToolResult(False, self.name, error_type="access_denied", message=f"Permission denied for PID {pid}.")
        return ToolResult(True, self.name, message=f"Terminated PID {pid}.")


def build_windows_tools() -> list[Tool]:
    return [OpenApplication(), ListProcesses(), TerminateProcess()]
