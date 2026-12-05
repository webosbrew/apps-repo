"""First-run setup of Music Assistant (admin, local-files provider on /music, stream address), wait for the import,
check the API and the websocket, print how to connect. Idempotent."""
import base64, json, os, socket, struct, sys, time, urllib.error, urllib.request

base, port, data, stream_port, lan = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5].split()
USER, PW = "beanjar", "beanjar-test"


def post(path, body, token=None):
    req = urllib.request.Request(base + path, json.dumps(body).encode(), {
        "Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            t = r.read()
    except urllib.error.HTTPError as e:
        t = e.read()
    try:
        return json.loads(t)
    except ValueError:
        sys.exit(f"{path}: {t[:200]!r}")


def cmd(token, command, **args):
    return post("/api", {"command": command, "args": args}, token)


r = post("/setup", {"username": USER, "password": PW, "device_name": "test-servers"})  # first run only
if not r.get("success"):
    r = post("/auth/login", {"credentials": {"username": USER, "password": PW}, "device_name": "test-servers"})
assert r.get("success"), r
token = r["token"]

if not [p for p in cmd(token, "config/providers") if p["domain"] == "filesystem_local"]:
    flow = cmd(token, "config/providers/setup", provider_domain="filesystem_local")
    step = cmd(token, "config/flows/submit", flow_id=flow["flow_id"], values={"content_type": "music", "path": "/music"})
    assert step["type"] == "finish", step
    print("added the local-files provider", file=sys.stderr)

# Players are told to fetch the stream from the published address: the container's own is not reachable from the LAN.
cmd(token, "config/core/save", domain="streams", values={"bind_port": int(stream_port), "publish_ip": (lan or ["auto"])[0]})

for _ in range(120):
    tracks = cmd(token, "music/tracks/count")
    if isinstance(tracks, int) and tracks >= 12:
        break
    time.sleep(1)
else:
    sys.exit(f"import did not reach 12 tracks (have {tracks})")
albums, artists = cmd(token, "music/albums/count"), cmd(token, "music/artists/count")


def ws_check(token):
    """Minimal websocket client: server info on connect, then authenticate and count the tracks."""
    s = socket.create_connection(("127.0.0.1", int(port)), timeout=20)
    s.sendall((f"GET /ws HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
               f"Sec-WebSocket-Key: {base64.b64encode(os.urandom(16)).decode()}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
    buf = b""
    while b"\r\n\r\n" not in buf:
        buf += s.recv(4096)
    buf = buf.split(b"\r\n\r\n", 1)[1]

    def recv_exact(n):
        nonlocal buf
        while len(buf) < n:
            buf += s.recv(65536)
        out, buf = buf[:n], buf[n:]
        return out

    def recv_msg():
        data_ = b""
        while True:
            b1, b2 = recv_exact(2)
            n = b2 & 127
            n = struct.unpack(">H", recv_exact(2))[0] if n == 126 else struct.unpack(">Q", recv_exact(8))[0] if n == 127 else n
            data_ += recv_exact(n)
            if b1 & 0x80:
                return json.loads(data_)

    def send(obj):
        p = json.dumps(obj).encode()
        mask = os.urandom(4)
        hdr = bytes([0x81]) + (bytes([0x80 | len(p)]) if len(p) < 126 else bytes([0x80 | 126]) + struct.pack(">H", len(p)))
        s.sendall(hdr + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(p)))

    info = recv_msg()
    send({"message_id": "1", "command": "auth", "args": {"token": token}})
    recv_msg()
    send({"message_id": "2", "command": "music/tracks/count"})
    while True:
        m = recv_msg()
        if m.get("message_id") == "2":
            return info, m.get("result")


info, ws_tracks = ws_check(token)
assert ws_tracks == tracks, (ws_tracks, tracks)
print(f"Test Music Assistant {info['server_version']}, port {port}  (data {data})")
print("\nServer URL (web UI, REST /api, websocket /ws):")
for a in lan or ["<lan-ip>"]:
    print(f"  http://{a}:{port}")
print(f"Login {USER} / {PW}  (admin). Token: POST /auth/login {{\"credentials\":{{\"username\":...,\"password\":...}},\"device_name\":...}}")
print(f"  -> {{\"success\":true,\"token\":...}}; send it as `Authorization: Bearer` or in the websocket `auth` command.")
print(f"Also published: stream server {(lan or ['<lan-ip>'])[0]}:{stream_port} (set as MA's stream address; default 8097 clashes with test-iptv),")
print("  Sendspin websocket 8927. No player is configured: a player is the client itself (or a Sendspin/Universal player).")
print(f"\nLibrary (local-files provider, read-only /music, same files as test-navidrome): {tracks} tracks, {albums} albums, {artists} artists.")
print("Lyrics: MA reads the sidecar .lrc and the embedded lyrics (track metadata `lrc_lyrics` / `lyrics`, via music/item_by_uri);")
print("  online metadata providers (lrclib, musicbrainz, ...) are left on and need internet, only the local data is checked.")
