#!/usr/bin/env bash
# Bring up (or reuse) the test IPTV source and print how to reach it. Idempotent.
# Env: TEST_IPTV_DIR (data), TEST_IPTV_PORT (8097), TEST_IPTV_NAME (container name prefix, test-iptv).
set -euo pipefail
cd "$(dirname "$0")"
export TEST_IPTV_DIR=${TEST_IPTV_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/webosbrew-test-iptv}
export TEST_IPTV_PORT=${TEST_IPTV_PORT:-8097}
export TEST_IPTV_NAME=${TEST_IPTV_NAME:-test-iptv}
export TIPTV_UID=$(id -u) TIPTV_GID=$(id -g)
N=$TEST_IPTV_NAME D=$TEST_IPTV_DIR

mkdir -p "$D"
./make-media.sh "$D"
python3 -I gen-meta.py "$D"  # playlist, guide, Xtream data: regenerated so the guide is centred on now

running() { docker ps -q -f "name=^$1$" | grep -q .; }
# A writer that is not running left an old window behind: start the live playlists clean.
for ch in news sport; do
  mkdir -p "$D/www/hls/$ch"
  running "$N-$ch" || find "$D/www/hls/$ch" -mindepth 1 -delete
done

if docker compose version >/dev/null 2>&1; then
  docker compose -p "$N" up -d >&2
else
  # No compose plugin: same settings as compose.yaml, image tags read from it.
  img() { awk -v s="$1" '$0 ~ "^  " s ":" {f=1; next} /^  [a-z]/ {f=0} f && $1 == "image:" {print $2}' compose.yaml; }
  docker network inspect "$N" >/dev/null 2>&1 || docker network create "$N" >/dev/null
  run() { # NAME ARGS...: start a container unless it is already running
    local name=$1; shift
    running "$name" && return 0
    docker rm -f "$name" >/dev/null 2>&1 || true
    docker run -d --name "$name" --network "$N" --restart no "$@" >&2
  }
  U=(--user "$TIPTV_UID:$TIPTV_GID")
  LIVE=(-hide_banner -loglevel warning -re -stream_loop -1)
  OUT=(-c copy -f hls -hls_time 6 -hls_list_size 6 -hls_flags delete_segments+independent_segments
       -hls_start_number_source epoch -hls_segment_filename /out/seg_%d.ts /out/index.m3u8)
  run "$N-xtream" --network-alias xtream "${U[@]}" -v "$PWD/xtream.py:/app/xtream.py:ro" \
    -v "$D/xtream.json:/data/xtream.json:ro" "$(img xtream)" python3 -I /app/xtream.py
  run "$N" -p "$TEST_IPTV_PORT:80" -v "$D/www:/www:ro" -v "$PWD/nginx.conf:/etc/nginx/conf.d/default.conf:ro" "$(img web)"
  for ch in news sport; do
    run "$N-$ch" "${U[@]}" -v "$D/src/$ch.mp4:/src/$ch.mp4:ro" -v "$D/www/hls/$ch:/out" \
      --entrypoint ffmpeg "$(img "$ch")" "${LIVE[@]}" -i "/src/$ch.mp4" "${OUT[@]}"
  done
fi

BASE=http://127.0.0.1:$TEST_IPTV_PORT
ready() { # the live playlists have a segment and the Xtream mock answers
  curl -fsS "$BASE/hls/news/index.m3u8" 2>/dev/null | grep -q '^#EXTINF' &&
  curl -fsS "$BASE/hls/sport/index.m3u8" 2>/dev/null | grep -q '^#EXTINF' &&
  curl -fsS "$BASE/player_api.php?username=test&password=test" 2>/dev/null | grep -q '"auth": *1'
}
for _ in $(seq 60); do ready && break; sleep 1; done
ready || { echo "timed out waiting for the source (docker logs $N, $N-news, $N-xtream)" >&2; exit 1; }

python3 -I - "$TEST_IPTV_PORT" "$D" <<'PY'
import subprocess, sys
port, d = sys.argv[1:3]
lan = []
try:
    for line in subprocess.run(["ip", "-4", "-br", "addr"], capture_output=True, text=True).stdout.splitlines():
        p = line.split()
        if len(p) > 2 and p[1] == "UP" and not p[0].startswith(("docker", "br-", "veth")):
            lan += [x.split("/")[0] for x in p[2:]]
except OSError:
    pass
print(f"Test IPTV source, port {port}  (data {d})")
for a in lan or ["<lan-ip>"]:
    b = f"http://{a}:{port}"
    print(f"\nM3U URL      {b}/playlist.m3u")
    print(f"EPG URL      {b}/epg.xml")
    print(f"Xtream       server {b}  user test  password test")
    print(f"             (get.php: {b}/get.php?username=test&password=test&type=m3u_plus)")
print("\nChannels: 1 Test News (live 1080p25), 2 Test Sport (live 720p50), 3 Test Movies (VOD, 2 audio + subs),")
print("          4 Test HEVC, 5 Test TS (plain TS, AC3 5.1), 6 Test Broken (404). Throwaway, LAN only.")
PY
