"""Task plugins loaded by name.

Each subpackage (e.g. :mod:`tasks.figure`) bundles one task: its spec and
CLI options, toolkit, prompts, model-facing guides, and source templates. The
registry in :mod:`paperharness.tasks.registry` resolves a task by importing
``tasks.<name>`` and calling its ``get_task_spec`` / ``get_toolkit`` factories.
"""
