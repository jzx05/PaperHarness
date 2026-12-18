#!/usr/bin/env bash
# Install the formula fonts in docker/formula-fonts.tsv into a TEXMF tree.
#
#   docker/formula-fonts.sh /usr/local/share/texmf   # the image (Debian's TEXMFLOCAL)
#   docker/formula-fonts.sh ~/texmf                  # one user, without root
#
# Each archive is downloaded, checked against its pinned SHA-256 (a mismatch
# stops the install before anything is copied), and only the listed fonts are
# copied to <texmf>/fonts/opentype/public/<family>/. Then the tree's file
# index is rebuilt so XeLaTeX finds them by file name.
set -euo pipefail

if [ $# -ne 1 ]; then
    echo "usage: $0 <texmf-dir>" >&2
    exit 2
fi
texmf=$1
manifest="$(cd "$(dirname "$0")" && pwd)/formula-fonts.tsv"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

grep -v '^#' "$manifest" | while IFS=$'\t' read -r url sha members; do
    [ -n "$url" ] || continue
    archive="$work/$(basename "$url")"
    # A stalled transfer gives up after 5 minutes instead of hanging the build.
    curl -fsSL --retry 3 --connect-timeout 30 --max-time 300 -o "$archive" "$url"
    # macOS has no sha256sum; shasum ships with Perl there.
    if command -v sha256sum >/dev/null 2>&1; then
        echo "$sha  $archive" | sha256sum -c --quiet - || {
            echo "checksum mismatch for $url" >&2
            exit 1
        }
    else
        actual=$(shasum -a 256 "$archive" | cut -d' ' -f1)
        if [ "$actual" != "$sha" ]; then
            echo "checksum mismatch for $url" >&2
            exit 1
        fi
    fi
    read -r -a files <<<"$members"
    tar -xJf "$archive" -C "$work" "${files[@]}"
    for file in "${files[@]}"; do
        family=$(basename "$(dirname "$file")")
        mkdir -p "$texmf/fonts/opentype/public/$family"
        cp "$work/$file" "$texmf/fonts/opentype/public/$family/"
    done
done
mktexlsr "$texmf" >/dev/null
