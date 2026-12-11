#!/usr/bin/env bash
# Stop and remove the container; keep the data (library, user, media).
# Full reset: ./down.sh, then rm -rf "$TEST_JELLYFIN_DIR" (default ~/.cache/webosbrew-test-jellyfin).
set -euo pipefail
cd "$(dirname "$0")"
export TEST_JELLYFIN_DIR=${TEST_JELLYFIN_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/webosbrew-test-jellyfin}
export TEST_JELLYFIN_NAME=${TEST_JELLYFIN_NAME:-test-jellyfin}
export TJ_UID=$(id -u) TJ_GID=$(id -g)
if docker compose version >/dev/null 2>&1; then
  docker compose -p "$TEST_JELLYFIN_NAME" down
else
  docker rm -f "$TEST_JELLYFIN_NAME"
fi
