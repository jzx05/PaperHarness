"""Download Paper2Poster's papers and author posters next to its parquet.

Usage: python -I fetch.py <dataset dir>
Reads <dir>/data/train-00000-of-00001.parquet (Paper2Poster/Paper2Poster on
Hugging Face, MIT; fetch it through a mirror such as hf-mirror.com when
huggingface.co is slow) and writes <dir>/papers/NNN.pdf, <dir>/posters/NNN.png
and <dir>/manifest.json. Re-running skips files already downloaded and valid.
"""

import io
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import pyarrow.parquet as pq

ROOT = Path(sys.argv[1])
MAGIC = {"pdf": b"%PDF", "png": b"\x89PNG"}
HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) dataset-fetch"}


def fetch(url: str, dest: Path, kind: str) -> str:
    if dest.is_file() and dest.read_bytes()[:4] == MAGIC[kind]:
        return "ok"
    last = ""
    for attempt in range(4):
        try:
            with httpx.Client(follow_redirects=True, timeout=90, headers=HEADERS) as c:
                r = c.get(url)
            if r.status_code != 200:
                last = f"http {r.status_code}"
            elif r.content[:4] == MAGIC[kind]:
                dest.write_bytes(r.content)
                return "ok"
            elif kind == "png" and r.content[:3] == b"\xff\xd8\xff":
                # Some conference sites serve a JPEG under a .png name; keep one format.
                from PIL import Image

                Image.open(io.BytesIO(r.content)).convert("RGB").save(dest, "PNG")
                return "ok"
            else:
                last = f"not a {kind} ({r.headers.get('content-type')})"
        except httpx.HTTPError as e:
            last = type(e).__name__
        time.sleep(3 * (attempt + 1))
    return last


def row(item):
    i, x = item
    paper = ROOT / "papers" / f"{i:03d}.pdf"
    poster = ROOT / "posters" / f"{i:03d}.png"
    p = fetch(x["paper_url"], paper, "pdf")
    q = fetch(x["image_url"], poster, "png")
    print(f"{i:03d} paper={p} poster={q}", flush=True)
    return {
        "id": f"{i:03d}", "title": x["title"], "conference": x["conference"],
        "year": x["year"], "paper_url": x["paper_url"], "image_url": x["image_url"],
        "paper": f"papers/{paper.name}" if p == "ok" else None,
        "poster": f"posters/{poster.name}" if q == "ok" else None,
        "errors": {k: v for k, v in (("paper", p), ("poster", q)) if v != "ok"},
    }  # fmt: skip


def main():
    rows = pq.read_table(ROOT / "data" / "train-00000-of-00001.parquet").to_pylist()
    (ROOT / "papers").mkdir(exist_ok=True)
    (ROOT / "posters").mkdir(exist_ok=True)
    with ThreadPoolExecutor(6) as pool:
        out = list(pool.map(row, enumerate(rows)))
    (ROOT / "manifest.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    bad = [r["id"] for r in out if r["errors"]]
    print(f"DONE {len(out) - len(bad)}/{len(out)} complete; failed: {bad}", flush=True)


main()
