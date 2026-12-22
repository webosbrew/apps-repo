"""Write the channel metadata of the test IPTV source into DATA_DIR/www: playlist.m3u, epg.xml, and
DATA_DIR/xtream.json (read by the Xtream mock). Regenerated on every up.sh, so the EPG is always centred on now.

usage: python3 -I gen-meta.py DATA_DIR

playlist.m3u carries the placeholder @HOST@, which nginx replaces with the Host header of the request, so the same
file works whatever address the player used. epg.xml is plain XMLTV (UTC times, programmes of 30 min, 24 h back to 48 h on).
"""
import json
import sys
import time
from pathlib import Path
from xml.sax.saxutils import escape

DIR = Path(sys.argv[1])
WWW = DIR / "www"

# id, tvg-id, name, group, logo, HLS/TS path, Xtream extension, EPG title prefix, what it is
CHANNELS = [
    (1, "test.news", "Test News", "Live", "news", "/hls/news/index.m3u8", "m3u8", "News"),
    (2, "test.sport", "Test Sport", "Live", "sport", "/hls/sport/index.m3u8", "m3u8", "Sport"),
    (3, "test.movies", "Test Movies", "On Demand", "movies", "/hls/movies/master.m3u8", "m3u8", "Movie"),
    (4, "test.hevc", "Test HEVC", "On Demand", "hevc", "/hls/hevc/master.m3u8", "m3u8", "HEVC Feature"),
    (5, "test.ts", "Test TS", "Formats and errors", "ts", "/ts/test.ts", "ts", "Transport Stream Show"),
    (6, "test.broken", "Test Broken", "Formats and errors", "broken", "/hls/broken/index.m3u8", "m3u8", None),
]
# Xtream VOD items: id, name, path, extension
VOD = [
    (101, "Test Movie AVC (audio and subtitle renditions)", "/hls/movies/master.m3u8", "m3u8"),
    (102, "Test Movie HEVC", "/hls/hevc/master.m3u8", "m3u8"),
    (103, "Test Movie Surround (TS, AC3 5.1)", "/ts/test.ts", "ts"),
]
GROUPS = ["Live", "On Demand", "Formats and errors"]
STEP = 1800

now = int(time.time())
first = now // STEP * STEP - 24 * 3600
last = now // STEP * STEP + 48 * 3600
progs = []  # (channel index, start, end, title, desc)
for cid, tvg, name, _g, _l, _p, _e, prefix in CHANNELS:
    if prefix is None:
        continue
    for t in range(first, last, STEP):
        hhmm = time.strftime("%H:%M", time.gmtime(t))
        progs.append((cid, t, t + STEP, f"{prefix} at {hhmm}",
                      f"{name}: the {hhmm} UTC slot ({time.strftime('%Y-%m-%d', time.gmtime(t))}). "
                      "Synthetic guide data from the webosbrew test IPTV source."))

xmltv = lambda t: time.strftime("%Y%m%d%H%M%S +0000", time.gmtime(t))
x = ['<?xml version="1.0" encoding="UTF-8"?>', '<tv generator-info-name="webosbrew-test-iptv">']
for cid, tvg, name, _g, logo, *_ in CHANNELS:
    if CHANNELS[cid - 1][7] is None:
        continue
    x.append(f'<channel id="{tvg}"><display-name>{escape(name)}</display-name>'
             f'<icon src="http://@HOST@/logos/{logo}.png"/></channel>')
for cid, s, e, title, desc in progs:
    x.append(f'<programme start="{xmltv(s)}" stop="{xmltv(e)}" channel="{CHANNELS[cid - 1][1]}">'
             f'<title lang="en">{escape(title)}</title><desc lang="en">{escape(desc)}</desc></programme>')
x.append("</tv>")
(WWW / "epg.xml").write_text("\n".join(x) + "\n")

m = ['#EXTM3U url-tvg="http://@HOST@/epg.xml"']
for cid, tvg, name, group, logo, path, *_ in CHANNELS:
    m.append(f'#EXTINF:-1 tvg-id="{tvg}" tvg-name="{name}" tvg-logo="http://@HOST@/logos/{logo}.png" '
             f'group-title="{group}",{name}')
    m.append(f"http://@HOST@{path}")
(WWW / "playlist.m3u").write_text("\n".join(m) + "\n")

(DIR / "xtream.json").write_text(json.dumps({
    "generated": now,
    "groups": GROUPS,
    "channels": [dict(id=c[0], tvg_id=c[1], name=c[2], group=GROUPS.index(c[3]) + 1, logo=c[4], path=c[5], ext=c[6],
                      epg=c[7] is not None) for c in CHANNELS],
    "vod": [dict(id=v[0], name=v[1], path=v[2], ext=v[3]) for v in VOD],
    "programmes": [dict(channel=p[0], start=p[1], end=p[2], title=p[3], desc=p[4]) for p in progs],
}))
