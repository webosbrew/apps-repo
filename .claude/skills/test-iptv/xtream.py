"""Minimal Xtream Codes API mock for the test IPTV source. Python stdlib only; runs in its own container behind nginx.

Credentials: username `test`, password `test`; anything else gets the auth=0 answer a real server gives (HTTP 200).
Reads /data/xtream.json (written by gen-meta.py) on every request. Answers:
  /player_api.php?username=&password=[&action=...]
      (none) user_info + server_info; get_live_categories, get_live_streams[&category_id], get_vod_categories,
      get_vod_streams[&category_id], get_vod_info&vod_id, get_series_categories, get_series (empty),
      get_short_epg&stream_id[&limit], get_simple_data_table&stream_id
  /get.php?username=&password=&type=m3u_plus   the playlist, with Xtream stream URLs
  /xmltv.php?username=&password=               the XMLTV guide (proxied from epg.xml)
  /live/USER/PASS/ID.EXT, /movie/USER/PASS/ID.EXT   302 to the real stream (any EXT; real servers redirect too)
Wrong credentials on a stream URL give 403. Unknown ids give 404.
"""
import base64
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

USER = PASSWORD = "test"
DATA = "/data/xtream.json"
EXP = 4102444800  # 2100-01-01


def b64(s):
    return base64.b64encode(s.encode()).decode()


def stamp(t):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(t))


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        sys.stderr.write("xtream %s\n" % (fmt % args))

    def send(self, code, body=b"", ctype="application/json", extra=None):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        host = self.headers.get("Host", "localhost")
        d = json.load(open(DATA))
        parts = [p for p in u.path.split("/") if p]
        if len(parts) == 4 and parts[0] in ("live", "movie"):
            if (parts[1], parts[2]) != (USER, PASSWORD):
                return self.send(403, b"Forbidden", "text/plain")
            try:
                sid = int(parts[3].rsplit(".", 1)[0])
            except ValueError:
                sid = -1
            items = d["channels"] if parts[0] == "live" else d["vod"]
            hit = next((i for i in items if i["id"] == sid), None)
            if not hit:
                return self.send(404, b"Not found", "text/plain")
            return self.send(302, b"", "text/plain", {"Location": f"http://{host}{hit['path']}"})
        authed = (q.get("username"), q.get("password")) == (USER, PASSWORD)
        if u.path == "/player_api.php":
            return self.send(200, self.api(d, q, host) if authed else {"user_info": {"auth": 0}})
        if u.path == "/get.php":
            if not authed:
                return self.send(200, b"", "text/plain")
            return self.send(200, self.m3u(d, host).encode(), "audio/x-mpegurl")
        if u.path == "/xmltv.php":
            if not authed:
                return self.send(403, b"Forbidden", "text/plain")
            return self.send(302, b"", "text/plain", {"Location": f"http://{host}/epg.xml"})
        self.send(404, b"Not found", "text/plain")

    def api(self, d, q, host):
        action = q.get("action")
        now = int(time.time())
        cats = lambda: [{"category_id": str(i + 1), "category_name": g, "parent_id": 0} for i, g in enumerate(d["groups"])]
        if not action:
            name, _, port = host.partition(":")
            return {
                "user_info": {"username": USER, "password": PASSWORD, "message": "Test IPTV (webosbrew)", "auth": 1,
                              "status": "Active", "exp_date": str(EXP), "is_trial": "0", "active_cons": "0",
                              "created_at": str(now - 86400), "max_connections": "10",
                              "allowed_output_formats": ["m3u8", "ts"]},
                "server_info": {"url": name, "port": port or "80", "https_port": "", "server_protocol": "http",
                                "rtmp_port": "", "timezone": "UTC", "timestamp_now": now, "time_now": stamp(now)},
            }
        if action == "get_live_categories":
            return cats()
        if action == "get_vod_categories":
            return [{"category_id": "10", "category_name": "Movies", "parent_id": 0}]
        if action in ("get_series_categories", "get_series"):
            return []
        if action == "get_live_streams":
            return [{"num": i + 1, "name": c["name"], "stream_type": "live", "stream_id": c["id"],
                     "stream_icon": f"http://{host}/logos/{c['logo']}.png",
                     "epg_channel_id": c["tvg_id"] if c["epg"] else "", "added": str(now - 86400),
                     "category_id": str(c["group"]), "custom_sid": "", "tv_archive": 0, "direct_source": "",
                     "tv_archive_duration": 0}
                    for i, c in enumerate(d["channels"])
                    if not q.get("category_id") or q["category_id"] == str(c["group"])]
        if action == "get_vod_streams":
            return [{"num": i + 1, "name": v["name"], "stream_type": "movie", "stream_id": v["id"],
                     "stream_icon": f"http://{host}/logos/movies.png", "rating": "5", "rating_5based": 2.5,
                     "added": str(now - 86400), "category_id": "10", "container_extension": v["ext"],
                     "custom_sid": "", "direct_source": ""}
                    for i, v in enumerate(d["vod"]) if not q.get("category_id") or q["category_id"] == "10"]
        if action == "get_vod_info":
            v = next((v for v in d["vod"] if str(v["id"]) == q.get("vod_id")), None)
            if not v:
                return {"info": []}
            return {"info": {"name": v["name"], "movie_image": f"http://{host}/logos/movies.png",
                             "plot": "Synthetic test clip.", "duration_secs": 90, "duration": "00:01:30"},
                    "movie_data": {"stream_id": v["id"], "name": v["name"], "added": str(now - 86400),
                                   "category_id": "10", "container_extension": v["ext"], "custom_sid": "",
                                   "direct_source": ""}}
        if action in ("get_short_epg", "get_simple_data_table"):
            ch = next((c for c in d["channels"] if str(c["id"]) == q.get("stream_id")), None)
            if not ch or not ch["epg"]:
                return {"epg_listings": []}
            ps = [p for p in d["programmes"] if p["channel"] == ch["id"]]
            if action == "get_short_epg":  # the current programme and the following ones
                ps = [p for p in ps if p["end"] > now][:int(q.get("limit", 4))]
            return {"epg_listings": [
                {"id": str(i), "epg_id": "1", "title": b64(p["title"]), "lang": "en", "start": stamp(p["start"]),
                 "end": stamp(p["end"]), "description": b64(p["desc"]), "channel_id": ch["tvg_id"],
                 "start_timestamp": str(p["start"]), "stop_timestamp": str(p["end"]),
                 "now_playing": int(p["start"] <= now < p["end"]), "has_archive": 0}
                for i, p in enumerate(ps)]}
        return []

    def m3u(self, d, host):
        out = ["#EXTM3U"]
        for c in d["channels"]:
            out.append(f'#EXTINF:-1 tvg-id="{c["tvg_id"] if c["epg"] else ""}" tvg-name="{c["name"]}" '
                       f'tvg-logo="http://{host}/logos/{c["logo"]}.png" group-title="{d["groups"][c["group"] - 1]}",{c["name"]}')
            out.append(f"http://{host}/live/{USER}/{PASSWORD}/{c['id']}.{c['ext']}")
        for v in d["vod"]:
            out.append(f'#EXTINF:-1 tvg-id="" tvg-name="{v["name"]}" tvg-logo="http://{host}/logos/movies.png" '
                       f'group-title="Movies",{v["name"]}')
            out.append(f"http://{host}/movie/{USER}/{PASSWORD}/{v['id']}.{v['ext']}")
        return "\n".join(out) + "\n"


ThreadingHTTPServer(("0.0.0.0", 8080), H).serve_forever()
