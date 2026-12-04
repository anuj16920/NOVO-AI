"""
Verification Engine (spec section 43).

Provides specific verification routines that the agent can use to
prove an action succeeded before returning a final positive result.
"""
from __future__ import annotations

import os
import psutil
import socket
from app.tools.registry import Tool, ToolResult


class VerifyFileExists(Tool):
    name = "verify_file_exists"
    description = "Verify that a file or directory exists at the given path."
    parameters = {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Absolute path to check."}
        },
        "required": ["path"]
    }
    timeout_s = 2.0

    async def run(self, path: str) -> ToolResult:
        exists = os.path.exists(path)
        if exists:
            is_dir = os.path.isdir(path)
            return ToolResult(True, self.name, message=f"Verified: {'Directory' if is_dir else 'File'} exists at {path}")
        return ToolResult(False, self.name, message=f"Failed: Nothing exists at {path}")


class VerifyProcessRunning(Tool):
    name = "verify_process_running"
    description = "Verify that a specific process is running by name or PID."
    parameters = {
        "type": "object",
        "properties": {
            "name": {"type": "string", "description": "Process name to check (e.g. 'node.exe')."}
        },
        "required": ["name"]
    }
    timeout_s = 5.0

    async def run(self, name: str) -> ToolResult:
        for p in psutil.process_iter(['name']):
            try:
                if name.lower() in p.info['name'].lower():
                    return ToolResult(True, self.name, message=f"Verified: Process '{name}' is running.")
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        return ToolResult(False, self.name, message=f"Failed: Process '{name}' is not running.")


class VerifyPortListening(Tool):
    name = "verify_port_listening"
    description = "Verify that a local port is open and listening (e.g. for a web server)."
    parameters = {
        "type": "object",
        "properties": {
            "port": {"type": "integer", "description": "Port number."}
        },
        "required": ["port"]
    }
    timeout_s = 2.0

    async def run(self, port: int) -> ToolResult:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(1.0)
            result = s.connect_ex(('127.0.0.1', port))
            if result == 0:
                return ToolResult(True, self.name, message=f"Verified: Port {port} is listening.")
            return ToolResult(False, self.name, message=f"Failed: Port {port} is NOT listening.")


class VerifyWindowExists(Tool):
    name = "verify_window_exists"
    description = "Verify that a window with a specific title is currently open."
    parameters = {
        "type": "object",
        "properties": {
            "title": {"type": "string", "description": "Part of the window title."}
        },
        "required": ["title"]
    }
    timeout_s = 2.0

    async def run(self, title: str) -> ToolResult:
        import pywinauto
        try:
            desktop = pywinauto.Desktop(backend="uia")
            windows = desktop.windows()
            for w in windows:
                if title.lower() in w.window_text().lower():
                    return ToolResult(True, self.name, message=f"Verified: Window '{w.window_text()}' is open.")
            return ToolResult(False, self.name, message=f"Failed: No window matching '{title}' found.")
        except Exception as e:
            return ToolResult(False, self.name, message=f"Error checking windows: {e}")


def build_verification_tools() -> list[Tool]:
    return [VerifyFileExists(), VerifyProcessRunning(), VerifyPortListening(), VerifyWindowExists()]
