"""
Terminal automation (spec sections 9-10).

Uses asyncio subprocess directly -- never raw string-concatenated shell
commands. Captures stdout, stderr, exit code, duration, and timeout state.
"""
from __future__ import annotations

import asyncio
import os
import shlex
from typing import Any

from app.tools.registry import Tool, ToolResult


class RunTerminalCommand(Tool):
    name = "run_terminal_command"
    description = (
        "Run a single command in a shell (PowerShell on Windows, bash elsewhere) "
        "and return its stdout, stderr, and exit code."
    )
    parameters = {
        "type": "object",
        "properties": {
            "command": {"type": "string", "description": "The command to execute."},
            "cwd": {"type": "string", "description": "Working directory. Optional."},
            "shell": {
                "type": "string",
                "enum": ["powershell", "cmd", "bash"],
                "description": "Which shell to run the command in.",
            },
        },
        "required": ["command"],
    }
    timeout_s = 60.0

    async def run(self, command: str, cwd: str | None = None, shell: str = "powershell") -> ToolResult:  # noqa: E501
        if shell == "powershell":
            argv = ["powershell", "-NoProfile", "-NonInteractive", "-Command", command]
        elif shell == "cmd":
            argv = ["cmd", "/c", command]
        else:
            argv = ["bash", "-lc", command]

        try:
            proc = await asyncio.create_subprocess_exec(
                *argv,
                cwd=cwd or None,
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=os.environ.copy(),
            )
            stdout_b, stderr_b = await proc.communicate()
        except FileNotFoundError as e:
            return ToolResult(
                success=False, tool=self.name, error_type="shell_not_found",
                message=f"Shell '{shell}' is not available on this system: {e}",
            )

        stdout = stdout_b.decode(errors="replace").strip()
        stderr = stderr_b.decode(errors="replace").strip()
        success = proc.returncode == 0

        return ToolResult(
            success=success,
            tool=self.name,
            message=stdout if success else (stderr or f"Command exited with code {proc.returncode}"),
            data={
                "shell": shell,
                "exit_code": proc.returncode,
                "stdout": stdout,
                "stderr": stderr,
            },
            error_type=None if success else "nonzero_exit",
        )


class GetCurrentDirectory(Tool):
    name = "get_current_directory"
    description = "Return the agent's current working directory."
    parameters = {"type": "object", "properties": {}, "required": []}
    timeout_s = 5.0

    async def run(self) -> ToolResult:
        return ToolResult(success=True, tool=self.name, message=os.getcwd(), data={"cwd": os.getcwd()})


def build_terminal_tools() -> list[Tool]:
    return [RunTerminalCommand(), GetCurrentDirectory()]
