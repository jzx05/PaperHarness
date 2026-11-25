"""Recompile packs' frozen layouts and count the gate's errors on the result.

The compiler's regression measure: each pack's ``layout.json`` is compiled
again with today's code (and fitted, as ``submit_layout`` does), measured in
the browser, and judged by the gate, before any agent edit. Fewer errors mean
the agent starts closer to a passing figure. The packs are copied to a
temporary folder first, so nothing in them changes.

    python examples/scripts/compile_regression.py              # the committed packs
    python examples/scripts/compile_regression.py -v PACK...   # list each error

On 2026-11-22 the four passed packs compiled to 28 errors (58 before the
compiler placed names where the blueprint writes them).
"""

from __future__ import annotations

import argparse
import shutil
import tempfile
from collections import Counter
from pathlib import Path

from figo.canvas.checks import run_checks
from figo.canvas.measure import Pixels
from figo.canvas.render import open_renderer
from figo.canvas.svg import canvas_box, parse_tree
from figo.figure.compile import compile_layout, write_assets
from figo.figure.fit import fit_text
from figo.figure.layout import load_layout
from figo.figure.pack import Pack
from figo.figure.pipeline import figure_toolkit
from figo.figure.spec import load_spec
from figo.ocr import load_ocr
from figo.utils.config import home_dir

#: The packs the gate passed, committed for this measure.
PASSED = (
    "20261120-2403-05327",
    "20261121-2212-09561",
    "20261121-2301-09474",
    "20261121-2302-03004",
)


def errors(pack: Pack, renderer) -> list:
    """The gate's errors on ``pack``'s layout, compiled and fitted afresh."""
    spec = load_spec(pack.spec_path)
    toolkit = figure_toolkit(pack, spec, renderer, trace_path=pack.root / "trace.jsonl")
    # The canvas the layout was compiled on: the baseline template's.
    baseline = pack.history.read_bytes(0, pack.history.get(0).source_name)
    canvas, _ = canvas_box(parse_tree(baseline.decode("utf-8")))
    compiled = compile_layout(
        load_layout(pack.layout_path), spec,
        Pixels(pack.blueprint_path.read_bytes()), load_ocr(pack.blueprint_ocr_path),
        canvas=(round(canvas.w), round(canvas.h)),
    )  # fmt: skip
    write_assets(compiled, pack.root)
    first = toolkit.measure(compiled.svg, rasterize=False, overlay=False)
    svg = fit_text(compiled.svg, first.scene) if first.scene else compiled.svg
    scene = toolkit.measure(svg, rasterize=False, overlay=False).scene
    report = run_checks(scene, toolkit.checks, toolkit.check_context)
    return [f for f in report.findings if f.severity == "error"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("packs", nargs="*", default=PASSED, help="pack folder names")
    parser.add_argument("-v", "--verbose", action="store_true", help="list each error")
    args = parser.parse_args()
    total: Counter[str] = Counter()
    with open_renderer() as renderer, tempfile.TemporaryDirectory() as tmp:
        for name in args.packs:
            root = Path(tmp) / name
            shutil.copytree(home_dir() / "packs" / name, root)
            found = errors(Pack.open(root), renderer)
            counts = Counter(f.check for f in found)
            total.update(counts)
            print(f"{name}: {len(found)} errors {dict(counts)}")
            for finding in found if args.verbose else ():
                print(f"    {finding.check} | {finding.message}")
    print(f"TOTAL {sum(total.values())} {dict(total)}")


if __name__ == "__main__":
    main()
