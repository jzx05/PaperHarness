"""Optional cross-session memory: a read-only corpus of notes plus a write inbox.

Phase 1 runs without memory. The manager exists so memory can be switched on
as an experimental condition without changing tool or file access code:
published notes are readable, new notes go to an inbox, and promotion from
inbox to corpus is a separate, reviewed step (as in RPent's memory design).
"""

from paperharness.memory.manager import MemoryManager

__all__ = ["MemoryManager"]
