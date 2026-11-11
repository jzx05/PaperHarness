"""Dashboard for PaperHarness: FastAPI + SSE + native JS.

The dashboard is the main entry point for creating and monitoring figure generation
tasks. It provides real-time progress updates via Server-Sent Events and serves
static HTML/CSS/JS without requiring a build step.
"""

from paperharness.dashboard.server import create_app, start_dashboard

__all__ = ["create_app", "start_dashboard"]
