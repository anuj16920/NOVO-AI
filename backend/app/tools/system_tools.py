"""
System tools (spec section 52).
"""
from __future__ import annotations

import platform
import psutil
from app.tools.registry import Tool, ToolResult


class GetSystemInfo(Tool):
    name = "get_system_info"
    description = "Get CPU, RAM, OS, and Python version information locally without hallucinating."
    parameters = {"type": "object", "properties": {}}
    timeout_s = 5.0

    async def run(self) -> ToolResult:
        cpu_pct = psutil.cpu_percent(interval=0.5)
        mem = psutil.virtual_memory()
        
        info = {
            "os": platform.system() + " " + platform.release(),
            "python": platform.python_version(),
            "cpu_percent": cpu_pct,
            "ram_total_gb": round(mem.total / (1024**3), 2),
            "ram_used_gb": round(mem.used / (1024**3), 2),
            "ram_percent": mem.percent
        }
        
        msg = (f"OS: {info['os']}, CPU: {info['cpu_percent']}%, "
               f"RAM: {info['ram_used_gb']}GB / {info['ram_total_gb']}GB ({info['ram_percent']}%)")
               
        return ToolResult(True, self.name, data=info, message=msg)


def build_system_tools() -> list[Tool]:
    return [GetSystemInfo()]
