"""``paperdata``: the collection's stages, one command each.

    paperdata roster                 the volume's official paper list
    paperdata match  --limit 20      each paper's arXiv id
    paperdata fetch  --limit 20      the LaTeX source
    paperdata extract --limit 20     sections, figures, captions
    paperdata render --limit 20      one PNG per figure
    paperdata sample --limit 20      the chain above, copied into a reviewable folder
    paperdata gallery --dir sample-icml2026
    paperdata export --dir sample-icml2026 --out exports/test_meta.json

Every stage keeps its result on disk and skips what is done, so a stage that
stopped can be run again.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

import pymupdf

from . import export, extract, gallery, match, overview, render, roster, score, source
from .io import data_dir, read_json, write_json

INDEX = roster.ICML2026


def _cache() -> Path:
    return data_dir("cache")


def _papers() -> Path:
    return data_dir("papers")


def _entries(limit: int) -> list[roster.Entry]:
    entries = roster.fetch(INDEX, _cache())
    return entries[:limit] if limit else entries


def cmd_roster(args: argparse.Namespace) -> int:
    entries = _entries(args.limit)
    print(f"{len(entries)} papers")
    for entry in entries[:5]:
        print(f"  {entry.key}  {entry.title[:80]}")
    return 0


def cmd_match(args: argparse.Namespace) -> int:
    entries = _entries(args.limit)
    found = match.match(entries, _cache())
    print(f"matched {len(found)} of {len(entries)}")
    return 0


def _matched(limit: int) -> list[tuple[roster.Entry, match.Match]]:
    """Roster entries with their arXiv match, up to ``limit`` matched ones.

    A limited run walks the roster in order and stops once it has enough, so a
    sample of twenty papers asks arXiv about twenty-odd, not about all 6,552.
    """
    entries = _entries(0)
    if limit:
        # Spread the sample over the roster: its first pages are the papers whose
        # first author sorts first, not a sample of the volume.
        step = max(1, len(entries) // (limit * 6))
        pairs = []
        for entry in entries[::step]:
            found = match.match([entry], _cache())
            if found:
                pairs.append((entry, found[0]))
            if len(pairs) >= limit:
                return pairs
        return pairs
    matches = {m.key: m for m in match.match(entries, _cache())}
    return [(e, matches[e.key]) for e in entries if e.key in matches]


def _frozen(name: str) -> Path:
    """Where a sample keeps the arXiv ids it was drawn with."""
    return data_dir("cache", "samples") / f"{name}.json"


def _pairs(args: argparse.Namespace) -> list[tuple[roster.Entry, match.Match]]:
    """The papers a stage works on: a sample's frozen list, else the first ``limit``.

    A sample is drawn once and written down. Matching more papers later changes
    what ``_matched(limit)`` returns, so a rebuild that redrew would swap papers
    under a reviewer who has already started.
    """
    name = getattr(args, "name", None)
    path = _frozen(name) if name else None
    if path is not None and path.is_file():
        ids = read_json(path)["arxiv_ids"]
        kept = read_json(_cache() / "matches.json", default={}) or {}
        by_id = {v["arxiv_id"]: (k, v) for k, v in kept.items() if v}
        entries = {e.key: e for e in _entries(0)}
        return [
            (entries[by_id[i][0]], match.Match(**by_id[i][1]))
            for i in ids
            if i in by_id and by_id[i][0] in entries
        ]
    pairs = _matched(args.limit)
    if path is not None:
        write_json(path, {"arxiv_ids": [found.arxiv_id for _, found in pairs]})
    return pairs


def cmd_fetch(args: argparse.Namespace) -> int:
    for _, found in _pairs(args):
        package = _papers() / found.arxiv_id
        archive = source.download(found.arxiv_id, _cache())
        try:
            source.unpack(archive, package / "source")
        except ValueError as error:
            print(f"{found.arxiv_id}: {error}")
    print(f"{len(list(_papers().glob('*/source')))} projects on disk")
    return 0


def _read_paper(package: Path) -> dict:
    return read_json(package / "paper.json") or {}


def cmd_extract(args: argparse.Namespace) -> int:
    for entry, found in _pairs(args):
        package = _papers() / found.arxiv_id
        if not (package / "source").is_dir():
            continue
        try:
            paper = _extract(entry, found, package)
        except (ValueError, OSError) as error:
            print(f"{found.arxiv_id}: {error}")
            continue
        paper = _keep_renders(paper, _read_paper(package))
        write_json(package / "paper.json", paper)
        print(
            f"{found.arxiv_id}: {len(paper['figures'])} figures, method {len(paper['method'])} chars"
        )
    return 0


def _keep_renders(paper: dict, previous: dict) -> dict:
    """Re-reading the source keeps what rendering already produced.

    ``extract`` rewrites ``paper.json``; the PNGs it names are still on disk,
    and their size, origin and errors belong to this paper's figures.
    """
    done = {figure["number"]: figure for figure in previous.get("figures") or []}
    for figure in paper["figures"]:
        old = done.get(figure["number"])
        if old:
            for key in ("image", "source", "width", "height", "error"):
                if key in old:
                    figure[key] = old[key]
    paper["compile_error"] = previous.get("compile_error")
    return paper


def _extract(entry: roster.Entry, found: match.Match, package: Path) -> dict:
    project = package / "source"
    tex = extract.main_tex(project)
    text = extract.inline(project, tex)
    sections = extract.sections(text)
    figures = extract.figures(project, text)
    return {
        "key": entry.key,
        "title": entry.title,
        "authors": entry.authors,
        "venue": entry.venue,
        "pages": entry.pages,
        "pmlr": entry.abs_url,
        "arxiv_id": found.arxiv_id,
        "arxiv_url": f"https://arxiv.org/abs/{found.arxiv_id}",
        "license": found.license,
        "main_tex": str(tex.relative_to(project)),
        "method": extract.method_section(sections),
        "sections": [{"title": s.title, "chars": len(s.text)} for s in sections],
        "figures": [
            {
                "number": figure.number,
                "caption": figure.caption,
                "label": figure.label,
                "graphics": figure.graphics,
                "width_fraction": figure.width_fraction,
                "image": None,
                "source": None,
                "error": None,
            }
            for figure in figures
        ],
    }


def cmd_render(args: argparse.Namespace) -> int:
    for _, found in _pairs(args):
        package = _papers() / found.arxiv_id
        paper = _read_paper(package)
        if not paper:
            continue
        project = package / "source"
        tex = extract.main_tex(project)
        figures = extract.figures(project, extract.inline(project, tex))
        pdf, compile_error = None, ""
        try:
            pdf = render.compile_pdf(project, tex)
        except (RuntimeError, OSError) as error:
            compile_error = str(error).strip()
        made = failed = 0
        for figure, record in zip(figures, paper["figures"], strict=True):
            out = package / "figures" / f"fig{figure.number:02d}.png"
            try:
                record["source"] = render.render_figure(figure, pdf, out)
                with pymupdf.open(out) as image:
                    record["width"], record["height"] = (
                        image[0].rect.width,
                        image[0].rect.height,
                    )
                record["image"] = str(out.relative_to(package))
                record["error"] = None
                made += 1
            except (ValueError, RuntimeError, OSError) as error:
                record["error"] = f"{type(error).__name__}: {error}"
                failed += 1
        paper["compile_error"] = compile_error or None
        write_json(package / "paper.json", paper)
        state = "ok" if pdf else "failed"
        print(f"{found.arxiv_id}: {made} rendered, {failed} failed, compile {state}")
    return 0


def cmd_sample(args: argparse.Namespace) -> int:
    """Process ``limit`` papers and copy them into a folder a reviewer can open."""
    if args.reset:
        _frozen(args.name).unlink(missing_ok=True)
    for command in (cmd_fetch, cmd_extract, cmd_render):
        command(argparse.Namespace(limit=args.limit, name=args.name))
    return _copy_sample(args)


def cmd_manifest(args: argparse.Namespace) -> int:
    """Rebuild the sample folder from ``data/papers`` alone: no download, no compile."""
    return _copy_sample(args)


def _copy_sample(args: argparse.Namespace) -> int:
    target = data_dir(args.name)
    if target.exists() and args.reset:
        shutil.rmtree(target)
    target.mkdir(parents=True, exist_ok=True)
    figures = []
    papers = []
    for _, found in _pairs(args):
        package = _papers() / found.arxiv_id
        paper = _read_paper(package)
        if not paper:
            continue
        kept = []
        for figure in paper["figures"]:
            if not figure.get("image"):
                continue
            # Only method overviews go to the reviewer; an unclear caption drops the figure.
            verdict = overview.judge(
                figure["caption"], figure.get("width") or 0, figure.get("height") or 0
            )
            if not verdict.keep:
                continue
            src = package / figure["image"]
            dest = (
                target / "figures" / f"{found.arxiv_id}-fig{figure['number']:02d}.png"
            )
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
            guess = score.guess(
                figure["number"],
                figure["caption"],
                paper["title"],
                figure.get("width", 0),
                figure.get("height", 0),
            )
            kept.append(figure["number"])
            figures.append(
                {
                    "id": f"icml2026/{found.arxiv_id}/fig{figure['number']:02d}",
                    "image": str(dest.relative_to(target)),
                    "paper_title": paper["title"],
                    "caption": figure["caption"],
                    "arxiv_url": paper["arxiv_url"],
                    "number": figure["number"],
                    "width": figure.get("width"),
                    "height": figure.get("height"),
                    "score": guess.score,
                    "overview_reason": verdict.reason,
                    "labels": guess.labels,
                    "structure": guess.structure,
                    "topic": guess.topic,
                }
            )
        paper = dict(
            paper, figures=[f for f in paper["figures"] if f["number"] in kept]
        )
        # A paper with no overview figure has nothing for the reviewer.
        if kept:
            papers.append(paper)
    write_json(target / "manifest.json", {"papers": papers, "figures": figures})
    write_json(target / "selection.example.json", {"kept": []})
    gallery.write(target, figures)
    print(f"{target}: {len(papers)} papers, {len(figures)} figures")
    return 0


def cmd_gallery(args: argparse.Namespace) -> int:
    sample = Path(args.dir)
    manifest = read_json(sample / "manifest.json") or {}
    path = gallery.write(sample, manifest.get("figures") or [])
    print(path)
    return 0


def cmd_select(args: argparse.Namespace) -> int:
    """Keep the figures a reviewer picked: ``selection.json`` -> ``selected.json``."""
    sample = Path(args.dir)
    manifest = read_json(sample / "manifest.json") or {}
    selection = read_json(Path(args.file)) or {}
    kept = set(selection.get("kept") or [])
    figures = [
        figure for figure in manifest.get("figures") or [] if figure["id"] in kept
    ]
    ids = {figure["id"].split("/")[1] for figure in figures}
    papers = [
        paper for paper in manifest.get("papers") or [] if paper["arxiv_id"] in ids
    ]
    write_json(sample / "selected.json", {"papers": papers, "figures": figures})
    missing = kept - {figure["id"] for figure in figures}
    if missing:
        print(f"{len(missing)} kept id(s) are not in the manifest, e.g. {min(missing)}")
    print(
        f"{sample / 'selected.json'}: {len(figures)} figures from {len(papers)} papers"
    )
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    sample = Path(args.dir)
    name = "selected.json" if args.selected else "manifest.json"
    manifest = read_json(sample / name) or {}
    entries = export.build(manifest, sample)
    out = Path(args.out)
    write_json(out, entries)
    print(f"{out}: {len(entries)} figures")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="paperdata")
    parser.add_argument(
        "--limit", type=int, default=0, help="stop after this many papers"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for name, handler in (
        ("roster", cmd_roster),
        ("match", cmd_match),
        ("fetch", cmd_fetch),
        ("extract", cmd_extract),
        ("render", cmd_render),
        ("sample", cmd_sample),
        ("manifest", cmd_manifest),
        ("gallery", cmd_gallery),
        ("select", cmd_select),
        ("export", cmd_export),
    ):
        sub = commands.add_parser(name)
        sub.add_argument("--limit", type=int, default=0)
        if name == "sample":
            sub.add_argument("--name", default="sample-icml2026")
            sub.add_argument("--reset", action="store_true")
        if name == "manifest":
            sub.add_argument("--name", default="sample-icml2026")
            sub.add_argument("--reset", action="store_true")
        if name in ("gallery", "export", "select"):
            sub.add_argument("--dir", required=True)
        if name == "select":
            sub.add_argument("--file", required=True)
        if name == "export":
            sub.add_argument("--out", required=True)
            sub.add_argument(
                "--selected", action="store_true", help="export selected.json only"
            )
        sub.set_defaults(handler=handler)
    args = parser.parse_args(argv)
    return args.handler(args)


if __name__ == "__main__":
    sys.exit(main())
