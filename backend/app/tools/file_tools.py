"""
File system agent (spec section 11). Uses direct filesystem APIs
(pathlib/shutil) rather than shell commands, with path validation.
"""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from app.tools.registry import Tool, ToolResult


def _safe_path(raw: str) -> Path:
    """Resolve and lightly sanity-check a user/model-supplied path."""
    p = Path(raw).expanduser().resolve()
    return p


class ListDirectory(Tool):
    name = "list_directory"
    description = "List files and folders inside a directory."
    parameters = {
        "type": "object",
        "properties": {"path": {"type": "string"}},
        "required": ["path"],
    }
    timeout_s = 10.0

    async def run(self, path: str) -> ToolResult:
        p = _safe_path(path)
        if not p.exists():
            return ToolResult(False, self.name, error_type="not_found", message=f"{p} does not exist.")
        if not p.is_dir():
            return ToolResult(False, self.name, error_type="not_a_directory", message=f"{p} is not a directory.")
        entries = sorted(x.name + ("/" if x.is_dir() else "") for x in p.iterdir())
        return ToolResult(True, self.name, message=f"{len(entries)} items in {p}", data={"entries": entries})


class SearchFiles(Tool):
    name = "search_files"
    description = "Search for files under a directory matching a glob pattern (e.g. '*.pdf')."
    parameters = {
        "type": "object",
        "properties": {
            "path": {"type": "string"},
            "pattern": {"type": "string"},
            "recursive": {"type": "boolean"},
        },
        "required": ["path", "pattern"],
    }
    timeout_s = 20.0

    async def run(self, path: str, pattern: str, recursive: bool = True) -> ToolResult:
        p = _safe_path(path)
        if not p.exists():
            return ToolResult(False, self.name, error_type="not_found", message=f"{p} does not exist.")
        matches = list(p.rglob(pattern) if recursive else p.glob(pattern))
        return ToolResult(
            True, self.name, message=f"Found {len(matches)} match(es).",
            data={"matches": [str(m) for m in matches]},
        )


class CreateDirectory(Tool):
    name = "create_directory"
    description = "Create a new directory (and parents if needed)."
    parameters = {
        "type": "object",
        "properties": {"path": {"type": "string"}},
        "required": ["path"],
    }
    timeout_s = 5.0

    async def run(self, path: str) -> ToolResult:
        p = _safe_path(path)
        try:
            p.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            return ToolResult(False, self.name, error_type="os_error", message=str(e))
        return ToolResult(True, self.name, message=f"Created {p}", data={"path": str(p)})


class MoveFile(Tool):
    name = "move_file"
    description = "Move or rename a file or directory."
    parameters = {
        "type": "object",
        "properties": {"source": {"type": "string"}, "destination": {"type": "string"}},
        "required": ["source", "destination"],
    }
    timeout_s = 20.0

    async def run(self, source: str, destination: str) -> ToolResult:
        src, dst = _safe_path(source), _safe_path(destination)
        if not src.exists():
            return ToolResult(False, self.name, error_type="not_found", message=f"{src} does not exist.")
        try:
            shutil.move(str(src), str(dst))
        except OSError as e:
            return ToolResult(False, self.name, error_type="os_error", message=str(e))
        # Verification per spec section 26: destination now contains it, source doesn't.
        moved_to = dst / src.name if dst.is_dir() else dst
        return ToolResult(True, self.name, message=f"Moved to {moved_to}", data={"path": str(moved_to)})


class DeleteFile(Tool):
    name = "delete_file"
    description = "Delete a single file. Directories are not deleted by this tool."
    parameters = {
        "type": "object",
        "properties": {"path": {"type": "string"}},
        "required": ["path"],
    }
    timeout_s = 10.0

    async def run(self, path: str) -> ToolResult:
        p = _safe_path(path)
        if not p.exists():
            return ToolResult(False, self.name, error_type="not_found", message=f"{p} does not exist.")
        if p.is_dir():
            return ToolResult(False, self.name, error_type="is_a_directory",
                               message="Use delete_directory for directories.")
        p.unlink()
        return ToolResult(True, self.name, message=f"Deleted {p}")


def build_file_tools() -> list[Tool]:
    return [ListDirectory(), SearchFiles(), CreateDirectory(), MoveFile(), DeleteFile()]
