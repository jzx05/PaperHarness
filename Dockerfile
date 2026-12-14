# figo's development environment, at the versions its author runs.
#
#   docker build -t figo .
#   (behind a proxy: docker build --network host --build-arg HTTPS_PROXY=http://host:port -t figo .)
#   docker run -it --rm -v "$PWD":/work figo            # a shell in the checkout
#   docker run -it --rm -v "$PWD":/work figo pi         # pi with the figo extension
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

FROM python:3.14-slim-bookworm

# Formulas need XeLaTeX and dvisvgm; Liberation fonts back the blueprint's
# Arial metrics; git lets figo record the commit a run used.
RUN apt-get update && apt-get install -y --no-install-recommends \
        texlive-xetex texlive-fonts-extra dvisvgm fonts-liberation git ca-certificates \
    && rm -rf /var/lib/apt/lists/*
# Formulas set in TeX Gyre (its text and math faces, which texlive-xetex
# lacks), and libatomic for Node (pi, and Playwright's driver). Their own
# layer, so the large TeX layer above stays cached.
RUN apt-get update && apt-get install -y --no-install-recommends \
        tex-gyre fonts-texgyre fonts-texgyre-math libatomic1 \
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
# the copy below keeps it; the editable install points at /work either way.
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
COPY . .
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --all-extras \
    && playwright install --with-deps chromium \
    && pi install /work/pi

CMD ["bash"]
