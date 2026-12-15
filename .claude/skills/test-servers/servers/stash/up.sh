# Sourced by up.sh.
mkdir -p "$D/data"
"$HERE/gen/stash-clips.sh" "$ROOT/stash-clips"
if have_compose; then
  docker compose -p "$NAME" -f "$SRV/compose.yaml" up -d >&2
else
  run "$NAME" --user "$T_UID:$T_GID" -p "$PORT:9999" -e HOME=/data -e USER=stash -e STASH_CONFIG_FILE=/data/config.yml \
    -v "$D/data:/data" -v "$ROOT/stash-clips:/media:ro" "$(img stash)"
fi
wait_http "http://127.0.0.1:$PORT/healthz" 60 .
python3 -I "$SRV/setup.py" "http://127.0.0.1:$PORT" "$PORT" "$D" "$(lan_addrs | tr '\n' ' ')"
