"""The Windows bundle's scripts and launchers: present, consistent, and pinned."""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGING = ROOT / "packaging" / "windows"
LAUNCHERS = PACKAGING / "launchers"


def _build_module():
    spec = importlib.util.spec_from_file_location(
        "windows_build", PACKAGING / "build.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_bundle_version_is_figos_version() -> None:
    from figo import __version__

    assert _build_module().version() == __version__


def test_every_launcher_exists_with_windows_line_endings() -> None:
    names = [
        *(
            LAUNCHERS / name
            for name in ("Start Figo.cmd", "Figo Web.cmd", "Figo Doctor.cmd")
        ),
        *(LAUNCHERS / "bin" / name for name in ("figo.cmd", "pi.cmd")),
    ]
    for path in names:
        assert path.is_file(), path
        data = path.read_bytes()
        assert b"\r\n" in data and b"\n" not in data.replace(b"\r\n", b""), path
    assert (LAUNCHERS / "README-Windows.txt").is_file()
    assert (PACKAGING / "figo.iss").is_file()


def test_the_launchers_point_at_the_bundle_layout() -> None:
    start = (LAUNCHERS / "Start Figo.cmd").read_text(encoding="utf-8")
    assert r"FIGO_BIN=%ROOT%bin\figo.cmd" in start
    assert r"FIGO_PI=%ROOT%bin\pi.cmd" in start
    assert r"FIGO_CHECKOUT=%ROOT%" in start
    assert r"PI_CODING_AGENT_DIR=%ROOT%pi-agent" in start
    assert r"PLAYWRIGHT_BROWSERS_PATH=%ROOT%browsers" in start
    assert r'-e "%ROOT%pi"' in start
    figo = (LAUNCHERS / "bin" / "figo.cmd").read_text(encoding="utf-8")
    assert r"PYTHONPATH=%ROOT%\site-packages" in figo
    assert r'python\python.exe" -m figo' in figo
    pi = (LAUNCHERS / "bin" / "pi.cmd").read_text(encoding="utf-8")
    assert r"pi-runtime\node_modules\@earendil-works\pi-coding-agent" in pi


def test_the_downloads_are_pinned_by_sha256() -> None:
    build = _build_module()
    for digest in (build.PYTHON_SHA256, build.NODE_SHA256):
        assert len(digest) == 64 and all(c in "0123456789abcdef" for c in digest)
    assert build.PYTHON_URL.startswith("https://")
    assert build.NODE_URL.startswith("https://")
