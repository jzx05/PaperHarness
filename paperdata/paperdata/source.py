"""A paper's arXiv source package: download once, unpack safely.

The e-print endpoint returns a gzipped tarball for a project and a bare
gzipped ``.tex`` for a single file; a paper submitted as a PDF only returns
the PDF, which this pipeline does not parse. A package is untrusted input from
the network: unpacking refuses absolute paths, ``..``, links, and caps the
number and total size of files before writing any.
"""

from __future__ import annotations

import gzip
import tarfile
from pathlib import Path

from . import http
from .io import write_json
from .roster import USER_AGENT

EPRINT = "https://arxiv.org/e-print/{id}"
MAX_FILES = 2000
MAX_BYTES = 300 * 1024 * 1024


def download(arxiv_id: str, cache: Path) -> Path:
    """The e-print file of ``arxiv_id``, from the cache when it is there."""
    path = cache / "sources" / arxiv_id
    if path.is_file():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    with http.client(timeout=180) as client:
        response = http.get(
            client, EPRINT.format(id=arxiv_id), headers={"User-Agent": USER_AGENT}
        )
        response.raise_for_status()
    if response.content[:4] == b"%PDF":
        raise ValueError(f"{arxiv_id}: source is a PDF, not LaTeX")
    tmp = path.with_suffix(".part")
    tmp.write_bytes(response.content)
    tmp.rename(path)
    return path


def unpack(archive: Path, target: Path) -> Path:
    """The project directory, unpacked once.

    Raises:
        ValueError: If the archive is not a tarball or is larger than allowed.
    """
    if (target / ".complete").is_file():
        return target
    target.mkdir(parents=True, exist_ok=True)
    try:
        with tarfile.open(archive, "r:*") as tar:
            members = tar.getmembers()
            if len(members) > MAX_FILES or sum(m.size for m in members) > MAX_BYTES:
                raise ValueError(f"{archive.name}: too large ({len(members)} files)")
            for member in members:
                name = Path(member.name)
                if (
                    name.is_absolute()
                    or ".." in name.parts
                    or member.issym()
                    or member.islnk()
                ):
                    continue
                tar.extract(member, target, filter="data")
    except tarfile.TarError:
        # A single .tex submitted as one gzipped file.
        (target / "main.tex").write_bytes(gzip.decompress(archive.read_bytes()))
    (target / ".complete").write_text("", encoding="utf-8")
    write_json(target / ".source.json", {"archive": archive.name})
    return target
