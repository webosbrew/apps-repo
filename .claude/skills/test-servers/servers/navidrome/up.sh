# Sourced by up.sh.
mkdir -p "$D/data"
make_music
if have_compose; then
  docker compose -p "$NAME" -f "$SRV/compose.yaml" up -d >&2
else
  run "$NAME" --user "$T_UID:$T_GID" -p "$PORT:4533" -e ND_MUSICFOLDER=/music -e ND_DATAFOLDER=/data \
    -e ND_SCANSCHEDULE=0 -e ND_LOGLEVEL=info -e ND_ENABLEUSEREDITING=false \
    -v "$D/data:/data" -v "$ROOT/music:/music:ro" "$(img navidrome)"
fi
wait_http "http://127.0.0.1:$PORT/ping" 60 .
python3 -I "$SRV/setup.py" "http://127.0.0.1:$PORT" "$PORT" "$D" "$(lan_addrs | tr '\n' ' ')"
