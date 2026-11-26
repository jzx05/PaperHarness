"""The look of the figures the user likes, in words (``preferences.md``).

``<home>/preferences/liked/`` holds figures the user likes. At the start of a
run the pictures are shown to the agent's model once and what they share is
written to ``preferences/preferences.md``, which every image request carries
(:func:`figo.figure.style.preferences_text`). The file's first line records a
hash of the pictures read, so an unchanged folder costs nothing and a changed
one is read again. The file is generated: edits are overwritten.
"""

from __future__ import annotations

import hashlib
import io
import logging
import re
from pathlib import Path

from figo.planner.base import Consult
from figo.utils.config import home_dir

logger = logging.getLogger(__name__)

#: What the user's liked pictures may be.
SUFFIXES = (".png", ".jpg", ".jpeg")
#: Pictures shown at once (the newest), each scaled to this longest side.
MAX_PICTURES = 12
SIDE = 768
#: The first line of ``preferences.md``: which pictures its text came from.
HEADER = re.compile(r"\A<!-- liked: ([0-9a-f]+) -->\n?")
LIKED_PROMPT = """\
The attached pictures are method figures from papers that I like. Write what \
most of them share in their look, for an image model that will draw a new figure \
in that look: at most 5 sentences of plain prose covering the palette, how \
modules, data and operations are drawn, depth (zones, shadows, 3D) and how \
much white space there is. Leave out line weights, arrow styles, typefaces, what \
only one or two show, what any figure is about, its words, and any count of \
modules or panels. \
Answer with the sentences only."""


def refresh_liked_summary(consult: Consult | None) -> bool:
    """Write ``preferences.md`` from the liked pictures when they changed.

    Returns whether it was rewritten. Without pictures or a ``consult`` the
    file stays as it is; a failing ``consult`` only logs a warning, because the
    run does not need the summary.
    """
    pictures = _pictures()
    if not pictures or consult is None:
        return False
    digest = _digest(pictures)
    path = home_dir() / "preferences" / "preferences.md"
    if path.is_file():
        match = HEADER.match(path.read_text(encoding="utf-8"))
        if match and match.group(1) == digest:
            return False
    try:
        files = {f"liked-{n}.jpg": _scaled(p) for n, p in enumerate(pictures, 1)}
        summary = " ".join(
            consult(LIKED_PROMPT, files, title="Style preferences").split()
        )
    except Exception as error:  # the summary is optional  # noqa: BLE001
        logger.warning("liked pictures not summarized: %s", error)
        return False
    if not summary:
        logger.warning("liked pictures not summarized: empty answer")
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"<!-- liked: {digest} -->\n{summary}\n", encoding="utf-8")
    return True


def strip_header(text: str) -> str:
    """``preferences.md`` without its hash line, as the image requests carry it."""
    return HEADER.sub("", text, count=1).strip()


def _pictures() -> list[Path]:
    folder = home_dir() / "preferences" / "liked"
    if not folder.is_dir():
        return []
    found = [p for p in folder.iterdir() if p.suffix.lower() in SUFFIXES]
    found.sort(key=lambda p: p.stat().st_mtime_ns, reverse=True)
    return sorted(found[:MAX_PICTURES])


def _digest(pictures: list[Path]) -> str:
    """Of the prompt and the contents, so a fresh clone (new file times) reads
    nothing again and a reworded prompt does."""
    sha = hashlib.sha256(LIKED_PROMPT.encode("utf-8"))
    for path in pictures:
        sha.update(path.name.encode("utf-8") + b"\0" + path.read_bytes())
    return sha.hexdigest()[:16]


def _scaled(path: Path) -> bytes:
    from PIL import Image

    picture = Image.open(path).convert("RGB")
    picture.thumbnail((SIDE, SIDE))
    out = io.BytesIO()
    picture.save(out, "JPEG", quality=85)
    return out.getvalue()
