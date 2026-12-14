"""Unpacking an arXiv e-print: a tarball, a bare gzipped .tex, unsafe members."""

from __future__ import annotations

import gzip
import io
import tarfile
from pathlib import Path

from paperdata import source


def _tarball(path: Path, files: dict[str, bytes]) -> Path:
    with tarfile.open(path, "w:gz") as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return path


def test_a_tarball_unpacks_its_files(tmp_path: Path) -> None:
    archive = _tarball(tmp_path / "2401.00001", {"main.tex": b"\\begin{document}"})
    target = source.unpack(archive, tmp_path / "out")
    assert (target / "main.tex").read_bytes() == b"\\begin{document}"
    assert (target / ".complete").is_file()


def test_a_single_gzipped_tex_becomes_main_tex(tmp_path: Path) -> None:
    archive = tmp_path / "2401.00002"
    archive.write_bytes(gzip.compress(b"\\documentclass{article}"))
    target = source.unpack(archive, tmp_path / "out")
    assert (target / "main.tex").read_bytes() == b"\\documentclass{article}"


def test_members_that_escape_the_target_are_skipped(tmp_path: Path) -> None:
    archive = _tarball(tmp_path / "2401.00003", {"../escape.tex": b"x", "ok.tex": b"y"})
    target = source.unpack(archive, tmp_path / "out")
    assert (target / "ok.tex").is_file()
    assert not (tmp_path / "escape.tex").exists()
