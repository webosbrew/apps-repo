#!/usr/bin/env bash
# Bring up (or reuse) the test Jellyfin and print how to reach it. Idempotent.
# Env: TEST_JELLYFIN_DIR (data), TEST_JELLYFIN_PORT (8096), TEST_JELLYFIN_NAME (container, test-jellyfin).
set -euo pipefail
cd "$(dirname "$0")"
export TEST_JELLYFIN_DIR=${TEST_JELLYFIN_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/webosbrew-test-jellyfin}
export TEST_JELLYFIN_PORT=${TEST_JELLYFIN_PORT:-8096}
export TEST_JELLYFIN_NAME=${TEST_JELLYFIN_NAME:-test-jellyfin}
export TJ_UID=$(id -u) TJ_GID=$(id -g)

mkdir -p "$TEST_JELLYFIN_DIR"/{config,cache,media}
./make-media.sh "$TEST_JELLYFIN_DIR/media"
if docker compose version >/dev/null 2>&1; then
  docker compose -p "$TEST_JELLYFIN_NAME" up -d >&2
elif ! docker ps -q -f "name=^$TEST_JELLYFIN_NAME$" | grep -q .; then
  # No compose plugin: same settings as compose.yaml, image tag read from it.
  docker rm -f "$TEST_JELLYFIN_NAME" >/dev/null 2>&1 || true
  docker run -d --name "$TEST_JELLYFIN_NAME" --user "$TJ_UID:$TJ_GID" --restart no \
    -p "$TEST_JELLYFIN_PORT:8096" -v "$TEST_JELLYFIN_DIR/config:/config" -v "$TEST_JELLYFIN_DIR/cache:/cache" \
    -v "$TEST_JELLYFIN_DIR/media:/media:ro" "$(sed -n 's/^ *image: *//p' compose.yaml)" >&2
fi
python3 -I setup.py "http://127.0.0.1:$TEST_JELLYFIN_PORT" "$TEST_JELLYFIN_PORT"
