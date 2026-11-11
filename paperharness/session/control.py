"""Stopping a run from outside: the dashboard's Stop button.

A run spends most of its time inside an agent session, so the stop cannot be
a thread kill: it is a cooperative flag the run checks where it can exit
cleanly — before each tool call, before each stage. A tool call that starts
after the flag is set returns a ``stopped`` error, the agent sees it and
winds down, and the pipeline raises :class:`RunStopped` between stages.

One thing is not interruptible: a model response already streaming finishes.
Its edits are discarded because the tool calls they would have issued are
refused.
"""

from __future__ import annotations

import threading


class RunStopped(Exception):
    """The user stopped the run; the pack keeps whatever it had reached."""


class RunControl:
    """A stop flag shared between the thread that runs a task and the caller that stops it."""

    def __init__(self) -> None:
        self._stopped = threading.Event()

    @property
    def stopped(self) -> bool:
        return self._stopped.is_set()

    def stop(self) -> None:
        self._stopped.set()

    def raise_if_stopped(self) -> None:
        """Leave the run now if it was stopped.

        Raises:
            RunStopped: When the flag is set.
        """
        if self._stopped.is_set():
            raise RunStopped("the run was stopped")
