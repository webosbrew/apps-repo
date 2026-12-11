---
name: test-iptv
description: Bring up (or reuse) a throwaway test IPTV source in docker with synthetic channels, an XMLTV guide and an Xtream Codes API mock, for testing IPTV/M3U player apps in Beanjar VMs on the LAN. Use when testing any IPTV, M3U, HLS-channel or Xtream player submission.
---

# Test IPTV source

An M3U playlist, an EPG and an Xtream login on one port, served by pinned images in docker: nginx, a small Python
Xtream mock, and two ffmpeg writers that keep two HLS channels live. Everything is generated with ffmpeg; nothing
is downloaded but the images. Needs docker (no sudo), ffmpeg (with libx264, libx265, drawtext), python3.

Run it on this PC, never on a Beanjar host (the Pi, the Rock Pis): the PC has the CPU for the live writers, and
the boards stay free for the TV and the app under test. VMs reach it over the LAN.

## Start, reuse, stop, reset

- `.claude/skills/test-iptv/up.sh`: idempotent. Generates missing media (about a minute the first time, then
  cached), regenerates the playlist and the guide, starts the containers, waits until the live playlists have a
  segment and the Xtream mock answers, prints the URLs. On a running source it only refreshes the guide and prints.
- `down.sh`: remove the containers, keep the data (media, playlist).
- Full reset: `down.sh`, then `rm -rf` the data dir.
- Env: `TEST_IPTV_DIR` (data, default `${XDG_CACHE_HOME:-$HOME/.cache}/webosbrew-test-iptv`, outside the repo),
  `TEST_IPTV_PORT` (8097), `TEST_IPTV_NAME` (container name prefix, `test-iptv`; the others are
  `-xtream`, `-news`, `-sport`). Use the same values for `up.sh` and `down.sh`. The live writers and the Xtream
  mock run as your uid; nginx runs as the image's own user. `restart: "no"`, so it is gone after a reboot: run
  `up.sh` again.
- Without the compose plugin the scripts fall back to `docker run` on a network named like the prefix, with the same
  settings.

## What to give a VM

`up.sh` prints these for each LAN address of this PC (the UP interfaces, not `docker0`/`virbr0`); give the VM the
one on its network, never a hard-coded address:

- M3U `http://<PC>:8097/playlist.m3u` (it carries `url-tvg`, `tvg-id`, `tvg-logo`, two or more groups)
- EPG `http://<PC>:8097/epg.xml`
- Xtream server `http://<PC>:8097`, user `test`, password `test`. Wrong credentials give `{"user_info":{"auth":0}}`
  as a real server does. `get.php?username=test&password=test&type=m3u_plus` returns the playlist with Xtream
  stream URLs.

Throwaway, LAN only, no authentication on the files. The M3U and the EPG use whatever address the player requested
them with, so they work from any interface.

## Channels

Every clip has a large burned-in label and a running timestamp (`hh:mm:ss`): two screenshots a few seconds apart
show moving vs frozen video and which channel is on. The live loops are 60 s, so their timestamp wraps.

| # | Channel | Content | Checks |
|---|---|---|---|
| 1 | Test News | live HLS, 1080p25 H.264 + AAC stereo, 6 s segments, window of 6, no ENDLIST | live playback; a playlist that keeps refreshing; live-edge handling (no ENDLIST, no fixed duration) |
| 2 | Test Sport | live HLS, 720p50 H.264 + AAC | 50 fps live, switching between two live channels |
| 3 | Test Movies | VOD HLS, 1080p24 H.264, AAC renditions eng 440 Hz and jpn 880 Hz, WebVTT subtitle rendition eng (cue "Subtitle N at T s" every 5 s), 90 s | seek; audio track switch (440 vs 880 Hz); subtitle on/off and cue text |
| 4 | Test HEVC | VOD HLS, HEVC Main 1080p24, fMP4 segments + AAC, 60 s | HEVC decode in the VM; fMP4 HLS |
| 5 | Test TS | progressive MPEG-TS (not HLS), H.264 + AC3 5.1, 120 s | plain TS URL; AC3 direct play vs fallback |
| 6 | Test Broken | URL that answers 404 | how the player reports a dead channel (no hang, no crash) |

The guide covers channels 1 to 5: programmes of 30 min from 24 h before to 48 h after the time `up.sh` ran ("News
at 17:00", times in UTC, with a description), so a guide has a current and a next programme. Re-run `up.sh` if the
test runs for more than a day.

Xtream ids: live streams 1 to 6 are the same channels (`/live/test/test/<id>.m3u8`, `.ts` for 5; they answer 302
to the real stream, any extension works); VOD 101 (Movies), 102 (HEVC), 103 (TS) at `/movie/test/test/<id>.<ext>`;
the categories are Live, On Demand, Formats and errors, and Movies for VOD. Supported actions are listed in
`xtream.py`; series are empty.

## Seeing what the player did

`docker logs test-iptv` is the nginx access log: every playlist, segment and logo the player requested, with
status. `docker logs test-iptv-xtream` shows the Xtream calls. A player that never requests `epg.xml` or the
logos did not use them. `curl -s localhost:8097/hls/news/index.m3u8` shows the live window: `EXT-X-MEDIA-SEQUENCE`
rises by one every 6 s once the window is full (the first minute it is still filling).

## Gotchas

- Web-app players fetch cross-origin: every response carries `Access-Control-Allow-Origin: *` and answers
  `OPTIONS`. A failure that is not CORS is the app's.
- Live HLS and the guide are generated at `up.sh` time: a source left running for days has a stale guide and fine live
  video. The live writers stream-copy, so CPU use is small.
- The server only serves files; decoding happens in the VM. Note which Beanjar host the VM ran on, since a
  playback failure can be the host's media path rather than the app's.

## Bump the images

The tags in `compose.yaml` are pinned (full version tags, not `latest`): `nginx`, `python` (Alpine), and
`linuxserver/ffmpeg`. To bump: `docker pull` the new tag (that proves it exists), put it in `compose.yaml`, run
`down.sh`, then `up.sh`, and check the table above still holds. Change a tag in one place only: the `docker run`
fallback reads it from `compose.yaml`.
