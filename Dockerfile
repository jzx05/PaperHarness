# figo's environment, at the versions its author runs, in two targets:
#
#   blueprint  /figo-paper from paper to chosen blueprint, figo web, and the
#              SVG reconstruction without formulas. No TeX.
#   full       blueprint plus TeX for formulas (XeLaTeX, dvisvgm, the formula
#              fonts). The last stage, so a plain `docker build .` builds it.
#
#   docker build --target blueprint -t figo .
#   docker build -t figo:full .
#   (behind a proxy: add --network host --build-arg HTTPS_PROXY=http://host:port)
#   docker run -it --rm -v "$PWD":/work figo            # a shell in the checkout
#   docker run -it --rm -v "$PWD":/work figo pi         # pi with the figo extension
#
# Released images: ghcr.io/<owner>/figo:<version> (blueprint) and
# :<version>-full, pushed by .github/workflows/release.yml on a version tag.
#
# The checkout is mounted at /work, so edits on the host take effect at once:
# figo is installed in editable mode from /work. Keys stay out of the image:
# put config.toml in the checkout (git ignores it) and pi's models in
# ~/.pi/agent/models.json, e.g. with -v "$HOME/.pi/agent/models.json":/root/.pi/agent/models.json
# (pi/models.example.json is a template).
#
# Pinned to what the author's machine runs (2026-11-22): Python 3.14,
# uv 0.13.0, Node 24, pi 1.10.0 (docker/pi holds its installer's lockfile),
# Debian bookworm's TeX Live (2022), and the Python packages in uv.lock.

FROM node:24-bookworm-slim AS node
FROM ghcr.io/astral-sh/uv:0.13.0 AS uv

FROM python:3.14-slim-bookworm AS base

# Liberation fonts back the blueprint's Arial metrics; git lets figo record
# the commit a run used; libatomic is for Node (pi, and Playwright's driver).
RUN apt-get update && apt-get install -y --no-install-recommends \
        fonts-liberation git ca-certificates libatomic1 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=uv /uv /uvx /usr/local/bin/
COPY --from=node /usr/local/bin/node /usr/local/bin/
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm

# pi, from the same lockfile its installer used on the author's machine.
COPY docker/pi /opt/pi
RUN cd /opt/pi && npm ci --omit=dev \
    && ln -s /opt/pi/node_modules/@earendil-works/pi-coding-agent/dist/bundle/cli.js /usr/local/bin/pi

# The Python environment lives outside the checkout, so mounting /work over
# the copy of the source keeps it; the editable install points at /work either way.
# FIGO_BIN: the pi extension's figo. A mounted checkout may hold the host's
# .venv, whose scripts name the host's Python, so the extension must not pick it.
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    FIGO_BIN=/opt/venv/bin/figo \
    PATH=/opt/venv/bin:$PATH \
    PLAYWRIGHT_BROWSERS_PATH=/opt/playwright
WORKDIR /work
COPY pyproject.toml uv.lock ./
# uv's download cache survives rebuilds, so a changed lock fetches only what changed.
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --all-extras --no-install-project
# Chromium depends on the lock (Playwright's version), not on the source.
RUN playwright install --with-deps chromium

# Formulas: XeLaTeX and dvisvgm, with TeX Gyre's text and math faces (which
# texlive-xetex lacks); Latin Modern comes with texlive-xetex. The other
# formula font sets (STIX Two, New Computer Modern, Libertinus) are pinned
# and checked by SHA-256, in place of texlive-fonts-extra (1.7 GB);
# /usr/local/share/texmf is Debian's TEXMFLOCAL. Only the manifest and its
# script are copied, so this stage, like base, is rebuilt only when they change.
FROM base AS tex
RUN apt-get update && apt-get install -y --no-install-recommends \
        texlive-xetex dvisvgm tex-gyre fonts-texgyre fonts-texgyre-math curl xz-utils \
    && rm -rf /var/lib/apt/lists/*
COPY docker/formula-fonts.sh docker/formula-fonts.tsv /opt/formula-fonts/
RUN bash /opt/formula-fonts/formula-fonts.sh /usr/local/share/texmf

# The source comes last in both targets: a commit rebuilds only these layers.
FROM base AS blueprint
COPY . .
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --all-extras \
    && pi install /work/pi
CMD ["bash"]

FROM tex AS full
COPY . .
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --all-extras \
    && pi install /work/pi
CMD ["bash"]
