"""Shared file tools, scoped by an explicit path policy.

These tools serve planners without native file access (the scripted planner)
and give every planner the same scoped view. They do not sandbox the native
tools of Claude Code or Codex; those are scoped by each SDK's own working
directory, extra directories, and sandbox settings.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from pathlib import Path

from paperharness.tools.base import ToolResult, tool, tool_error


@dataclass(frozen=True)
class FileAccess:
    """Resolve agent-supplied paths against readable and writable roots."""

    #: Directory that relative paths resolve against (the workspace root).
    base_dir: Path
    #: Readable roots in addition to the writable ones.
    read_roots: tuple[Path, ...] = ()
    write_roots: tuple[Path, ...] = ()
    #: Writable-root subtrees that stay read-only, e.g. harness-owned state.
    protected: tuple[Path, ...] = field(default_factory=tuple)

    def resolve(self, path: str, *, write: bool) -> Path:
        """Return the absolute path, or raise ``PermissionError`` outside the policy."""
        candidate = Path(path).expanduser()
        if not candidate.is_absolute():
            candidate = self.base_dir / candidate
        # Resolve ``..`` and symlinks before the check, so neither can escape
        # the allowed roots.
        candidate = candidate.resolve()
        roots = self.write_roots if write else (*self.read_roots, *self.write_roots)
        if not any(_within(candidate, root) for root in roots):
            action = "write" if write else "read"
            raise PermissionError(f"{action} outside allowed directories: {candidate}")
        if write and any(_within(candidate, root) for root in self.protected):
            raise PermissionError(f"harness-owned path is read-only: {candidate}")
        return candidate


def _within(path: Path, root: Path) -> bool:
    # Path equality follows the platform: case-insensitive on Windows.
    root = root.resolve()
    return path == root or root in path.parents


class FileTools:
    """Read, write, and list files under a ``FileAccess`` policy.

    All three tools are readonly in the toolkit's sense (shared lock, no capture
    afterwards), ``write_text_file`` included: writing records no revision, and
    the agent calls ``render`` when the source is ready. The instance lock
    serializes writes from parallel calls.
    """

    def __init__(self, access: FileAccess) -> None:
        self._access = access
        self._lock = threading.Lock()

    @tool(readonly=True)
    def read_text_file(self, path: str, max_chars: int = 40_000) -> ToolResult:
        """Read a UTF-8 text file from the workspace (including the paper) or the guides. Long files are truncated.

        Args:
            path: Absolute path, or a path relative to the workspace.
            max_chars: Maximum characters to return.
        """
        resolved = self._access.resolve(path, write=False)
        if not resolved.is_file():
            return tool_error("not_found", f"not a file: {resolved}")
        text = resolved.read_text(encoding="utf-8", errors="replace")
        content = text[:max_chars]
        if len(text) > max_chars:
            content += (
                f"\n\n[truncated: file has {len(text)} chars, showed {max_chars}]"
            )
        return ToolResult(
            data={"path": str(resolved), "chars": len(text), "content": content}
        )

    @tool(readonly=True)
    def write_text_file(self, path: str, content: str) -> ToolResult:
        """Write a UTF-8 text file in the workspace, creating parent directories. Writing does not render; call `render` afterwards.

        Args:
            path: Absolute path, or a path relative to the workspace.
            content: Complete new file content.
        """
        resolved = self._access.resolve(path, write=True)
        resolved.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            resolved.write_text(content, encoding="utf-8")
        return ToolResult(
            data={"path": str(resolved), "bytes_written": len(content.encode("utf-8"))}
        )

    @tool(readonly=True)
    def list_dir(self, path: str = "") -> ToolResult:
        """List a directory non-recursively. Defaults to the workspace.

        Args:
            path: Absolute path, or a path relative to the workspace.
        """
        resolved = self._access.resolve(path or ".", write=False)
        if not resolved.is_dir():
            return tool_error("not_found", f"not a directory: {resolved}")
        entries = sorted(
            f"{child.name}/" if child.is_dir() else child.name
            for child in resolved.iterdir()
        )
        return ToolResult(data={"path": str(resolved), "entries": entries})
