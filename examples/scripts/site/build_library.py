"""Build the showcase site's library data from ``library/paper/`` and ``library/poster/``.

Usage::

    python examples/scripts/site/build_library.py --out <site repository>

Writes ``data/library.json`` with a 480 px thumbnail and a 1400 px large image
(both WebP) per method figure under ``img/library/``, and ``data/posters.json``
with the same per conference poster under ``img/posters/``. An image whose
output is newer than its source is left alone, so a rerun changes nothing in git.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from PIL import Image

THUMB_WIDTH = 480
LARGE_WIDTH = 1400
POSTER_LARGE = 1400
WEBP_QUALITY = 80


# Commands whose backslash the library lost inside math ("$mathcal{X}$"). Limited to
# these names, and to text between dollar signs, so an English word before a brace stays.
_LOST_BACKSLASH = re.compile(
    r"(?<![\\A-Za-z])(mathcal|mathbf|mathrm|mathbb|mathit|texttt|textbf|textit|textsc|"
    r"emph|boldsymbol)(?=\s*\{)"
)


def clean_text(text: str) -> str:
    """Captions come from LaTeX: ``\\textbf{Left: x.} We use $\\mathcal{L}$`` -> ``Left: x. We use L``."""
    text = re.sub(r"\\(?:cite|citep|citet|ref|cref|Cref|label)\*?\{[^{}]*\}", "", text)
    text = re.sub(
        r"\$([^$]*)\$", lambda m: _LOST_BACKSLASH.sub(r"\\\1", m.group(1)), text
    )
    text = text.replace("~", " ").replace("$", "")
    # Unwrap \cmd{...} from the inside out, so nested commands lose their wrappers too.
    previous = None
    while previous != text:
        previous = text
        text = re.sub(r"\\[A-Za-z]+\*?\s*\{([^{}]*)\}", r"\1", text)
    text = re.sub(r"\\[A-Za-z]+\*?", "", text).replace("\\", "")
    text = re.sub(r"([_^])\{([^{}\s]{1,12})\}", r"\1\2", text)  # "L_{dis}" -> "L_dis"
    text = re.sub(
        r"\b(?:red|blue|green|gray|orange|purple|cyan)\{([^{}]*)\}", r"\1", text
    )
    # Spaced-out math from a PDF reader ("X ^ { 2 }") -> "X^2".
    text = re.sub(r"\s*([_^])\s*\{ ([^{}]*?) \}", r"\1\2", text)
    # "{ H }" with a space after the brace is a symbol a PDF reader spaced out: drop the braces.
    text = re.sub(r"\{ ([^{}]*?) \}", r"\1", text)
    return re.sub(r"[ \t]{2,}", " ", text).strip()


def clean_title(title: str) -> str:
    """Titles in the library carry LaTeX: ``$\\mathcal{X}^2$-DFD`` -> ``X^2-DFD``."""
    return clean_text(title)


def _strip_markdown_bold(text: str) -> str:
    return re.sub(r"\*\*([^*]+)\*\*", r"\1", text)


def _first_sentence(caption: str) -> str:
    # The caption's own first sentence, kept whole: "Figure 3: ..." is one.
    match = re.search(r"^(.+?[.!?])(\s|$)", caption.strip(), flags=re.DOTALL)
    return (match.group(1) if match else caption.strip()).replace("\n", " ")


def _paper_url(arxiv: str) -> str | None:
    """The index holds a bare id ("2403.07304") or, for paperdata, a full abs URL."""
    if not arxiv:
        return None
    return arxiv if arxiv.startswith("http") else f"https://arxiv.org/abs/{arxiv}"


def to_record(entry: dict, slug: str, size: tuple[int, int]) -> dict:
    """One library figure as the page reads it; ``size`` is the thumbnail's."""
    origin = entry.get("origin") or {}
    caption = clean_text(entry.get("caption") or "")
    structure = entry["structure"]
    return {
        "id": entry["id"],
        "title": clean_title(entry["paper"]),
        "subtitle": _first_sentence(caption)
        if caption
        else structure.replace("_", " "),
        "topics": list(entry["topics"]),
        "structure": structure,
        "source": origin.get("dataset", ""),
        "license": origin.get("license") or None,
        "paperUrl": _paper_url(origin.get("arxiv") or ""),
        "caption": caption,
        "analysis": _strip_markdown_bold((entry.get("analysis") or "").strip()),
        "thumb": f"img/library/thumbs/{slug}.webp",
        "large": f"img/library/large/{slug}.webp",
        "w": size[0],
        "h": size[1],
    }


def _write_resized(source: Path, target: Path, width: int) -> tuple[int, int]:
    """Save ``source`` at ``width`` (never enlarged); return the saved size."""
    with Image.open(source) as image:
        image = image.convert("RGB")
        if image.width > width:
            image = image.resize(
                (width, round(image.height * width / image.width)),
                Image.Resampling.LANCZOS,
            )
        if not (target.is_file() and target.stat().st_mtime >= source.stat().st_mtime):
            target.parent.mkdir(parents=True, exist_ok=True)
            image.save(target, "WEBP", quality=WEBP_QUALITY, method=6)
        return image.size


def build(library: Path, out: Path) -> int:
    """Write the site's library data and images; return the number of figures."""
    entries = json.loads((library / "index.json").read_text(encoding="utf-8"))
    items = []
    for entry in entries:
        dataset, name = entry["id"].split("/", 1)
        (source,) = library.glob(f"*/{dataset}/{name}.png")
        slug = entry["id"].replace("/", "__")
        _write_resized(source, out / f"img/library/large/{slug}.webp", LARGE_WIDTH)
        size = _write_resized(
            source, out / f"img/library/thumbs/{slug}.webp", THUMB_WIDTH
        )
        items.append(to_record(entry, slug, size))
    _write_index(out, "library", items)
    return len(items)


def to_poster_record(entry: dict, slug: str, size: tuple[int, int]) -> dict:
    """One conference poster as the page reads it; ``size`` is the thumbnail's."""
    origin = entry.get("origin") or {}
    abstract = clean_text(entry.get("abstract") or "")
    return {
        "id": entry["id"],
        "title": clean_title(entry["paper"]),
        "subtitle": _first_sentence(abstract) if abstract else entry["layout"],
        "topics": list(entry["topics"]),
        "structure": entry["layout"],
        "orientation": entry["orientation"],
        "venue": origin.get("venue", ""),
        "source": origin.get("dataset", ""),
        "license": None,
        "paperUrl": origin.get("paper") or None,
        "caption": abstract,
        "analysis": _strip_markdown_bold((entry.get("analysis") or "").strip()),
        "thumb": f"img/posters/thumbs/{slug}.webp",
        "large": f"img/posters/large/{slug}.webp",
        "w": size[0],
        "h": size[1],
    }


def build_posters(library: Path, out: Path) -> int:
    """Write the site's poster data and images; return the number of posters."""
    entries = json.loads((library / "index.json").read_text(encoding="utf-8"))
    items = []
    for entry in entries:
        dataset, name = entry["id"].split("/", 1)
        (source,) = library.glob(f"{entry['orientation']}/*/{dataset}/{name}.jpg")
        slug = entry["id"].replace("/", "__")
        _write_resized(source, out / f"img/posters/large/{slug}.webp", POSTER_LARGE)
        size = _write_resized(
            source, out / f"img/posters/thumbs/{slug}.webp", THUMB_WIDTH
        )
        items.append(to_poster_record(entry, slug, size))
    _write_index(out, "posters", items)
    return len(items)


# What the grid needs to draw a card stays in the index; the long text goes beside it.
LONG_TEXT = ("caption", "analysis")


def _write_index(out: Path, name: str, items: list[dict]) -> None:
    """Write ``data/<name>.json`` (the grid) and ``data/<name>-text.json`` (the text).

    The grid file is what the page waits for, so it holds only what a card shows;
    the caption and analysis, most of the bytes, load after it for search and the
    dialog, keyed by figure id.
    """
    data = out / "data"
    data.mkdir(parents=True, exist_ok=True)
    text = {item["id"]: {k: item.pop(k) for k in LONG_TEXT} for item in items}
    index = {"count": len(items), "text": f"data/{name}-text.json", "items": items}
    # Compact separators: these files are fetched by every visitor.
    (data / f"{name}.json").write_text(
        json.dumps(index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
    (data / f"{name}-text.json").write_text(
        json.dumps(text, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build the showcase site's library data."
    )
    parser.add_argument("--out", type=Path, required=True, help="the site repository")
    parser.add_argument("--library", type=Path, default=Path("library/paper"))
    parser.add_argument("--posters", type=Path, default=Path("library/poster"))
    args = parser.parse_args()
    print(f"{build(args.library, args.out)} figures written to {args.out}")
    print(f"{build_posters(args.posters, args.out)} posters written to {args.out}")


if __name__ == "__main__":
    main()
