"""Docker toolbox management: build the image, start Docker Desktop, run containers.

The toolbox image is `paperharness-toolbox:1.0`, built from the Dockerfile in
this directory. :func:`ensure_toolbox` checks whether the image exists and
Docker is running, building or starting as needed. :func:`run_container` wraps
`docker run` with volume mounts and environment setup.
"""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

from paperharness.utils.logging import get_logger

logger = get_logger("toolbox")

TOOLBOX_IMAGE = "paperharness-toolbox:1.0"
DOCKER_DESKTOP_EXE = r"C:\Program Files\Docker\Docker\Docker Desktop.exe"
DOCKERFILE_DIR = Path(__file__).resolve().parent

# Maximum time to wait for Docker Desktop to start (seconds)
DOCKER_START_TIMEOUT = 60.0


def ensure_toolbox() -> None:
    """Build the toolbox image if missing and start Docker Desktop if stopped.

    Raises:
        RuntimeError: If Docker Desktop is not installed or the build fails.
    """
    if not _docker_running():
        _start_docker_desktop()
    if not _image_exists(TOOLBOX_IMAGE):
        _build_toolbox()


def run_container(
    command: str | list[str],
    *,
    volumes: dict[Path, str] | None = None,
    work_dir: str = "/work",
    timeout: float = 300.0,
) -> subprocess.CompletedProcess[bytes]:
    """Run a command in the toolbox container.

    Args:
        command: Shell command string or argv list.
        volumes: Host paths to mount, keyed by host Path with container path values.
        work_dir: Working directory inside the container.
        timeout: Command timeout in seconds.

    Returns:
        The subprocess result with stdout and stderr captured.

    Raises:
        subprocess.TimeoutExpired: If the command exceeds the timeout.
        subprocess.CalledProcessError: If the command exits non-zero.
    """
    ensure_toolbox()

    # Build docker run command with volume mounts
    args = ["docker", "run", "--rm", "-w", work_dir]
    for host_path, container_path in (volumes or {}).items():
        # Docker on Windows accepts C:/path style for -v mounts
        args.extend(["-v", f"{host_path.as_posix()}:{container_path}"])

    args.append(TOOLBOX_IMAGE)

    # Append the command to run
    if isinstance(command, str):
        args.extend(["bash", "-c", command])
    else:
        args.extend(command)

    logger.debug("docker run: %s", " ".join(args[:10]))
    return subprocess.run(
        args, capture_output=True, timeout=timeout, check=True, env=_docker_env()
    )


# ---------------------------------------------------------------------------
# Docker environment checks
# ---------------------------------------------------------------------------


def _docker_running() -> bool:
    """Check whether the Docker daemon is responsive."""
    try:
        subprocess.run(
            ["docker", "info"],
            capture_output=True,
            timeout=5.0,
            check=True,
            env=_docker_env(),
        )
        return True
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError):
        return False


def _start_docker_desktop() -> None:
    """Launch Docker Desktop and wait for the daemon to be ready.

    Raises:
        RuntimeError: If Docker Desktop is not installed or doesn't start in time.
    """
    exe = Path(DOCKER_DESKTOP_EXE)
    if not exe.is_file():
        raise RuntimeError(
            f"Docker Desktop not found at {exe}. "
            "Install from https://www.docker.com/products/docker-desktop"
        )

    logger.info("starting Docker Desktop")
    subprocess.Popen([str(exe)], env=_docker_env())

    # Poll until Docker responds or timeout
    deadline = time.time() + DOCKER_START_TIMEOUT
    while time.time() < deadline:
        time.sleep(2.0)
        if _docker_running():
            logger.info("Docker Desktop is ready")
            return

    raise RuntimeError(
        f"Docker Desktop did not start within {DOCKER_START_TIMEOUT:.0f} seconds; "
        "check Docker Desktop logs"
    )


def _image_exists(image: str) -> bool:
    """Check whether the image exists in the local Docker registry."""
    try:
        result = subprocess.run(
            ["docker", "images", "-q", image],
            capture_output=True,
            timeout=5.0,
            check=True,
            env=_docker_env(),
        )
        return bool(result.stdout.strip())
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError):
        return False


def _build_toolbox() -> None:
    """Build the toolbox image from the Dockerfile in this directory.

    Raises:
        RuntimeError: If the build fails.
    """
    logger.info("building toolbox image %s (takes ~3 minutes)", TOOLBOX_IMAGE)
    try:
        subprocess.run(
            ["docker", "build", "-t", TOOLBOX_IMAGE, str(DOCKERFILE_DIR)],
            capture_output=True,
            timeout=600.0,
            check=True,
            env=_docker_env(),
        )
        logger.info("toolbox image built successfully")
    except subprocess.CalledProcessError as exc:
        stderr = exc.stderr.decode("utf-8", errors="replace")
        raise RuntimeError(f"toolbox image build failed:\n{stderr}") from exc


def _docker_env() -> dict[str, str]:
    """Environment for Docker commands: inherit PATH and system proxy settings."""
    env = {
        "PATH": os.environ.get("PATH", ""),
        "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
    }
    # Pass through proxy settings if present
    for key in ("HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY"):
        if value := os.environ.get(key):
            env[key] = value
    return env

