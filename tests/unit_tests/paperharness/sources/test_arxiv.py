"""arXiv input: IDs, metadata, polite downloading, and unpacking an untrusted package.

Nothing here reaches the network: the client gets a mock transport, and its clock
and sleep are fakes, so the three-second request interval is checked without waiting.
"""

from __future__ import annotations

import gzip
import io
import tarfile
import zipfile
from pathlib import Path

import httpx
import pytest

from paperharness.sources.arxiv import (
    MIN_INTERVAL_S,
    ArxivClient,
    ArxivError,
    ArxivId,
    SourceError,
    parse_record,
    unpack_source,
)
from tests.unit_tests.helpers import tarball

ATOM = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
  <title>arXiv Query</title>
  <entry>
    <id>http://arxiv.org/abs/2605.11987v2</id>
    <updated>2026-05-20T10:00:00Z</updated>
    <published>2026-05-12T09:00:00Z</published>
    <title>Random-Set
      Graph Neural Networks</title>
    <summary>  We replace the softmax
      with a belief head.  </summary>
    <author><name>Tommy Woodley</name></author>
    <author><name>Fabio Cuzzolin</name></author>
    <arxiv:comment>9 pages</arxiv:comment>
    <category term="cs.LG"/><category term="stat.ML"/>
  </entry>
</feed>"""

ERROR_ATOM = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/api/errors#incorrect_id_format_for_1</id>
    <title>Error</title><summary>incorrect id format</summary>
  </entry>
</feed>"""

PDF = b"%PDF-1.7\n" + b"x" * 200
TAR = tarball({"main.tex": b"\\documentclass{article}", "fig/a.png": b"png"})


class Network:
    """A scripted arXiv: records every request, answers by URL path."""

    def __init__(
        self, routes: dict[str, list[httpx.Response] | httpx.Response]
    ) -> None:
        self.routes = routes
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        for path, answer in self.routes.items():
            if request.url.path.endswith(path):
                if isinstance(answer, list):
                    return answer.pop(0) if len(answer) > 1 else answer[0]
                return answer
        return httpx.Response(404)

    @property
    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self)


class Clock:
    """A clock that only moves when the code sleeps."""

    def __init__(self) -> None:
        self.now = 1_000.0
        self.sleeps: list[float] = []

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


def _client(
    tmp_path: Path, network: Network, clock: Clock | None = None
) -> ArxivClient:
    clock = clock or Clock()
    return ArxivClient(
        tmp_path / "cache", transport=network.transport, sleep=clock.sleep, clock=clock
    )


# ---------------------------------------------------------------------------
# Identifiers
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "base", "version"),
    [
        ("2605.11987", "2605.11987", None),
        ("2605.11987v2", "2605.11987", 2),
        ("arXiv:2605.11987v1", "2605.11987", 1),
        ("ARXIV: 2401.01326", "2401.01326", None),
        ("0704.0001", "0704.0001", None),  # five digits arrived in 2015, four before
        ("https://arxiv.org/abs/2605.11987", "2605.11987", None),
        ("https://arxiv.org/pdf/2605.11987v3.pdf", "2605.11987", 3),
        ("http://export.arxiv.org/e-print/2605.11987", "2605.11987", None),
        ("arxiv.org/abs/2605.11987?context=cs", "2605.11987", None),
        ("hep-th/9901001", "hep-th/9901001", None),
        ("https://arxiv.org/abs/hep-th/9901001v2", "hep-th/9901001", 2),
        ("math.GT/0309136", "math.GT/0309136", None),
    ],
)
def test_ids_and_urls_name_a_paper(text: str, base: str, version: int | None) -> None:
    parsed = ArxivId.parse(text)
    assert parsed is not None and (parsed.base, parsed.version) == (base, version)


@pytest.mark.parametrize(
    "text",
    [
        "paper.pdf",
        "2605.11987.pdf",  # a file name, not an ID
        "tinyloop.md",
        "12345",
        "2605.119",  # too few digits
        "26051.1987",
        "https://example.com/abs/2605.11987",
        "",
    ],
)
def test_things_that_are_not_ids_are_not_parsed(text: str) -> None:
    assert ArxivId.parse(text) is None


def test_an_old_style_id_is_one_path_component() -> None:
    parsed = ArxivId.parse("hep-th/9901001v1")
    assert parsed is not None and parsed.text == "hep-th/9901001v1"
    assert "/" not in parsed.directory


# ---------------------------------------------------------------------------
# Metadata
# ---------------------------------------------------------------------------


def test_the_record_collapses_whitespace_and_names_the_version() -> None:
    record = parse_record(ATOM, ArxivId("2605.11987"))
    assert record.id.text == "2605.11987v2"
    assert record.title == "Random-Set Graph Neural Networks"
    assert record.abstract == "We replace the softmax with a belief head."
    assert record.authors == ["Tommy Woodley", "Fabio Cuzzolin"]
    assert record.categories == ["cs.LG", "stat.ML"] and record.comment == "9 pages"


def test_an_unknown_paper_is_an_error_not_an_empty_record() -> None:
    with pytest.raises(ArxivError, match="no paper"):
        parse_record(ERROR_ATOM, ArxivId("1"))
    with pytest.raises(ArxivError, match="no paper"):
        parse_record(
            "<feed xmlns='http://www.w3.org/2005/Atom'/>", ArxivId("2605.11987")
        )
    with pytest.raises(ArxivError, match="could not be read"):
        parse_record("<not xml", ArxivId("2605.11987"))


# ---------------------------------------------------------------------------
# Downloading politely, and once
# ---------------------------------------------------------------------------


def test_requests_are_spaced_by_the_interval_arxiv_asks_for(tmp_path: Path) -> None:
    network = Network(
        {
            "/api/query": httpx.Response(200, text=ATOM),
            "/pdf/2605.11987v2": httpx.Response(200, content=PDF),
            "/e-print/2605.11987v2": httpx.Response(200, content=TAR),
        }
    )
    clock = Clock()
    client = _client(tmp_path, network, clock)
    record = client.record(ArxivId("2605.11987"))
    client.fetch_pdf(record.id)
    client.fetch_source(record.id)
    # The first request goes at once; each later one waits out the interval.
    assert len(network.requests) == 3
    assert len(clock.sleeps) == 2 and all(
        s == pytest.approx(MIN_INTERVAL_S) for s in clock.sleeps
    )
    assert all("PaperHarness" in r.headers["user-agent"] for r in network.requests)


def test_a_download_is_kept_by_versioned_id(tmp_path: Path) -> None:
    network = Network(
        {
            "/api/query": httpx.Response(200, text=ATOM),
            "/pdf/2605.11987v2": httpx.Response(200, content=PDF),
        }
    )
    client = _client(tmp_path, network)
    record = client.record(ArxivId("2605.11987"))
    first = client.fetch_pdf(record.id)
    assert first == tmp_path / "cache" / "2605.11987v2" / "paper.pdf"
    before = len(network.requests)
    # Asking again costs nothing, even from a fresh client (a rerun).
    again = _client(tmp_path, network)
    assert again.fetch_pdf(record.id) == first
    assert again.record(record.id).title == "Random-Set Graph Neural Networks"
    assert len(network.requests) == before


def test_a_busy_arxiv_is_waited_out_as_it_asks(tmp_path: Path) -> None:
    network = Network(
        {
            "/pdf/2605.11987v1": [
                httpx.Response(503, headers={"Retry-After": "7"}),
                httpx.Response(429),
                httpx.Response(200, content=PDF),
            ]
        }
    )
    clock = Clock()
    client = _client(tmp_path, network, clock)
    client.fetch_pdf(ArxivId("2605.11987", 1))
    assert len(network.requests) == 3
    assert 7.0 in clock.sleeps  # the server's Retry-After, to the second


def test_a_busy_arxiv_that_stays_busy_ends_in_an_error(tmp_path: Path) -> None:
    network = Network({"/pdf/2605.11987v1": httpx.Response(503)})
    client = _client(tmp_path, network)
    with pytest.raises(ArxivError, match="HTTP 503"):
        client.fetch_pdf(ArxivId("2605.11987", 1))
    assert len(network.requests) == 4  # one try and three retries


def test_a_missing_paper_and_a_dropped_connection_are_arxiv_errors(
    tmp_path: Path,
) -> None:
    client = _client(tmp_path, Network({}))
    with pytest.raises(ArxivError, match="HTTP 404"):
        client.fetch_pdf(ArxivId("2605.00000", 1))

    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("no route", request=request)

    down = ArxivClient(
        tmp_path / "c2", transport=httpx.MockTransport(refuse), sleep=lambda s: None
    )
    with pytest.raises(ArxivError, match="could not reach arXiv"):
        down.fetch_pdf(ArxivId("2605.11987", 1))


def test_a_dropped_connection_is_tried_again_and_a_lasting_one_is_reported(
    tmp_path: Path,
) -> None:
    """Regression: only 429 and 503 were retried, so one dropped handshake aborted a download."""
    drops = {"left": 2}

    def flaky(request: httpx.Request) -> httpx.Response:
        if drops["left"]:
            drops["left"] -= 1
            raise httpx.ConnectError(
                "[SSL: UNEXPECTED_EOF_WHILE_READING]", request=request
            )
        return httpx.Response(200, content=PDF)

    clock = Clock()
    client = ArxivClient(
        tmp_path / "c1",
        transport=httpx.MockTransport(flaky),
        sleep=clock.sleep,
        clock=clock,
    )
    assert client.fetch_pdf(ArxivId("2605.11987", 1)).read_bytes() == PDF
    # Each attempt still waited out the request interval.
    assert len(clock.sleeps) == 2 and all(
        s == pytest.approx(MIN_INTERVAL_S) for s in clock.sleeps
    )

    attempts: list[int] = []

    def down(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        raise httpx.ReadTimeout("slow", request=request)

    lasting = ArxivClient(
        tmp_path / "c2", transport=httpx.MockTransport(down), sleep=lambda s: None
    )
    with pytest.raises(ArxivError, match="could not reach arXiv"):
        lasting.fetch_pdf(ArxivId("2605.11987", 1))
    assert len(attempts) == 4  # one try and three more


def test_a_request_that_can_never_work_is_not_retried(tmp_path: Path) -> None:
    attempts: list[int] = []

    def bad(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        raise httpx.UnsupportedProtocol("no such scheme", request=request)

    client = ArxivClient(
        tmp_path / "c", transport=httpx.MockTransport(bad), sleep=lambda s: None
    )
    with pytest.raises(ArxivError):
        client.fetch_pdf(ArxivId("2605.11987", 1))
    assert len(attempts) == 1


def test_a_pdf_only_submission_has_no_source(tmp_path: Path) -> None:
    """arXiv answers the source URL of a PDF-only paper with the PDF itself."""
    client = _client(
        tmp_path, Network({"/e-print/2605.11987v1": httpx.Response(200, content=PDF)})
    )
    with pytest.raises(ArxivError, match="PDF only"):
        client.fetch_source(ArxivId("2605.11987", 1))
    assert not (tmp_path / "cache" / "2605.11987v1" / "source.gz").exists()


def test_html_where_a_pdf_belongs_is_refused_and_not_cached(tmp_path: Path) -> None:
    client = _client(
        tmp_path, Network({"/pdf/2605.11987v1": httpx.Response(200, text="<html>")})
    )
    with pytest.raises(ArxivError, match="did not return the PDF"):
        client.fetch_pdf(ArxivId("2605.11987", 1))
    assert not (tmp_path / "cache" / "2605.11987v1").exists()


# ---------------------------------------------------------------------------
# Unpacking an untrusted package
# ---------------------------------------------------------------------------


def test_a_tarball_unpacks_with_its_folders(tmp_path: Path) -> None:
    archive = tmp_path / "source.gz"
    archive.write_bytes(TAR)
    project = unpack_source(archive, tmp_path / "project")
    assert (project / "main.tex").read_text() == "\\documentclass{article}"
    assert (project / "fig" / "a.png").read_bytes() == b"png"


def test_one_gzipped_file_is_a_single_tex_paper(tmp_path: Path) -> None:
    archive = tmp_path / "source.gz"
    archive.write_bytes(gzip.compress(b"\\documentclass{article}"))
    assert (
        (unpack_source(archive, tmp_path / "p") / "main.tex")
        .read_text()
        .startswith("\\doc")
    )


def test_a_zip_and_a_bare_tex_unpack_too(tmp_path: Path) -> None:
    archive = tmp_path / "paper.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("main.tex", "x")
    assert (unpack_source(archive, tmp_path / "z") / "main.tex").exists()
    tex = tmp_path / "solo.tex"
    tex.write_text("y")
    assert (unpack_source(tex, tmp_path / "t") / "solo.tex").read_text() == "y"


def _evil_tar(path: Path, *members: tarfile.TarInfo, data: bytes = b"x") -> Path:
    with tarfile.open(path, "w:gz") as tar:
        for member in members:
            tar.addfile(member, io.BytesIO(data) if member.isfile() else None)
    return path


def _file(name: str, size: int = 1) -> tarfile.TarInfo:
    info = tarfile.TarInfo(name)
    info.size = size
    return info


@pytest.mark.parametrize(
    "name", ["../escape.tex", "a/../../escape.tex", "/etc/escape.tex", "C:/escape.tex"]
)
def test_a_member_that_would_leave_the_directory_is_refused(
    tmp_path: Path, name: str
) -> None:
    archive = _evil_tar(tmp_path / "evil.tar.gz", _file(name))
    with pytest.raises(SourceError, match="unsafe path"):
        unpack_source(archive, tmp_path / "project")
    assert not (tmp_path / "escape.tex").exists()


def test_a_link_out_of_the_directory_is_not_followed(tmp_path: Path) -> None:
    """A symlink to ``/etc`` followed by a file under it is the classic tar escape."""
    link = tarfile.TarInfo("etc")
    link.type, link.linkname = tarfile.SYMTYPE, "/etc"
    archive = _evil_tar(tmp_path / "evil.tar.gz", link, _file("etc/planted.tex"))
    with pytest.raises((SourceError, tarfile.TarError)):
        unpack_source(archive, tmp_path / "project")
    assert not Path("/etc/planted.tex").exists()


def test_too_many_entries_stop_the_unpacking_early(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr("paperharness.sources.arxiv.MAX_FILES", 3)
    archive = _evil_tar(
        tmp_path / "many.tar.gz", *(_file(f"f{i}.tex") for i in range(10))
    )
    with pytest.raises(SourceError, match="more than 3 entries"):
        unpack_source(archive, tmp_path / "project")
    assert not list((tmp_path / "project").iterdir())  # nothing was written


def test_a_file_or_a_total_that_is_too_large_is_refused_before_writing(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr("paperharness.sources.arxiv.MAX_FILE_BYTES", 10)
    big = _evil_tar(tmp_path / "big.tar.gz", _file("big.tex", 11), data=b"x" * 11)
    with pytest.raises(SourceError, match="the limit is 0 MB"):
        unpack_source(big, tmp_path / "p1")
    monkeypatch.setattr("paperharness.sources.arxiv.MAX_FILE_BYTES", 100)
    monkeypatch.setattr("paperharness.sources.arxiv.MAX_TOTAL_BYTES", 15)
    total = _evil_tar(
        tmp_path / "total.tar.gz", _file("a.tex", 9), _file("b.tex", 9), data=b"x" * 9
    )
    with pytest.raises(SourceError, match="unpacks to"):
        unpack_source(total, tmp_path / "p2")
    assert not list((tmp_path / "p1").iterdir()) and not list(
        (tmp_path / "p2").iterdir()
    )


def test_a_gzip_bomb_is_cut_off(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr("paperharness.sources.arxiv.MAX_FILE_BYTES", 1000)
    archive = tmp_path / "bomb.gz"
    # Text, not zeros: a run of zero bytes is a valid, empty tar archive.
    archive.write_bytes(gzip.compress(b"%" * 100_000))
    with pytest.raises(SourceError, match="expands to"):
        unpack_source(archive, tmp_path / "p")


def test_something_that_is_not_an_archive_says_what_is_accepted(tmp_path: Path) -> None:
    junk = tmp_path / "paper.docx"
    junk.write_bytes(b"PK-not-really")
    with pytest.raises(SourceError, match=r"expected \.tar\.gz"):
        unpack_source(junk, tmp_path / "p")
