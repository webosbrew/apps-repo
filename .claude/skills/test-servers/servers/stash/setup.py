"""First-run setup of Stash (library, credentials, API key), scan, print how to connect. Idempotent."""
import http.cookiejar, json, sys, time, urllib.parse, urllib.request

base, port, data, lan = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split()
USER, PW = "beanjar", "beanjar-test"
jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))


def gql(query, key=None):
    req = urllib.request.Request(base + "/graphql", json.dumps({"query": query}).encode(),
                                 {"Content-Type": "application/json", **({"ApiKey": key} if key else {})})
    with op.open(req, timeout=60) as r:
        d = json.loads(r.read())
    if d.get("errors"):
        sys.exit(f"graphql error: {d['errors']}")
    return d["data"]


def login():
    op.open(urllib.request.Request(base + "/login", urllib.parse.urlencode(
        {"username": USER, "password": PW, "returnURL": "/"}).encode()), timeout=30).read()


try:
    status = gql("{systemStatus{status}}")["systemStatus"]["status"]
except urllib.error.HTTPError as e:  # credentials are set: a re-run needs the session
    assert e.code == 401, e
    login()
    status = gql("{systemStatus{status}}")["systemStatus"]["status"]
if status == "SETUP":
    gql('''mutation{setup(input:{configLocation:"/data/config.yml",stashes:[{path:"/media",excludeVideo:false,
excludeImage:true}],databaseFile:"/data/stash-go.sqlite",generatedLocation:"/data/generated",cacheLocation:"/data/cache",
blobsLocation:"/data/blobs",storeBlobsInDatabase:false})}''')
    for _ in range(30):
        if gql("{systemStatus{status}}")["systemStatus"]["status"] == "OK":
            break
        time.sleep(1)
    gql(f'mutation{{configureGeneral(input:{{username:"{USER}",password:"{PW}"}}){{username}}}}')
    print("first-run setup done", file=sys.stderr)

# Credentials are set, so everything else needs the session (or the API key).
login()
key = gql("{configuration{general{apiKey}}}")["configuration"]["general"]["apiKey"]
if not key:
    key = gql("mutation{generateAPIKey(input:{})}")["generateAPIKey"]

count = gql("{findScenes{count}}")["findScenes"]["count"]
if count < 6:
    gql("mutation{metadataScan(input:{scanGenerateCovers:true,scanGeneratePreviews:true})}")
    for _ in range(180):
        count = gql("{findScenes{count}}")["findScenes"]["count"]
        jobs = gql("{jobQueue{id status}}")["jobQueue"] or []
        if count >= 6 and not jobs:
            break
        time.sleep(1)
    else:
        sys.exit(f"scan did not finish: {count} scenes")

scenes = gql("{findScenes(filter:{sort:\"path\",per_page:20}){scenes{title files{path width height video_codec audio_codec duration}}}}",
             key)["findScenes"]["scenes"]
print(f"Test Stash, port {port}  (data {data})")
print("\nServer URL:")
for a in lan or ["<lan-ip>"]:
    print(f"  http://{a}:{port}")
print(f"Web login {USER} / {PW}")
print(f"API key (header `ApiKey: <key>`, GraphQL at /graphql):\n  {key}")
print(f"\nLibrary: {len(scenes)} scenes in /media (generated, label 'Stash Test Clip N' + running timestamp):")
for s in scenes:
    f = s["files"][0]
    print(f"  {f['path'].rsplit('/', 1)[-1]}: {f['width']}x{f['height']} {f['video_codec']}/{f['audio_codec']} {f['duration']:.0f} s")
print("Clip 5 is portrait (720x1280), clip 6 is MKV, clip 4 is 1080p.")
