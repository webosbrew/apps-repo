# Sourced by up.sh.
mkdir -p "$D/library"
make_photos
if have_compose; then
  docker compose -p "$NAME" -f "$SRV/compose.yaml" up -d >&2
else
  ensure_network "$NAME"
  run "$NAME-redis" --network "$NAME" --network-alias "$NAME-redis" "$(img redis)"
  run "$NAME-db" --network "$NAME" --network-alias "$NAME-db" --shm-size 128m \
    -e POSTGRES_PASSWORD=postgres -e POSTGRES_USER=postgres -e POSTGRES_DB=immich -e POSTGRES_INITDB_ARGS=--data-checksums \
    -v "$NAME-db:/var/lib/postgresql/data" "$(img db)"
  for _ in $(seq 90); do docker exec "$NAME-db" pg_isready -U postgres -d immich >/dev/null 2>&1 && break; sleep 1; done
  run "$NAME" --network "$NAME" --user "$T_UID:$T_GID" -p "$PORT:2283" \
    -e DB_HOSTNAME="$NAME-db" -e DB_USERNAME=postgres -e DB_PASSWORD=postgres -e DB_DATABASE_NAME=immich \
    -e REDIS_HOSTNAME="$NAME-redis" -e IMMICH_MACHINE_LEARNING_ENABLED=false \
    -v "$D/library:/data" "$(img immich)"
fi
wait_http "http://127.0.0.1:$PORT/api/server/ping" 180 pong
python3 -I "$SRV/setup.py" "http://127.0.0.1:$PORT" "$PORT" "$D" "$ROOT/photos" "$(lan_addrs | tr '\n' ' ')"
