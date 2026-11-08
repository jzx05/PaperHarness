"""Figure task: method and framework figures as annotated, editable SVG."""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from tasks.figure.spec import get_task_spec, get_toolkit

__all__ = ["get_task_spec", "get_toolkit"]


def __getattr__(name: str) -> Any:
    """Load factories on first use so task discovery stays cheap."""
    if name in __all__:
        from tasks.figure import spec

        return getattr(spec, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
