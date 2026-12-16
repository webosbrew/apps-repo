"""Check the Nextcloud + Memories API as beanjar and print how to connect."""
import base64, json, sys, urllib.request

base, port, name, lan = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split()
USER, PW = "beanjar", "beanjar-test"
auth = {"Authorization": "Basic " + base64.b64encode(f"{USER}:{PW}".encode()).decode(), "OCS-APIRequest": "true"}


def get(path, headers=auth):
    req = urllib.request.Request(base + path, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


st = get("/status.php", {})
days = get("/apps/memories/api/days")
n = sum(d["count"] for d in days)
flow = json.loads(urllib.request.urlopen(urllib.request.Request(base + "/login/v2", b"", method="POST"), timeout=30).read())
assert flow["poll"]["token"] and flow["login"], flow
print(f"Test Nextcloud {st['versionstring']} + Memories, port {port}  (state in docker volume {name})")
print("\nServer URL:")
for a in lan or ["<lan-ip>"]:
    print(f"  http://{a}:{port}")
print(f"Login {USER} / {PW}  (admin)")
print("Login Flow v2: POST <server>/login/v2 -> login URL + poll token (checked); open the URL in a browser, log in as")
print("beanjar, grant access, and the poll endpoint returns an app password. Plain http, no https rewriting.")
print("API calls need the header `OCS-APIRequest: true` (else `CSRF check failed`), basic auth user:app-password.")
print(f"\nMemories timeline: {n} items on {len(days)} days (Photos/Trip 12, Photos/Family 10 + 2 videos, Photos/Misc 8),")
print("EXIF dates 2019-2026, 8 with GPS, 2 stored rotated, sizes 800x600 to 4000x3000. Videos are not transcoded.")
