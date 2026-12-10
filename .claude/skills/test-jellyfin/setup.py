"""Idempotent setup of the test Jellyfin: wizard, user, Movies library, scan. Prints the result.

usage: python3 -I setup.py BASE_URL PORT
"""
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

BASE, PORT = sys.argv[1].rstrip("/"), sys.argv[2]
USER, PASSWORD = "beanjar", "beanjar-test"
# A second, ordinary user shown on the login screen (/Users/Public), for multi-user clients.
USER2, PASSWORD2 = "viewer", "viewer-test"
EXPECTED = 3
CLIENT = 'Client="test-jellyfin-setup", Device="setup", DeviceId="test-jellyfin-setup", Version="1.0"'


def call(method, path, body=None, token=None, raw=False):
    headers = {"Content-Type": "application/json"}
    # Jellyfin 12 rejects X-Emby-Token; the token must be in the Authorization header.
    headers["Authorization"] = "MediaBrowser " + CLIENT + (f', Token="{token}"' if token else "")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        out = r.read()
    return out if raw or not out else json.loads(out)


def wait(what, fn, tries=90, delay=2):
    for _ in range(tries):
        try:
            v = fn()
            if v:
                return v
        except (urllib.error.URLError, ConnectionError, OSError):
            pass
        time.sleep(delay)
    sys.exit(f"timed out waiting for {what}")


def public():
    r = call("GET", "/System/Info/Public")
    return r if "Version" in r else None  # a starting server answers with a stub


info = wait("server", public)

def wizard():
    call("POST", "/Startup/Configuration",
         {"UICulture": "en-US", "MetadataCountryCode": "US", "PreferredMetadataLanguage": "en"})
    call("GET", "/Startup/User")  # creates the default user record the next call renames
    call("POST", "/Startup/User", {"Name": USER, "Password": PASSWORD})
    call("POST", "/Startup/RemoteAccess", {"EnableRemoteAccess": True, "EnableAutomaticPortMapping": False})
    call("POST", "/Startup/Complete")
    return True


if not info.get("StartupWizardCompleted"):
    print("running startup wizard", file=sys.stderr)
    wait("startup wizard", wizard, tries=15)  # the port answers before the server is ready; steps are repeatable

auth = call("POST", "/Users/AuthenticateByName", {"Username": USER, "Pw": PASSWORD})
token, uid = auth["AccessToken"], auth["User"]["Id"]

users = {u["Name"]: u for u in call("GET", "/Users", token=token)}
if USER2 not in users:
    print(f"creating user {USER2}", file=sys.stderr)
    users[USER2] = call("POST", "/Users/New", {"Name": USER2, "Password": PASSWORD2}, token=token)
policy = users[USER2]["Policy"]
if policy.get("IsHidden"):
    policy["IsHidden"] = False
    call("POST", f"/Users/{users[USER2]['Id']}/Policy", policy, token=token, raw=True)

folders = call("GET", "/Library/VirtualFolders", token=token)
if not any(f["Name"] == "Movies" for f in folders):
    print("creating Movies library", file=sys.stderr)
    call("POST", "/Library/VirtualFolders?name=Movies&collectionType=movies&refreshLibrary=true",
         {"LibraryOptions": {"PathInfos": [{"Path": "/media/movies"}]}}, token=token, raw=True)


def items():
    return call("GET", f"/Users/{uid}/Items?Recursive=true&IncludeItemTypes=Movie&SortBy=SortName", token=token)["Items"]


if len(items()) < EXPECTED:
    call("POST", "/Library/Refresh", token=token, raw=True)  # no-op-ish if a scan is already running
    wait(f"{EXPECTED} movies", lambda: len(items()) >= EXPECTED, tries=100, delay=3)

lan = []
try:
    for line in subprocess.run(["ip", "-4", "-br", "addr"], capture_output=True, text=True).stdout.splitlines():
        p = line.split()
        if len(p) > 2 and p[1] == "UP" and not p[0].startswith(("docker", "br-", "veth")):
            lan += [x.split("/")[0] for x in p[2:]]
except OSError:
    pass

print(f"Jellyfin {info['Version']}  port {PORT}")
print("URL (use a LAN address of this PC): " + ", ".join(f"http://{a}:{PORT}" for a in lan or ["<lan-ip>"]))
print(f"user {USER}  password {PASSWORD}  (admin, hidden from the login list; throwaway, LAN only)")
print(f"user {USER2}  password {PASSWORD2}  (shown on the login list)")
print(f"user id {uid}")
for it in items():
    full = call("GET", f"/Users/{uid}/Items/{it['Id']}", token=token)
    src = full["MediaSources"][0]
    print(f"\n{full['Name']}  id {full['Id']}  container {src.get('Container')}")
    for s in src["MediaStreams"]:
        ext = " external" if s.get("IsExternal") else ""
        print("  {} #{} {} {} lang={} title={!r} {}{}{}".format(
            s["Type"], s["Index"], s.get("Codec"), s.get("Profile") or "", s.get("Language"), s.get("Title"),
            f"{s['Width']}x{s['Height']}" if s.get("Width") else (f"{s.get('Channels')}ch" if s.get("Channels") else ""),
            ext, " default" if s.get("IsDefault") else ""))
