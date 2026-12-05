# Sourced by up.sh.
make_photos
if have_compose; then
  docker compose -p "$NAME" -f "$SRV/compose.yaml" up -d >&2
else
  run "$NAME" -p "$PORT:80" -e SQLITE_DATABASE=nextcloud -e NEXTCLOUD_ADMIN_USER=beanjar \
    -e NEXTCLOUD_ADMIN_PASSWORD=beanjar-test -e "NEXTCLOUD_TRUSTED_DOMAINS=localhost 127.0.0.1" \
    -v "$NAME:/var/www/html" -v "$ROOT/photos:/seed/photos:ro" "$(img nextcloud)"
fi
occ() { docker exec -u www-data "$NAME" php occ "$@"; }
for _ in $(seq 240); do occ status 2>/dev/null | grep -q 'installed: true' && break; sleep 2; done
occ status 2>/dev/null | grep -q 'installed: true' || { echo "Nextcloud did not finish installing (docker logs $NAME)" >&2; exit 1; }

# Plain http on the LAN: trust this PC's addresses, no https rewriting.
i=2
for h in localhost 127.0.0.1 $(lan_addrs); do
  occ config:system:set trusted_domains $i --value="$h" >/dev/null; i=$((i + 1))
done
occ config:system:set overwriteprotocol --value=http >/dev/null
occ config:system:set overwrite.cli.url --value="http://localhost:$PORT" >/dev/null
occ config:system:set allow_local_remote_servers --value=true --type=boolean >/dev/null
occ config:system:set htaccess.RewriteBase --value=/ >/dev/null   # pretty URLs: /login/v2/poll, /apps/... without index.php
occ maintenance:update:htaccess >/dev/null
occ config:system:set memories.vod.disable --value=true --type=boolean >/dev/null  # no go-vod: videos play untranscoded

if ! occ app:list --output=json 2>/dev/null | grep -q '"memories"'; then
  occ app:install memories >&2
fi
occ app:enable memories >/dev/null 2>&1 || true

occ user:setting beanjar memories timelinePath "/Photos/" >/dev/null
occ user:setting beanjar memories enableTopMemories 1 >/dev/null 2>&1 || true

# Photos into the user's files (Photos/Trip, Photos/Family, Photos/Misc), timestamps kept, then index.
if ! docker exec "$NAME" test -e /var/www/html/data/beanjar/files/Photos/Trip/IMG_0001.jpg; then
  docker exec -u www-data "$NAME" sh -c 'rm -rf /var/www/html/data/beanjar/files/Photos && mkdir -p /var/www/html/data/beanjar/files/Photos && cp -r --preserve=timestamps /seed/photos/. /var/www/html/data/beanjar/files/Photos/'
  occ files:scan beanjar >&2
  occ memories:index >&2
fi
python3 -I "$SRV/summary.py" "http://127.0.0.1:$PORT" "$PORT" "$NAME" "$(lan_addrs | tr '\n' ' ')"
