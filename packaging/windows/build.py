"""Build the Windows bundle: unzip or install, then use figo through pi.

Runs on Windows (the release workflow's ``windows-latest`` job, or a local
Windows machine). It assembles a self-contained folder and, when Inno Setup is
installed, the ``Figo-Setup-<version>.exe`` installer around it:

- ``python/``: python-build-standalone, pinned by URL and SHA-256;
- ``site-packages/``: figo with every extra, installed for Windows;
- ``node/``, ``pi-runtime/``: Node and pi 1.10.0 from ``docker/pi``'s lockfile;
- ``pi/``: figo's pi extension (``pi/figo``) with its own ``node_modules``;
- ``browsers/``: Playwright's Chromium for Windows;
- ``data/``: the figo home (icons, config template); ``pi-agent/``: pi's
  config dir (models template, the extension registered);
- launchers: ``Start Figo.cmd``, ``Figo Web.cmd``, ``Figo Doctor.cmd`` and
  ``bin/figo.cmd``, ``bin/pi.cmd``.

No keys are included. The launchers set the environment so the bundle works
from wherever it is unzipped or installed.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent

PYTHON_VERSION = "3.12.11"
PYTHON_URL = (
    "https://github.com/astral-sh/python-build-standalone/releases/download/"
    "20250818/cpython-3.12.11%2B20250818-x86_64-pc-windows-msvc-install_only.tar.gz"
)
PYTHON_SHA256 = "a6bc8c4658a758ec0c111b5f887f80595943fd84f28bbbaea6e7e30c7815dd26"

NODE_VERSION = "24.11.0"
NODE_URL = f"https://nodejs.org/dist/v{NODE_VERSION}/node-v{NODE_VERSION}-win-x64.zip"
NODE_SHA256 = "1054540bce22b54ec7e50ebc078ec5d090700a77657607a58f6a64df21f49fdd"

EXTRAS = "[render,pdf,latex,blueprint,library,poster,web]"
LAUNCHERS = (
    "Start Figo.cmd",
    "Figo Web.cmd",
    "Figo Doctor.cmd",
    "README-Windows.txt",
)
BIN_SCRIPTS = ("figo.cmd", "pi.cmd")


def version() -> str:
    """figo's version, from figo/__init__.py (the single source)."""
    text = (ROOT / "figo" / "__init__.py").read_text(encoding="utf-8")
    for line in text.splitlines():
        if line.startswith("__version__ = "):
            return line.split('"')[1]
    raise RuntimeError("figo/__init__.py has no __version__")


def download(url: str, dest: Path, sha256: str) -> Path:
    """Fetch ``url`` into ``dest`` once, checking the pinned SHA-256."""
    if dest.is_file() and _sha256(dest) == sha256:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"downloading {url}")
    partial = dest.with_suffix(dest.suffix + ".part")
    with urllib.request.urlopen(url) as response, partial.open("wb") as out:
        shutil.copyfileobj(response, out)
    if _sha256(partial) != sha256:
        partial.unlink(missing_ok=True)
        raise RuntimeError(f"{url}: SHA-256 mismatch")
    partial.replace(dest)
    return dest


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def extract_tar(archive: Path, dest: Path) -> None:
    """Extract a tar.gz whose single top folder is dropped."""
    if dest.exists():
        shutil.rmtree(dest)
    with tarfile.open(archive, "r:gz") as tar:
        for member in tar.getmembers():
            parts = Path(member.name).parts
            if len(parts) <= 1:
                continue
            # Regular files and folders only, and no path that could leave dest:
            # the same protection as tarfile's "data" filter, on any Python.
            if not (member.isfile() or member.isdir()):
                continue
            if (
                any(part in ("..", "") for part in parts)
                or Path(member.name).is_absolute()
            ):
                raise RuntimeError(f"{archive}: unsafe path {member.name!r}")
            member.name = "/".join(parts[1:])
            tar.extract(member, dest)


def extract_zip(archive: Path, dest: Path) -> None:
    """Extract a zip whose single top folder is dropped."""
    if dest.exists():
        shutil.rmtree(dest)
    with zipfile.ZipFile(archive) as bundle:
        for info in bundle.infolist():
            parts = Path(info.filename).parts
            if len(parts) <= 1:
                continue
            name = "/".join(parts[1:])
            # Path.parts drops the trailing slash that marks a directory entry.
            info.filename = name + ("/" if info.filename.endswith("/") else "")
            # Zips list files without their folders; make the parent first.
            (dest / Path(name).parent).mkdir(parents=True, exist_ok=True)
            bundle.extract(info, dest)


def run(argv: list[str], *, cwd: Path, env: dict[str, str] | None = None) -> None:
    print("+", " ".join(argv))
    subprocess.run(argv, cwd=cwd, env={**os.environ, **(env or {})}, check=True)


def build(out: Path, cache: Path) -> Path:
    payload = out / f"figo-{version()}-windows-x64"
    if payload.exists():
        shutil.rmtree(payload)
    payload.mkdir(parents=True)

    # Python, Node, and the pi runtime.
    extract_tar(
        download(PYTHON_URL, cache / "python.tar.gz", PYTHON_SHA256), payload / "python"
    )
    extract_zip(download(NODE_URL, cache / "node.zip", NODE_SHA256), payload / "node")
    python = payload / "python" / "python.exe"
    npm = payload / "node" / "npm.cmd"
    node_env = {"PATH": f"{payload / 'node'};{os.environ.get('PATH', '')}"}

    # figo and every extra, as Windows wheels, into site-packages.
    wheel_dir = cache / "wheels"
    wheel_dir.mkdir(parents=True, exist_ok=True)
    run(
        [
            str(python),
            "-m",
            "pip",
            "wheel",
            "--no-deps",
            "-w",
            str(wheel_dir),
            str(ROOT),
        ],
        cwd=cache,
    )
    wheel = max(wheel_dir.glob("figo-*.whl"), key=lambda p: p.stat().st_mtime)
    run(
        [
            str(python), "-m", "pip", "install", "--upgrade", "--target",
            str(payload / "site-packages"), f"figo{EXTRAS} @ file:///{wheel.as_posix()}",
        ],
        cwd=cache,
    )  # fmt: skip

    # pi 1.10.0 from the lockfile the Docker image uses.
    runtime = payload / "pi-runtime"
    runtime.mkdir()
    for name in ("package.json", "package-lock.json"):
        shutil.copy2(ROOT / "docker" / "pi" / name, runtime / name)
    run(
        [str(npm), "ci", "--omit=dev", "--no-audit", "--no-fund"],
        cwd=runtime,
        env=node_env,
    )

    # The extension, with its own runtime dependency (cross-spawn).
    extension = payload / "pi"
    shutil.copytree(ROOT / "pi" / "figo", extension / "figo")
    shutil.copy2(ROOT / "pi" / "package.json", extension / "package.json")
    run(
        [str(npm), "install", "--omit=dev", "--omit=peer", "--ignore-scripts", "--no-audit", "--no-fund"],
        cwd=extension,
        env=node_env,
    )  # fmt: skip

    # Chromium for Playwright, into the bundle. The packages live in
    # site-packages, which the launchers put on PYTHONPATH, not in the
    # interpreter's own tree.
    run(
        [str(python), "-m", "playwright", "install", "chromium"],
        cwd=payload,
        env={
            "PLAYWRIGHT_BROWSERS_PATH": str(payload / "browsers"),
            "PYTHONPATH": str(payload / "site-packages"),
        },
    )

    # Data: the icons a run searches; no keys.
    data = payload / "data"
    shutil.copytree(ROOT / "icons", data / "icons")
    shutil.copy2(ROOT / "figo" / "config.example.toml", data / "config.example.toml")

    # pi's agent dir: the models template, and the extension registered.
    agent = payload / "pi-agent"
    agent.mkdir()
    shutil.copy2(ROOT / "pi" / "models.example.json", agent / "models.example.json")
    (agent / "settings.json").write_text(
        '{\n  "packages": [{"source": "../pi"}]\n}\n', encoding="utf-8"
    )

    # Launchers and the readme. The repository keeps LF; batch files want CRLF.
    (payload / "bin").mkdir()
    for name in BIN_SCRIPTS:
        _copy_crlf(HERE / "launchers" / "bin" / name, payload / "bin" / name)
    for name in LAUNCHERS:
        _copy_crlf(HERE / "launchers" / name, payload / name)
    return payload


def _copy_crlf(source: Path, dest: Path) -> None:
    """Copy a text file with Windows line endings, whatever the checkout has."""
    text = source.read_text(encoding="utf-8").replace("\r\n", "\n")
    dest.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))


def zip_bundle(payload: Path) -> Path:
    archive = payload.parent / f"{payload.name}.zip"
    archive.unlink(missing_ok=True)
    shutil.make_archive(
        str(archive.with_suffix("")),
        "zip",
        root_dir=payload.parent,
        base_dir=payload.name,
    )
    return archive


def installer(payload: Path, version_string: str) -> Path | None:
    """Compile the Inno Setup installer when ISCC is installed."""
    iscc = shutil.which("ISCC") or shutil.which("iscc")
    if iscc is None:
        candidates = [
            Path(r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"),
            Path(r"C:\Program Files\Inno Setup 6\ISCC.exe"),
            Path(os.environ.get("LOCALAPPDATA", ""))
            / "Programs"
            / "Inno Setup 6"
            / "ISCC.exe",
        ]
        iscc = next((str(c) for c in candidates if c.is_file()), None)
    if iscc is None:
        print("ISCC not found: skipping the installer")
        return None
    out = payload.parent / f"Figo-Setup-{version_string}.exe"
    run(
        [
            iscc, f"/DVersion={version_string}", f"/DPayload={payload}", f"/O{payload.parent}",
            str(HERE / "figo.iss"),
        ],
        cwd=HERE,
    )  # fmt: skip
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "dist" / "windows")
    parser.add_argument("--cache", type=Path, default=ROOT / "cache" / "windows")
    parser.add_argument("--no-installer", action="store_true")
    args = parser.parse_args()
    if sys.platform != "win32":
        raise SystemExit(
            "the Windows bundle is built on Windows (windows-latest in CI)"
        )
    payload = build(args.out, args.cache)
    print(f"bundle: {payload}")
    if not args.no_installer:
        made = installer(payload, version())
        if made is not None:
            print(f"installer: {made}")
    print(f"zip: {zip_bundle(payload)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
