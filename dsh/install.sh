#!/bin/sh
# Install the figo plugin into a DSH profile.
#
#   ./dsh/install.sh                 # the web profile
#   DSH_PROFILE=tui ./dsh/install.sh # another profile
#
# DSH installs plugin bundles with pnpm; when pnpm is missing, corepack (which
# ships with Node) is asked to provide it.

set -eu

DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROFILE=${DSH_PROFILE:-web}

if ! command -v dsh >/dev/null 2>&1; then
  echo "dsh is not on PATH. Install DeepSeek Harness first (npm install -g @deepseek-ai/dsh@latest)." >&2
  exit 1
fi

if ! command -v pnpm >/dev/null 2>&1; then
  if command -v corepack >/dev/null 2>&1; then
    echo "pnpm is not on PATH; enabling it through corepack..."
    corepack enable pnpm >/dev/null 2>&1 || true
    if ! command -v pnpm >/dev/null 2>&1; then
      corepack prepare pnpm@latest --activate >/dev/null 2>&1 || true
    fi
  fi
fi
if ! command -v pnpm >/dev/null 2>&1; then
  echo "pnpm is required by 'dsh plugin add'. Install it with 'npm install -g pnpm' and run this again." >&2
  exit 1
fi

dsh plugin --profile "$PROFILE" add "$DIR"
echo
echo "Installed dsh-figo into the '$PROFILE' profile."
echo "Start DSH with: dsh --profile $PROFILE"
