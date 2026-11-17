"""Style inputs of the image requests: references, favorites, built-in styles.

The image model decides how the figure looks (``docs/design.md`` §9), so every
style source acts on the image requests; the SVG follows the blueprint. In
order of precedence:

1. this run's reference images, ``references/`` in the pack (``--ref``);
2. the user's favorites, ``<home>/preferences/*.png``;
3. a built-in style (``--style-preset``), a prompt fragment from ``styles.toml``;
4. nothing: the image system prompt's default look.

At most :data:`MAX_REFERENCES` images go to the model. The user's standing
preferences (``preferences/preferences.md``) and the run's one-line style note
always apply. The harness writes all of it into the user prompt, so a
candidate's ``.txt`` shows exactly what was asked.
"""

from __future__ import annotations

import shutil
import tomllib
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from paperharness.pack import Pack
from paperharness.sources.figures import render_graphic
from paperharness.utils.config import home_dir

#: Reference images sent with one request: enough to show a style, few enough
#: that the model does not average them into mush or copy one.
MAX_REFERENCES = 3
STYLES_PATH = Path(__file__).resolve().parent / "styles.toml"
#: Image suffixes a reference or a favorite may have.
IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg")
#: How the model is told to use the reference images.
REFERENCE_PROMPT = (
    "The attached reference image(s) show the wanted style. Match their layout "
    "conventions, palette, outline and arrow style, typography, and use of icons; "
    "never copy their content, labels, or text."
)


@dataclass(frozen=True)
class Style:
    """A built-in style: a name, a title for people, and an image-prompt fragment."""

    name: str
    title: str
    prompt: str


@cache
def builtin_styles() -> dict[str, Style]:
    table = tomllib.loads(STYLES_PATH.read_text(encoding="utf-8"))
    return {
        name: Style(name, entry["title"], " ".join(entry["prompt"].split()))
        for name, entry in table.items()
    }


def preferences_dir() -> Path:
    return home_dir() / "preferences"


def favorites() -> list[Path]:
    """The favorite images, newest first."""
    directory = preferences_dir()
    if not directory.is_dir():
        return []
    found = [p for p in directory.iterdir() if p.suffix.lower() in IMAGE_SUFFIXES]
    return sorted(found, key=lambda p: p.stat().st_mtime_ns, reverse=True)


def preferences_text() -> str:
    """The user's standing preferences, ``preferences.md``; empty without one."""
    path = preferences_dir() / "preferences.md"
    return path.read_text(encoding="utf-8").strip() if path.is_file() else ""


@dataclass(frozen=True)
class StyleInputs:
    """What one run's image requests carry about style."""

    #: Reference images as ``(file name, PNG bytes)``.
    images: tuple[tuple[str, bytes], ...] = ()
    #: Where the look comes from: ``references``, ``favorites``, ``preset``, or
    #: ``default`` (the image system prompt alone).
    source: str = "default"
    preset: Style | None = None
    #: ``preferences.md``.
    preferences: str = ""
    #: The run's one-line style note (``--style``).
    note: str = ""

    def lines(self) -> list[str]:
        """The paragraphs the user prompt ends with."""
        lines = [REFERENCE_PROMPT] if self.images else []
        if self.preset is not None:
            lines.append(f"Style ({self.preset.title}): {self.preset.prompt}")
        if self.preferences:
            lines.append(f"Standing preferences of the user: {self.preferences}")
        if self.note:
            lines.append(f"Style: {self.note}")
        return lines


def style_inputs(pack: Pack) -> StyleInputs:
    """The style of ``pack``'s image requests, by the precedence of this module."""
    options = pack.options
    common = {"preferences": preferences_text(), "note": options.style.strip()}
    references = references_of(pack)
    if references:
        return StyleInputs(_read(references), "references", **common)
    if chosen := favorites()[:MAX_REFERENCES]:
        return StyleInputs(_read(chosen), "favorites", **common)
    if options.style_preset:
        preset = builtin_styles()[options.style_preset]
        return StyleInputs(source="preset", preset=preset, **common)
    return StyleInputs(**common)


def references_of(pack: Pack) -> list[Path]:
    """The pack's reference images, in the order given, at most :data:`MAX_REFERENCES`."""
    if not pack.references_dir.is_dir():
        return []
    return sorted(pack.references_dir.glob("ref-*.png"))[:MAX_REFERENCES]


def _read(paths: list[Path]) -> tuple[tuple[str, bytes], ...]:
    return tuple((f"style-{p.name}", p.read_bytes()) for p in paths)


def add_reference(pack: Pack, given: str) -> Path:
    """Store a reference image (see :func:`parse_reference`) in the pack as
    ``references/ref-<n>.png``.

    Raises:
        ValueError: If the file is missing, of another kind, or unreadable.
    """
    path, page = parse_reference(given)
    pack.references_dir.mkdir(parents=True, exist_ok=True)
    taken = len(list(pack.references_dir.glob("ref-*.png")))
    destination = pack.references_dir / f"ref-{taken + 1}.png"
    render_graphic(path, destination, page=page)
    return destination


def parse_reference(given: str) -> tuple[Path, int]:
    """A reference as given: a PNG or JPEG file, or a PDF with an optional page
    after ``#``, ``paper.pdf#3`` (default the first page).

    Raises:
        ValueError: If the file is missing or of another kind.
    """
    text, _, page = (
        given.rpartition("#") if ".pdf#" in given.lower() else (given, "", "")
    )
    path = Path(text).expanduser()
    if not path.is_file():
        raise ValueError(f"no such reference image: {text}")
    if path.suffix.lower() not in (*IMAGE_SUFFIXES, ".pdf"):
        raise ValueError(f"a reference must be a PNG, JPEG, or PDF: {path.name}")
    if page and not page.isdigit():
        raise ValueError(f"the page after # must be a number: {given}")
    return path, int(page or 1)


def add_favorite(pack: Pack, candidate: str | None = None) -> Path:
    """Copy one of ``pack``'s images into the favorites.

    ``candidate`` names a blueprint candidate (``c1``, ``c1-e1``); without one
    the chosen blueprint is taken, else the delivered figure.

    Raises:
        ValueError: If the pack has no such image.
    """
    if candidate is not None:
        source = pack.candidates_dir / f"{candidate}.png"
    elif pack.blueprint_path.is_file():
        source = pack.blueprint_path
    else:
        source = pack.exports_dir / "figure.png"
    if not source.is_file():
        raise ValueError(f"{pack.root.name} has no image {source.name} to keep")
    directory = preferences_dir()
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / f"{pack.root.name}-{source.stem}{source.suffix}"
    shutil.copyfile(source, destination)
    return destination
