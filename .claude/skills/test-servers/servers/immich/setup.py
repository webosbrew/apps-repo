"""First-run setup of Immich (admin, API key, no ML), upload the generated photos into albums, print how to connect.
Idempotent: the admin, key, assets and albums are only created when missing."""
import datetime, json, os, sys, urllib.error, urllib.request, uuid

base, port, data, photos, lan = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5].split()
EMAIL, PW, KEYNAME = "beanjar@example.com", "beanjar-test", "test-servers"
keyfile = os.path.join(data, "api-key")


def call(method, path, body=None, headers=None, raw=None):
    h = dict(headers or {})
    data_ = raw
    if body is not None:
        data_ = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(base + "/api" + path, data_, h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return r.status, json.loads(t) if t else None
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


# 1. admin
if not call("GET", "/server/config")[1].get("isInitialized"):
    c, r = call("POST", "/auth/admin-sign-up", {"email": EMAIL, "password": PW, "name": "Beanjar Test"})
    assert c in (200, 201), (c, r)
    print("created admin", EMAIL, file=sys.stderr)
c, r = call("POST", "/auth/login", {"email": EMAIL, "password": PW})
assert c in (200, 201), f"login failed: {c} {r}"
bearer = {"Authorization": "Bearer " + r["accessToken"]}

# 2. onboarding off, machine learning off (no ML container)
call("PUT", "/users/me/onboarding", {"isOnboarded": True}, bearer)
c, cfg = call("GET", "/system-config", headers=bearer)
if c == 200 and cfg["machineLearning"]["enabled"]:
    cfg["machineLearning"]["enabled"] = False
    call("PUT", "/system-config", cfg, bearer)

# 3. API key (the secret is only shown at creation: keep it in the data dir)
key = open(keyfile).read().strip() if os.path.exists(keyfile) else None
if key and call("GET", "/users/me", headers={"x-api-key": key})[0] != 200:
    key = None
if not key:
    c, r = call("POST", "/api-keys", {"name": KEYNAME, "permissions": ["all"]}, bearer)
    assert c in (200, 201), (c, r)
    key = r["secret"]
    open(keyfile, "w").write(key + "\n")
api = {"x-api-key": key}

# 4. upload what is missing (Immich dedups by checksum, so a rerun is harmless)
def upload(path):
    st = os.stat(path)
    iso = lambda t: datetime.datetime.fromtimestamp(t, datetime.timezone.utc).isoformat()
    b = uuid.uuid4().hex
    fields = {"deviceAssetId": os.path.basename(path) + str(int(st.st_mtime)), "deviceId": "test-servers",
              "fileCreatedAt": iso(st.st_mtime), "fileModifiedAt": iso(st.st_mtime)}
    parts = b"".join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items())
    parts += (f'--{b}\r\nContent-Disposition: form-data; name="assetData"; filename="{os.path.basename(path)}"\r\n'
              "Content-Type: application/octet-stream\r\n\r\n").encode() + open(path, "rb").read() + f"\r\n--{b}--\r\n".encode()
    c, r = call("POST", "/assets", headers={**api, "Content-Type": f"multipart/form-data; boundary={b}"}, raw=parts)
    assert c in (200, 201), (c, r)
    return r["id"]


albums = {a["albumName"]: a for a in call("GET", "/albums", headers=api)[1]}
for folder in ("Trip", "Family"):
    name = f"Test {folder}"
    files = sorted(os.listdir(os.path.join(photos, folder)))
    if name in albums and albums[name]["assetCount"] >= len(files):
        continue
    ids = [upload(os.path.join(photos, folder, f)) for f in files]
    if name in albums:
        call("PUT", f"/albums/{albums[name]['id']}/assets", {"ids": ids}, api)
    else:
        c, r = call("POST", "/albums", {"albumName": name, "assetIds": ids}, api)
        assert c in (200, 201), (c, r)
for f in sorted(os.listdir(os.path.join(photos, "Misc"))):
    upload(os.path.join(photos, "Misc", f))

c, st = call("GET", "/server/statistics", headers=api)
albums = call("GET", "/albums", headers=api)[1]
ver = call("GET", "/server/version")[1]
print(f"Test Immich v{ver['major']}.{ver['minor']}.{ver['patch']}, port {port}  (data {data}; machine learning off)")
print("\nServer URL:")
for a in lan or ["<lan-ip>"]:
    print(f"  http://{a}:{port}   (API under /api)")
print(f"Login {EMAIL} / {PW}  (admin)")
print(f"API key (header `x-api-key: <key>`, all permissions):\n  {key}")
print(f"\nLibrary: {st['photos']} photos, {st['videos']} videos in the timeline; albums:")
for a in sorted(albums, key=lambda a: a["albumName"]):
    print(f"  {a['albumName']}: {a['assetCount']} assets")
print("Photos: EXIF dates 2019-2026, 8 with GPS (Tokyo, Paris, ...), 2 stored rotated (Orientation 6), sizes from")
print("800x600 to 4000x3000, portrait, square and 3840x1600 panorama; 2 videos (5 s H.264/AAC, 2024 and 2025);")
print("8 photos belong to no album. Smart search does not work (no ML container).")
