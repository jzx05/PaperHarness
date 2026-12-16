"""Record ``figo web`` replaying the showcase run as the README's GIF.

Usage::

    python examples/scripts/readme_replay/record.py --out docs/assets/showcase/replay.gif

Starts the web server on the web tests' fake pi, playing ``scenario.py``'s
snapshots of the run, opens the page in Playwright's Chromium, advances one
step at a time, picks the candidate the run's user picked, and writes the screenshots
as a looping GIF. Nothing runs live: the pictures are the pack's real
candidates, the stages and times are its recorded ones.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
# Run as a script from anywhere: scenario.py is imported as part of the checkout.
sys.path.insert(0, str(ROOT))


ASSETS = ROOT / "docs" / "assets" / "showcase"
FAKE = ROOT / "tests" / "unit_tests" / "figo" / "web" / "fake_pi.py"
VIEWPORT = {"width": 1280, "height": 720}
#: The GIF's width; frames are scaled down from the viewport.
WIDTH = 960
#: One frame every FRAME_MS of page time.
FRAME_MS = 250
#: How long each step stays on screen, and the last frame's hold.
STEP_MS = 1500
HOLD_MS = 2500


def _serve(home: Path, scenario_path: Path):
    """The web server on the fake pi, in a thread; returns (settings, stop)."""
    import socket

    import uvicorn

    from figo.web.relay import Relay
    from figo.web.rpc import PiProcess
    from figo.web.server import create_app
    from figo.web.settings import Settings

    os.environ["FIGO_HOME"] = str(home)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    settings = Settings.load(port=port)
    relay = Relay(PiProcess([sys.executable, str(FAKE), str(scenario_path)], cwd=home))
    relay.start()
    server = uvicorn.Server(uvicorn.Config(create_app(settings, relay), host=settings.host,
                                           port=settings.port, log_level="warning"))  # fmt: skip
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started and time.monotonic() < deadline:
        time.sleep(0.05)

    def stop() -> None:
        server.should_exit = True
        thread.join(timeout=5)
        relay.stop()

    return settings, stop


def record(out: Path) -> int:
    from playwright.sync_api import sync_playwright

    from examples.scripts.readme_replay.scenario import (
        STEPS,
        finish_pack,
        scenario,
        stage_pack,
    )
    from figo.web.server import url

    run = json.loads((ASSETS / "run.json").read_text(encoding="utf-8"))
    frames: list[Image.Image] = []
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp) / "home"
        figure = stage_pack(run, ASSETS, home)
        plays = scenario(run, figure)
        path = Path(tmp) / "scenario.json"
        path.write_text(json.dumps(plays, ensure_ascii=False), encoding="utf-8")
        settings, stop = _serve(home, path)
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                page = browser.new_page(viewport=VIEWPORT)
                page.emulate_media(color_scheme="light")
                page.goto(url(settings))
                page.locator("#board-timeline li").first.wait_for()

                def film(ms: int) -> None:
                    for _ in range(ms // FRAME_MS):
                        shot = page.screenshot(type="png")
                        frames.append(Image.open(io.BytesIO(shot)).convert("RGB"))
                        page.wait_for_timeout(FRAME_MS)

                film(STEP_MS)
                for n in range(1, STEPS + 1):
                    page.evaluate("t => api('/api/prompt', {text: t})", f"step-{n}")
                    film(STEP_MS)
                chosen = next(c["name"] for c in run["candidates"] if c["chosen"])
                pick = page.locator(f"#board-strip [data-name={chosen}]")
                pick.hover()
                film(STEP_MS)
                finish_pack(run, figure)
                pick.click()
                page.locator("#transcript", has_text="Blueprint ready").wait_for()
                # The side panel shows the pack's candidates once asked again.
                page.locator(".tabs button[data-tab=candidates]").click()
                film(STEP_MS)
                browser.close()
        finally:
            stop()
    height = round(VIEWPORT["height"] * WIDTH / VIEWPORT["width"])
    small = [f.resize((WIDTH, height), Image.Resampling.LANCZOS) for f in frames]
    # One shared palette keeps the frames from flickering between palettes.
    palette = small[-1].quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    gif = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in small]
    durations = [FRAME_MS] * (len(gif) - 1) + [HOLD_MS]
    out.parent.mkdir(parents=True, exist_ok=True)
    gif[0].save(out, save_all=True, append_images=gif[1:], duration=durations,
                loop=0, optimize=True)  # fmt: skip
    return len(gif)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    count = record(args.out)
    print(f"{args.out}: {count} frames, {args.out.stat().st_size // 1000} KB")


if __name__ == "__main__":
    main()
