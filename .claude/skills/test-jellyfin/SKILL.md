---
name: test-jellyfin
description: Bring up (or reuse) a throwaway Jellyfin server in docker with synthetic test clips, for testing Jellyfin/Emby-type client apps in Beanjar VMs on the LAN. Use when testing a Jellyfin client submission, anything in the `jellyfin` group of conf/groups.yml, or any app that needs a media server to play from.
---

# Test Jellyfin server

A pinned Jellyfin in docker with three generated clips and a ready user. Nothing is downloaded but the image.
Needs docker (no sudo), ffmpeg, python3.

Run it on this PC, never on a Beanjar host (the Pi, the Rock Pis): the PC has the memory and CPU for scans and
any transcode, and the boards stay free for the TV and the app under test. VMs reach it over the LAN.

## Start, reuse, stop, reset

- `.claude/skills/test-jellyfin/up.sh`: idempotent. Makes missing clips, starts the container, runs the setup
  wizard and creates the Movies library only if needed, waits for the scan, prints URL, credentials and item
  IDs and streams. On a running server it changes nothing and just prints.
- `down.sh`: remove the container, keep the data (user, library, clips).
- Full reset: `down.sh`, then `rm -rf` the data dir.
- Env: `TEST_JELLYFIN_DIR` (data, default `${XDG_CACHE_HOME:-$HOME/.cache}/webosbrew-test-jellyfin`, outside the
  repo), `TEST_JELLYFIN_PORT` (8096), `TEST_JELLYFIN_NAME` (container, `test-jellyfin`). Use the same values for
  `up.sh` and `down.sh`. It runs as your uid, `restart: "no"`, so it is gone after a reboot: run `up.sh` again.
- Without the compose plugin the scripts fall back to `docker run` with the same settings.

## What to give a VM

Server URL `http://<PC LAN address>:8096`: find the address with `ip -4 -br addr` (the UP LAN interface, not
`docker0`/`virbr0`); `up.sh` prints candidates. Users `beanjar` / `beanjar-test` (admin, hidden from the login list) and `viewer` / `viewer-test`
(ordinary, shown on the login list, for multi-user and profile-picker clients); throwaway, LAN only, never
expose them beyond the LAN. Quick Connect is on (stock default): approve a code with
`POST /QuickConnect/Authorize?code=CODE` as either user. Several VMs can use it at once for playback. Tests must not change server settings or
users; if one does, reset afterwards.

## Clips (Movies library, `<data>/media/movies`)

Every clip has a large burned-in running timestamp: two screenshots a few seconds apart show moving vs frozen video.

| Item | File | Content | Checks |
|---|---|---|---|
| Test Movie AVC | mkv, 90 s | 1080p24 H.264 High, AAC stereo eng "English 440Hz" and jpn "Japanese 880Hz", embedded eng SRT, cue "Subtitle N at T s" every 5 s | video plays; audio track switch (440 vs 880 Hz); subtitle on/off and cue text |
| Test Movie HEVC | mp4, 60 s | 1080p HEVC Main, AAC | HEVC direct play vs transcode |
| Test Movie Surround | mkv, 60 s | 1080p H.264, AC3 5.1 eng, external sidecar `.eng.srt` | AC3 direct play vs audio transcode; external subtitle |

Jellyfin strips codec words like `H264` and `AC3` from names, hence AVC and Surround. The year only sets ProductionYear.

## Gotchas

- Jellyfin 12 answers `401` to `X-Emby-Token`. Send `Authorization: MediaBrowser Client="…", Device="…",
  DeviceId="…", Version="…", Token="…"` (the token comes from `POST /Users/AuthenticateByName`, body
  `{"Username":…,"Pw":…}`, same header without Token). This is a stock server's default, not a quirk of this setup:
  a client that only sends `X-Emby-Token` fails against a current Jellyfin, so report that as a client problem.
- Direct play or transcode: `GET /Sessions` with the header above, look at `PlayState.PlayMethod` and
  `TranscodingInfo` (codecs, `IsVideoDirect`/`IsAudioDirect`); or `docker logs test-jellyfin`, where a transcode
  shows an ffmpeg command line.
- The server only serves files; decoding happens in the VM. Note which Beanjar host the VM ran on, since a
  playback failure can be the host's media path rather than the app's.

## Bump the image

The tag in `compose.yaml` is pinned (full build tag, not `latest`). To bump: `docker pull jellyfin/jellyfin:12`
(or the wanted line), find the matching dated tag on Docker Hub (same digest as `docker image inspect --format
'{{.RepoDigests}}'`), put it in `compose.yaml`, reset, run `up.sh`, check the table above still holds. Change the
tag in one place only: the `docker run` fallback reads it from `compose.yaml`.
