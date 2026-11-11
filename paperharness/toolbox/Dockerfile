FROM debian:trixie-slim@sha256:a72b4433de1cf7d6bae0c4cee74d0547f58601a643b3375f070c51600d63b6b2

ARG DEBIAN_MIRROR=http://mirrors.tuna.tsinghua.edu.cn
ARG TEXLIVE_REPOSITORY=https://mirrors.tuna.tsinghua.edu.cn/tex-historic-archive/systems/texlive/2025/tlnet-final

RUN sed -i "s|http://deb.debian.org|${DEBIAN_MIRROR}|g" /etc/apt/sources.list.d/debian.sources \
 && apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates perl wget xz-utils \
 && rm -rf /var/lib/apt/lists/*

RUN mkdir /tmp/install-tl \
 && wget -qO- "${TEXLIVE_REPOSITORY}/install-tl-unx.tar.gz" | tar -xz -C /tmp/install-tl --strip-components=1 \
 && /tmp/install-tl/install-tl -no-interaction -scheme scheme-basic -texdir /opt/texlive \
      -no-doc-install -no-src-install -repository "${TEXLIVE_REPOSITORY}" \
 && rm -rf /tmp/install-tl
ENV PATH=/opt/texlive/bin/x86_64-linux:$PATH

RUN apt-get update && apt-get install -y --no-install-recommends libfontconfig1 && rm -rf /var/lib/apt/lists/*

RUN tlmgr install xetex fontspec unicode-math lualatex-math l3packages dvisvgm \
      standalone \
      lm lm-math stix2-otf libertinus-fonts tex-gyre tex-gyre-math newcomputermodern \
 && rm -rf /opt/texlive/tlpkg/backups/* /opt/texlive/texmf-var/web2c/*/*.log

WORKDIR /work
