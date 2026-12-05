---
name: test-servers
description: Bring up (or reuse) throwaway Navidrome (Subsonic), Immich, Music Assistant, Stash or Nextcloud+Memories servers in docker with synthetic content, for testing the matching client apps in Beanjar VMs on the LAN. Use when testing a Subsonic/Navidrome music client, an Immich client, Music Assistant ("Afterglow"), "Stash for webOS", or "Memories TV" (Nextcloud Login Flow v2). For Jellyfin or IPTV use test-jellyfin or test-iptv.
---

# Test servers

Five pinned servers, one command each, all content generated here (ffmpeg, numpy, Pillow); nothing is downloaded
but the images. Needs docker (no sudo), ffmpeg, python3 with numpy and Pillow, fonts-dejavu-core.

Run them on this PC, never on a Beanjar host: the PC has the memory and CPU, the boards stay free for the TV and
the app. VMs reach them over the LAN. Credentials are throwaway: LAN only, never expose them further.

## Start, reuse, stop, reset

`.claude/skills/test-servers/up.sh <server>` with `navidrome`, `immich`, `music-assistant`, `stash` or `nextcloud`.

- Idempotent: makes missing media, starts the containers, does the first-run setup only if needed, waits for the
  import, runs a client-level check, prints URLs (one per LAN address from `ip -4 -br addr`), credentials or API
  key and the content. On a running server it changes nothing and just prints.
- `down.sh <server>`: remove the containers, keep the data.
- Full reset: `down.sh <server>`, then `rm -rf "$TEST_SERVERS_DIR/<server>"` (default
  `${XDG_CACHE_HOME:-$HOME/.cache}/webosbrew-test-servers/<server>`). Immich and Nextcloud keep state in docker
  volumes (`test-immich-db`, `test-nextcloud`): also `docker volume rm` them, plus `rm -rf` the `immich` dir.
  The generated media (`music/`, `photos/`, `stash-clips/` next to the server dirs) can stay.
- Env: `TEST_SERVERS_DIR`, `TEST_<SERVER>_PORT` and `TEST_<SERVER>_NAME` (SERVER upper-case, `-` as `_`, e.g.
  `TEST_MUSIC_ASSISTANT_PORT`; container `test-<server>`), `TEST_MUSIC_ASSISTANT_STREAM_PORT` (8098). Use the same
  values for `up.sh` and `down.sh`. Containers run as your uid where the image allows (not Nextcloud, Immich's
  postgres), `restart: "no"`, so they are gone after a reboot: run `up.sh` again.
- Without the compose plugin (this PC) the scripts use `docker run` with the same settings; the image tags are
  read from each `servers/<server>/compose.yaml`, the one place they live.
- Run one `up.sh` per server at a time, never two against the same server.

## What to give a VM

`http://<PC LAN address>:<port>`: take the address from the UP LAN interface (`up.sh` prints candidates), not
`docker0`/`virbr0`. Tests must not change server settings or users; if one does, reset that server.

| Server | Port | Login | Client family |
|---|---|---|---|
| navidrome 0.65.0 | 4533 | `beanjar` / `beanjar-test` (admin) | Subsonic/OpenSubsonic music clients |
| immich v3.4.2 | 2283 | `beanjar@example.com` / `beanjar-test`, API key printed by `up.sh` | Immich clients |
| music-assistant 2.10.15 | 8095 | `beanjar` / `beanjar-test` (admin) | Music Assistant clients (Afterglow) |
| stash v0.32.0 | 9999 | `beanjar` / `beanjar-test`, API key printed | Stash for webOS |
| nextcloud 34.0.6 + Memories 11.1 | 8080 | `beanjar` / `beanjar-test` (admin) | Memories TV (Login Flow v2) |

## Content and what it checks

| Server | Content | Checks |
|---|---|---|
| navidrome | 12 tracks, 3 albums, 2 artists (60-120 s, one distinct synthetic melody each, no speech). Sine Sunrise 2019 (MP3), Square Dusk 2021 (FLAC), Triangle Night 2023 (3 MP3 + 1 Opus). Tags: title, artist, album artist, track n/N, year, genre. Cover art embedded in MP3/FLAC, folder `cover.jpg` on Triangle Night | browse artists/albums/songs, formats incl. Opus, cover art, year/genre |
| navidrome lyrics | Dawn Tone: `.lrc` sidecar (synced); Morning Arpeggio: embedded USLT (synced); Pixel Evening: embedded FLAC LYRICS (synced); Midnight Ramp: embedded plain text | `getLyricsBySongId` (OpenSubsonic, synced flag + line starts) and legacy `getLyrics`; synced scrolling vs plain |
| immich | 30 JPEGs + 2 MP4s (5 s). Albums Test Trip (12), Test Family (10 photos + 2 videos), 8 photos in no album. EXIF dates 2019-2026, GPS on 8, 2 stored rotated (Orientation 6), 800x600 to 4000x3000, portrait, square, 3840x1600 panorama. Machine learning off | timeline by date, albums, map/places (GPS), orientation, large images, video playback; not smart search |
| music-assistant | Local-files provider on the same generated music as navidrome (12 tracks, 3 albums, 2 artists, same lyrics); read-only | library browse, lyrics in track metadata, cover art |
| stash | 6 scenes "Stash Test Clip 1..6" (20-30 s, big label + running timestamp, 5 H.264/AAC MP4 incl. 480p, 1080p and portrait 720x1280, 1 MKV) | scene list/play, direct stream, portrait, MKV, API key auth |
| nextcloud | The same 30 photos + 2 videos as immich, in `Photos/Trip`, `Photos/Family`, `Photos/Misc`, indexed by Memories (timeline path `/Photos/`); no default skeleton photos | Login Flow v2 over http, Memories timeline/days API, albums by folder |

## Per-server notes and gotchas

- **navidrome**: Subsonic API 1.16.1 with OpenSubsonic. `u`/`p` or token auth (`t` = md5(password+salt), `s`). Admin
  creation uses Navidrome's first-run `POST /auth/createAdmin`. A changed file needs a rescan:
  `startScan.view?fullScan=true`. The `.lrc` sidecar must sit next to the track with the same base name.
- **immich**: header `x-api-key`, API under `/api` (`/api/server/ping`, `/api/albums`, `/api/server/statistics`);
  or `Authorization: Bearer` from `POST /api/auth/login`. The compose set is the release's (server, valkey, postgres
  with vectorchord) minus the machine-learning container; first start takes a minute (migrations). The API key is
  also kept in `<data>/api-key`. Generated EXIF dates are not file dates: the file times are set to them too.
- **music-assistant**: bridge network, ports 8095 (web, REST `/api`, websocket `/ws`), 8098 (stream server) and
  8927 (Sendspin). Its default stream port 8097 is test-iptv's, so `up.sh` moves it to 8098 and sets MA's stream
  address (`publish_ip`) to the first LAN address: players are told to fetch audio from there, and the container's own
  address is not reachable from a VM. If the PC has several LAN addresses or changes address, run `up.sh` again.
  No player is configured and no host networking is used (mDNS discovery does not cross the bridge): the client
  connects to `http://<lan>:8095`, signs in with `POST /auth/login` (`{"credentials":{"username","password"},
  "device_name"}`) and either plays through MA's streams/Sendspin as its own player or controls an existing one.
  Onboarding: `POST /setup` creates the admin and the local-files provider is added through MA's setup-flow API, so
  nothing is left to click; `/info` still shows `onboard_done: false` (the web UI's tour flag), harmless. On first
  start MA fetches a small model from the internet for its Smart Fades feature (startup only, optional).
- **stash**: runs as your uid with `HOME=/data`, `USER=stash` (it panics without). Setup via the `setup` GraphQL
  mutation, then credentials are set, so every call needs the session cookie (`POST /login`) or the header
  `ApiKey: <key>`; without either you get `401`. The key is in `configuration.general.apiKey`.
- **nextcloud**: one container, SQLite, root inside (apache binds port 80), state in the docker volume `test-nextcloud`.
  `up.sh` sets `trusted_domains` to localhost and every LAN address (rerun after the address changes),
  `overwriteprotocol=http`, pretty URLs (`/login/v2` without `index.php`). OCS/Memories requests need
  `OCS-APIRequest: true` or you get `CSRF check failed`. Login Flow v2: `POST /login/v2` returns a `login` URL and a
  poll token; open the URL as `beanjar` (the login page works over plain http), grant, then `POST` the token to the
  poll endpoint for the app password. Memories API: `GET /apps/memories/api/days` (basic auth with an app
  password or the account password). go-vod is disabled, so videos are served as they are.

## Bump an image

Tags are pinned (full release tag, never `latest`; Immich's postgres and valkey keep their digests). To bump:
`docker pull` the new tag, put it in `servers/<server>/compose.yaml` only, reset that server, run `up.sh`, check the
content table still holds. Immich: take the tags from the release's own `docker-compose.yml`. Nextcloud: the
Memories app must support the new major (`min-version`/`max-version` in its `appinfo/info.xml`).
