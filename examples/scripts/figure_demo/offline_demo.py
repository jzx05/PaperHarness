"""Run the scripted demo offline: the demo's blueprint stands in for the image model.

    python examples/scripts/figure_demo/offline_demo.py [--pack DIR]

Every other step is the product's own: the spec session, the candidate (one,
the demo blueprint), its OCR screening, the choice (taken as recommended),
the layout and its compilation, the gate, and delivery. No model, no network.
``PAPERHARNESS_HOME`` decides where the pack goes, as for the CLI; the image
models of ``config.toml`` are replaced by one placeholder that is never called.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pack", type=Path, help="pack directory (default: a new one)")
    args = parser.parse_args()

    from paperharness.cli.main import main as cli
    from paperharness.figure import blueprint
    from paperharness.imagegen import ImageModel, ImageResult, ImageSettings

    png = (HERE / "blueprint.png").read_bytes()

    def generate(prompt: str, **kwargs: object) -> ImageResult:
        return ImageResult(png, {"model": "offline-demo", "prompt": prompt})

    blueprint.generate_image = generate  # the one call that would reach a model
    with tempfile.TemporaryDirectory() as scratch:
        # The script names its files relative to this directory.
        script = json.loads((HERE / "script.json").read_text(encoding="utf-8"))
        for steps in script.values():
            for step in steps if isinstance(steps, list) else []:
                if "content_file" in step.get("args", {}):
                    step["args"]["content_file"] = str(
                        HERE / step["args"]["content_file"]
                    )
        path = Path(scratch) / "script.json"
        path.write_text(json.dumps(script), encoding="utf-8")
        command = [
            "new", str(ROOT / "examples" / "papers" / "tinyloop.md"),
            "--planner", "scripted", "--script", str(path), "--no-ask",
        ]  # fmt: skip
        if args.pack:
            command += ["--pack", str(args.pack)]
        # One candidate from a placeholder model, whatever config.toml says.
        placeholder = ImageSettings(
            models=[ImageModel(api="openai", model="offline-demo", base_url="-")]
        )
        ImageSettings.from_config = classmethod(lambda cls, *a, **k: placeholder)
        return cli(command)


if __name__ == "__main__":
    sys.exit(main())
