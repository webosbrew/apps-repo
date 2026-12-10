# Sourced by up.sh.
export STREAM_PORT=${TEST_MUSIC_ASSISTANT_STREAM_PORT:-8098}
mkdir -p "$D/data"
make_music
if have_compose; then
  docker compose -p "$NAME" -f "$SRV/compose.yaml" up -d >&2
else
  run "$NAME" --user "$T_UID:$T_GID" -p "$PORT:8095" -p "$STREAM_PORT:$STREAM_PORT" -p 8927:8927 \
    -v "$D/data:/data" -v "$ROOT/music:/music:ro" "$(img music-assistant)"
fi
wait_http "http://127.0.0.1:$PORT/info" 120 server_version
python3 -I "$SRV/setup.py" "http://127.0.0.1:$PORT" "$PORT" "$D" "$STREAM_PORT" "$(lan_addrs | tr '\n' ' ')"
