# Shared helpers for up.sh / down.sh. Sourced, not run.
# Env: TEST_SERVERS_DIR (data root, default ${XDG_CACHE_HOME:-$HOME/.cache}/webosbrew-test-servers),
#      TEST_<SERVER>_PORT, TEST_<SERVER>_NAME (SERVER upper-case, - becomes _, e.g. TEST_MUSIC_ASSISTANT_PORT).

SERVERS="navidrome immich music-assistant stash nextcloud"
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

# setup_env SERVER: validate and export the per-server variables.
setup_env() {
  SERVER=${1:-}
  case " $SERVERS " in *" $SERVER "*) ;; *) echo "usage: $(basename "$0") <${SERVERS// /|}>" >&2; exit 2 ;; esac
  local up=${SERVER^^}; up=${up//-/_}
  declare -n port_var=TEST_${up}_PORT name_var=TEST_${up}_NAME
  case $SERVER in
    navidrome) DEF_PORT=4533 ;; immich) DEF_PORT=2283 ;; music-assistant) DEF_PORT=8095 ;;
    stash) DEF_PORT=9999 ;; nextcloud) DEF_PORT=8080 ;;
  esac
  export ROOT=${TEST_SERVERS_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/webosbrew-test-servers}
  export D=$ROOT/$SERVER                       # this server's data
  export PORT=${port_var:-$DEF_PORT}
  export NAME=${name_var:-test-$SERVER}
  export T_UID=$(id -u) T_GID=$(id -g)
  export SRV=$HERE/servers/$SERVER
}

running() { docker ps -q -f "name=^$1$" | grep -q .; }
have_compose() { docker compose version >/dev/null 2>&1; }

# img SERVICE: the pinned image of a service, read from compose.yaml (the one place tags live).
img() { awk -v s="$1" '$0 ~ "^  " s ":" {f=1; next} /^  [a-z]/ {f=0} f && $1 == "image:" {print $2}' "$SRV/compose.yaml"; }

# run NAME ARGS...: docker run fallback; start a container unless it is running.
run() {
  local name=$1; shift
  running "$name" && return 0
  docker rm -f "$name" >/dev/null 2>&1 || true
  docker run -d --name "$name" --restart no "$@" >&2
}
ensure_network() { docker network inspect "$1" >/dev/null 2>&1 || docker network create "$1" >/dev/null; }

# lan_addrs: the UP LAN addresses of this PC, one per line.
lan_addrs() {
  ip -4 -br addr 2>/dev/null | awk '$2 == "UP" && $1 !~ /^(docker|br-|veth|virbr|lo)/ {for (i = 3; i <= NF; i++) {sub("/.*", "", $i); print $i}}'
}
# lan_urls PORT [SUFFIX]: print "  http://<addr>:PORT" for each LAN address.
lan_urls() {
  local a any=0
  for a in $(lan_addrs); do echo "  http://$a:$1${2:-}"; any=1; done
  [ $any = 1 ] || echo "  http://<lan-ip>:$1${2:-}  (no UP LAN interface found by ip -4 -br addr)"
}

# wait_http URL SECONDS [grep-pattern]
wait_http() {
  local i
  for i in $(seq "$2"); do
    if out=$(curl -fsS -m 5 "$1" 2>/dev/null) && echo "$out" | grep -q "${3:-.}"; then return 0; fi
    sleep 1
  done
  echo "timed out waiting for $1 (docker logs $NAME)" >&2; return 1
}

# Generated media is shared between servers: music (navidrome, music-assistant), photos (immich, nextcloud).
make_music()  { python3 -I "$HERE/gen/music.py" "$ROOT/music"; }
make_photos() { python3 -I "$HERE/gen/photos.py" "$ROOT/photos"; }
