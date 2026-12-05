"""The reviewer's page: one card per figure, pick the good ones, save the list.

It is one self-contained HTML file next to the figures, with no network: the
images load from ``figures/`` relative to it, and the picks are kept in the
browser's local storage and saved as ``selection.json`` when the reviewer is
done. Whoever gets the sample opens ``index.html`` and does not need Python.
"""

from __future__ import annotations

import json
from pathlib import Path

import pymupdf

#: A reviewer's page shows thumbnails; the full figure is one click away.
THUMB_SIDE = 900
THUMB_QUALITY = 82
PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Method figures to review</title>
<style>
  :root { color-scheme: light dark; --line: #d0d5dd; --muted: #667085; --pick: #12b76a; }
  * { box-sizing: border-box; }
  body { margin: 0; font: 15px/1.5 system-ui, sans-serif; }
  header { position: sticky; top: 0; z-index: 2; padding: 12px 20px; background: canvas;
           border-bottom: 1px solid var(--line); display: flex; gap: 16px; align-items: center; }
  header h1 { font-size: 16px; margin: 0; }
  header .count { color: var(--muted); }
  header button { margin-left: auto; padding: 6px 14px; border-radius: 6px;
                  border: 1px solid var(--line); background: canvas; cursor: pointer; }
  main { padding: 20px; display: grid; gap: 20px;
         grid-template-columns: repeat(auto-fill, minmax(360px, 1fr)); }
  article { border: 1px solid var(--line); border-radius: 10px; overflow: hidden; display: flex;
            flex-direction: column; }
  article.picked { border-color: var(--pick); box-shadow: 0 0 0 2px var(--pick); }
  article a img { display: block; width: 100%; background: #fff; object-fit: contain; max-height: 420px; }
  article .body { padding: 10px 12px; display: flex; flex-direction: column; gap: 6px; }
  article .title { font-weight: 600; font-size: 13px; }
  article .caption { color: var(--muted); font-size: 12px; max-height: 5.5em; overflow: hidden; }
  article .meta { color: var(--muted); font-size: 11px; display: flex; gap: 10px; flex-wrap: wrap; }
  article label { display: flex; gap: 8px; align-items: center; font-size: 12px; cursor: pointer; }
  a { color: inherit; }
</style>
</head>
<body>
<header>
  <h1>Method figures</h1>
  <span class="count" id="count"></span>
  <button id="save">Save selection.json</button>
</header>
<main id="cards"></main>
<script>
const figures = __FIGURES__;
const picked = new Set(JSON.parse(localStorage.getItem("picked") || "[]"));
const cards = document.getElementById("cards");
for (const figure of figures) {
  const card = document.createElement("article");
  card.innerHTML = `
    <a href="${figure.image}" target="_blank"><img loading="lazy" src="${figure.thumb || figure.image}" alt=""></a>
    <div class="body">
      <div class="title">${figure.paper_title}</div>
      <div class="caption">${figure.caption}</div>
      <div class="meta">
        <span>${figure.id}</span><span>score ${figure.score}</span><span>${figure.topic}</span>
        <a href="${figure.arxiv_url}" target="_blank">arXiv</a>
      </div>
      <label><input type="checkbox" data-id="${figure.id}"> keep</label>
    </div>`;
  const box = card.querySelector("input");
  box.checked = picked.has(figure.id);
  card.classList.toggle("picked", box.checked);
  box.addEventListener("change", () => {
    box.checked ? picked.add(figure.id) : picked.delete(figure.id);
    card.classList.toggle("picked", box.checked);
    localStorage.setItem("picked", JSON.stringify([...picked]));
    update();
  });
  cards.append(card);
}
function update() {
  document.getElementById("count").textContent = `${picked.size} of ${figures.length} kept`;
}
update();
document.getElementById("save").addEventListener("click", () => {
  const blob = new Blob([JSON.stringify({kept: [...picked]}, null, 1)], {type: "application/json"});
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "selection.json";
  link.click();
});
</script>
</body>
</html>
"""


def write(sample: Path, figures: list[dict]) -> Path:
    """Write ``sample/index.html`` for ``figures``; returns its path."""
    for figure in figures:
        source = sample / figure["image"]
        if source.is_file():
            figure["thumb"] = str(thumbnail(source, sample))
    ordered = sorted(figures, key=lambda f: (-f["score"], f["id"]))
    html = PAGE.replace("__FIGURES__", json.dumps(ordered, ensure_ascii=False))
    path = sample / "index.html"
    path.write_text(html, encoding="utf-8")
    return path


def thumbnail(source: Path, sample: Path) -> Path:
    """A page-sized JPEG beside the original, made once."""
    target = sample / "thumbs" / f"{source.stem}.jpg"
    if target.is_file():
        return target.relative_to(sample)
    target.parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open(source) as image:
        page = image[0]
        zoom = min(THUMB_SIDE / max(page.rect.width, page.rect.height), 1.0)
        pixmap = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
        target.write_bytes(pixmap.tobytes("jpg", jpg_quality=THUMB_QUALITY))
    return target.relative_to(sample)
