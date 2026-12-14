"""The web research tools: parsing, searching, and fetching under notes/web/."""

from __future__ import annotations

import base64
from dataclasses import asdict
from pathlib import Path

import httpx

from figo.figure.web_tools import WebTools, page_figures, parse_bing, parse_openalex

OPENALEX = {
    "results": [
        {
            "display_name": "Equivariant Diffusion Policy",
            "publication_year": 2024,
            "doi": "https://doi.org/10.1/edp",
            "primary_location": {
                "landing_page_url": "https://arxiv.org/abs/2407.01812",
                "source": {"display_name": "arXiv"},
            },
            "best_oa_location": {"pdf_url": "https://arxiv.org/pdf/2407.01812"},
        }
    ]
}

#: A 1x1 PNG, enough for the image path of ``web_fetch``.
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)


def _bing(url: str, title: str, snippet: str) -> str:
    """One Bing result, linked through the base64 redirect Bing really returns."""
    encoded = base64.urlsafe_b64encode(url.encode()).decode().rstrip("=")
    return (
        '<li class="b_algo">'
        f'<h2><a target="_blank" href="https://www.bing.com/ck/a?!&amp;&amp;u=a1{encoded}'
        f'&amp;ntb=1">{title}</a></h2>'
        f'<p class="b_lineclamp2">{snippet}</p>'
        "</li>"
    )


def _transport(
    pages: str = "", *, content: bytes | None = None, media: str = "text/html"
) -> httpx.MockTransport:
    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.host == "api.openalex.org":
            return httpx.Response(200, json=OPENALEX)
        if request.url.host == "cn.bing.com":
            return httpx.Response(200, text=pages)
        if content is not None:
            return httpx.Response(200, content=content, headers={"content-type": media})
        return httpx.Response(404)

    return httpx.MockTransport(handle)


def test_openalex_papers_keep_their_fields() -> None:
    paper = parse_openalex(OPENALEX)[0]
    assert paper.title == "Equivariant Diffusion Policy"
    assert paper.year == 2024
    assert paper.venue == "arXiv"
    assert paper.url == "https://arxiv.org/abs/2407.01812"
    assert paper.pdf == "https://arxiv.org/pdf/2407.01812"


def test_bing_pages_are_unwrapped_and_cleaned() -> None:
    markup = _bing(
        "https://arxiv.org/abs/2407.01812", "EDP &amp; friends", "A <b>page</b>."
    )
    page = parse_bing(markup)[0]
    assert page.url == "https://arxiv.org/abs/2407.01812"
    assert page.title == "EDP & friends"
    assert page.snippet == "A page."


def test_search_asks_openalex_and_bing(make_pack) -> None:
    tools = WebTools(
        make_pack(),
        transport=_transport(_bing("https://arxiv.org/abs/2407.01812", "EDP", "page")),
    )
    data = tools.web_search("equivariant diffusion").data
    assert data["papers"][0]["title"] == "Equivariant Diffusion Policy"
    assert data["pages"][0]["url"] == "https://arxiv.org/abs/2407.01812"
    assert "warnings" not in data


def test_kind_narrows_the_sources(make_pack) -> None:
    tools = WebTools(make_pack(), transport=_transport())
    assert "pages" not in tools.web_search("edp", kind="papers").data
    assert "papers" not in tools.web_search("edp", kind="pages").data


def test_a_failed_source_leaves_the_other(make_pack) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.host == "api.openalex.org":
            return httpx.Response(503)
        return httpx.Response(200, text=_bing("https://example.com", "Page", "text"))

    data = (
        WebTools(make_pack(), transport=httpx.MockTransport(handle))
        .web_search("edp")
        .data
    )
    assert data["pages"][0]["url"] == "https://example.com"
    assert data["warnings"] and "papers" in data["warnings"][0]


def test_fetch_saves_a_page_and_returns_its_text(make_pack) -> None:
    pack = make_pack()
    markup = "<html><body><h1>Method</h1><script>var x = 1;</script></body></html>"
    result = WebTools(pack, transport=_transport(content=markup.encode())).web_fetch(
        "https://example.com/paper.html"
    )
    assert result.data["text"] == "Method"
    path = Path(result.data["path"])
    assert path.parent == pack.notes_dir / "web"
    assert path.read_text(encoding="utf-8") == markup


def test_fetch_shows_an_image(make_pack) -> None:
    pack = make_pack()
    result = WebTools(
        pack, transport=_transport(content=PNG, media="image/png")
    ).web_fetch("https://example.com/figure.png")
    assert result.images == [PNG]
    assert Path(result.data["path"]).suffix == ".png"
    assert (pack.notes_dir / "web" / "figure.png").is_file()


def test_fetch_refuses_a_non_http_url(make_pack) -> None:
    result = WebTools(make_pack()).web_fetch("file:///etc/passwd")
    assert result.data["error"]["code"] == "bad_url"


def test_a_logged_session_records_what_it_opened_and_stops_at_its_budget(
    make_pack,
) -> None:
    from figo.figure.research import MAX_FETCHES, MAX_SEARCHES, FetchLog

    pack = make_pack()
    log = FetchLog(pack.research_log_path)
    tools = WebTools(
        pack, transport=_transport(content=PNG, media="image/png"), log=log
    )
    for n in range(MAX_SEARCHES):
        assert "error" not in tools.web_search(f"query {n}").data
    assert tools.web_search("one more").data["error"]["code"] == "search_budget"
    for n in range(MAX_FETCHES):
        assert "error" not in tools.web_fetch(f"https://example.com/f{n}.png").data
    assert (
        tools.web_fetch("https://example.com/x.png").data["error"]["code"]
        == "fetch_budget"
    )
    assert log.count("search") == MAX_SEARCHES and log.count("fetch") == MAX_FETCHES
    assert "https://example.com/f0.png" in log.fetched()
    # A fetch that failed was never opened.
    failed = WebTools(
        make_pack(), transport=_transport(), log=FetchLog(pack.root / "other.jsonl")
    )
    assert (
        failed.web_fetch("https://example.com/missing").data["error"]["code"]
        == "fetch_failed"
    )
    assert FetchLog(pack.root / "other.jsonl").fetched() == set()


#: The shape of an arXiv HTML page: a <base>, a figure with two subfigures and
#: one caption, a single-image figure, and an icon outside any figure.
ARXIV_PAGE = """<html><head><base href="/html/2312.12337v4/"></head><body>
<img src="/static/logo.svg" width="24" height="24" alt="arXiv">
<figure id="S3.F2" class="ltx_figure">
  <figure class="ltx_subfigure"><img src="x2.png" alt=""></figure>
  <figure class="ltx_subfigure"><img src="x3.png" alt=""></figure>
  <figcaption>Figure 2: <span>Overview</span> of pixelSplat &amp; its encoder.</figcaption>
</figure>
<figure id="S4.F3"><img src="data:image/png;base64,AAAA"><img src="x4.png">
  <figcaption>Figure 3: Results.<script>track()</script></figcaption></figure>
</body></html>"""


def test_page_figures_lists_each_figure_with_absolute_urls_and_its_caption() -> None:
    figures = page_figures(ARXIV_PAGE, "https://arxiv.org/html/2312.12337v4")
    assert [asdict(f) for f in figures] == [
        {
            "id": "S3.F2",
            "images": [
                "https://arxiv.org/html/2312.12337v4/x2.png",
                "https://arxiv.org/html/2312.12337v4/x3.png",
            ],
            "caption": "Figure 2: Overview of pixelSplat & its encoder.",
        },
        {
            "id": "S4.F3",
            "images": ["https://arxiv.org/html/2312.12337v4/x4.png"],
            "caption": "Figure 3: Results.",
        },
    ]


def test_a_page_without_figures_lists_its_larger_images() -> None:
    page = """<html><body><img src="icon.png" width="32"><img src="teaser.jpg"
    alt="Teaser: the robot sees the scene" width="1200"></body></html>"""
    (figure,) = page_figures(page, "https://project.github.io/demo/")
    assert figure.images == ["https://project.github.io/demo/teaser.jpg"]
    assert figure.caption == "Teaser: the robot sees the scene"
    assert figure.id is None


def test_fetch_returns_the_pages_figures(make_pack) -> None:
    result = WebTools(
        make_pack(), transport=_transport(content=ARXIV_PAGE.encode())
    ).web_fetch("https://arxiv.org/html/2312.12337v4")
    assert [f["id"] for f in result.data["figures"]] == ["S3.F2", "S4.F3"]
    assert result.data["figures"][1]["images"] == [
        "https://arxiv.org/html/2312.12337v4/x4.png"
    ]
