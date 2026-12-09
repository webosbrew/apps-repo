#!/usr/bin/env bash
# Bring up (or reuse) a throwaway test server and print how to reach it. Idempotent.
# usage: up.sh <navidrome|immich|music-assistant|stash|nextcloud>
# Env: TEST_SERVERS_DIR (data root), TEST_<SERVER>_PORT, TEST_<SERVER>_NAME. See SKILL.md.
set -euo pipefail
. "$(dirname "$0")/lib.sh"
setup_env "${1:-}"
mkdir -p "$D"
. "$SRV/up.sh"
