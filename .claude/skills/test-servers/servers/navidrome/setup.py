"""Create the admin on first run, scan the library, print how to connect. Idempotent."""
import hashlib, json, sys, time, urllib.request, urllib.parse

base, port, data, lan = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split()
USER, PW = "beanjar", "beanjar-test"


def http(path, body=None, headers=None):
    req = urllib.request.Request(base + path, json.dumps(body).encode() if body is not None else None,
                                 {"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def sub(view, **q):
    salt = "testsalt"
    p = dict(u=USER, t=hashlib.md5((PW + salt).encode()).hexdigest(), s=salt, v="1.16.1", c="test-servers", f="json", **q)
    with urllib.request.urlopen(f"{base}/rest/{view}.view?" + urllib.parse.urlencode(p), timeout=60) as r:
        return json.loads(r.read())["subsonic-response"]


code, r = http("/auth/createAdmin", {"username": USER, "password": PW})
if code == 200:
    print("created admin", USER, file=sys.stderr)
else:  # already set up: the login must work
    code, r = http("/auth/login", {"username": USER, "password": PW})
    assert code == 200, f"admin exists but login failed: {code} {r}"

want = 12
for attempt in range(120):
    st = sub("getScanStatus")["scanStatus"]
    songs = sub("search3", query="", songCount=500).get("searchResult3", {}).get("song", [])
    if not st["scanning"] and len(songs) >= want:
        break
    if not st["scanning"] and attempt == 0 and len(songs) < want:
        sub("startScan", fullScan="true")
    time.sleep(1)
else:
    sys.exit(f"scan did not reach {want} songs (have {len(songs)})")

print(f"Test Navidrome (Subsonic API), port {port}  (data {data})")
print("\nServer URL:")
for a in lan or ["<lan-ip>"]:
    print(f"  http://{a}:{port}")
print(f"User {USER} / password {PW}  (admin; Subsonic API API version 1.16.1; token auth u/t/s works, also plain p=)")
albums = sub("getAlbumList2", type="alphabeticalByName", size=50)["albumList2"]["album"]
print(f"\nLibrary: {len(songs)} tracks, {len(albums)} albums, 2 artists (generated tones, 60-120 s):")
for a in albums:
    al = sub("getAlbum", id=a["id"])["album"]
    fmts = sorted({s.get("suffix", "?") for s in al["song"]})
    print(f"  {a['artist']} - {a['name']} ({a.get('year')}): {len(al['song'])} tracks, {'/'.join(fmts)}")
print("Lyrics: 01 Dawn Tone (.lrc sidecar, synced), 02 Morning Arpeggio (embedded USLT, synced), Pixel Evening (FLAC")
print("  embedded, synced), Midnight Ramp (embedded, plain). getLyricsBySongId / getLyrics return them.")
print("Cover art: embedded in MP3 and FLAC; Triangle Night has a folder cover.jpg (its Opus track carries none).")
