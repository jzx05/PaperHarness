"""Poster task: academic posters as a single annotated HTML page."""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from tasks.poster.spec import get_task_spec, get_toolkit

__all__ = ["get_task_spec", "get_toolkit"]


def __getattr__(name: str) -> Any:
    """Load factories on first use so task discovery stays cheap."""
    if name in __all__:
        from tasks.poster import spec

        return getattr(spec, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
