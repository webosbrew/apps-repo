#!/usr/bin/env bash
# Stop and remove the containers; keep the data (media, playlist).
# Full reset: ./down.sh, then rm -rf "$TEST_IPTV_DIR" (default ~/.cache/webosbrew-test-iptv).
set -euo pipefail
cd "$(dirname "$0")"
export TEST_IPTV_DIR=${TEST_IPTV_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/webosbrew-test-iptv}
export TEST_IPTV_PORT=${TEST_IPTV_PORT:-8097}
export TEST_IPTV_NAME=${TEST_IPTV_NAME:-test-iptv}
export TIPTV_UID=$(id -u) TIPTV_GID=$(id -g)
if docker compose version >/dev/null 2>&1; then
  docker compose -p "$TEST_IPTV_NAME" down
else
  n=$TEST_IPTV_NAME
  docker rm -f "$n" "$n-xtream" "$n-news" "$n-sport" >/dev/null 2>&1 || true
  docker network rm "$n" >/dev/null 2>&1 || true
fi
