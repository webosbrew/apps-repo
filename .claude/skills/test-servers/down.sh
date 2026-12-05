#!/usr/bin/env bash
# Stop and remove a server's containers; keep the data. Full reset: see SKILL.md.
# usage: down.sh <navidrome|immich|music-assistant|stash|nextcloud>
set -euo pipefail
. "$(dirname "$0")/lib.sh"
setup_env "${1:-}"
have_compose && docker compose -p "$NAME" -f "$SRV/compose.yaml" down 2>/dev/null || true
# docker run fallback (and stragglers): NAME and NAME-*
ids=$(docker ps -aq -f "name=^$NAME(-.*)?\$")
[ -z "$ids" ] || docker rm -f $ids
docker network rm "$NAME" >/dev/null 2>&1 || true
