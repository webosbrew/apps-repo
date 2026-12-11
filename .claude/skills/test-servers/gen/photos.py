"""Generate the synthetic test photos into $1: 30 JPEGs and 2 short MP4s in three folders (Trip, Family, Misc).
Only missing files are made.

Different sizes and aspect ratios (landscape, portrait, square, panorama, a few small), EXIF dates spread over
2019-2026, GPS on 8 of them, two stored rotated with an EXIF Orientation tag, a big label on each so a screenshot
shows which one it is. Videos: 5 s H.264/AAC with a running timestamp and a creation_time.
"""
import datetime, os, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1]
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
SIZES = [(4000, 3000), (3000, 4000), (1920, 1080), (1080, 1920), (2048, 2048), (3840, 1600), (1600, 1200), (800, 600)]
# (name, lat, lon): neutral city labels, only coordinates matter
PLACES = [("Tokyo", 35.6762, 139.6503), ("Paris", 48.8566, 2.3522), ("New York", 40.7128, -74.0060),
          ("Sydney", -33.8688, 151.2093), ("Reykjavik", 64.1466, -21.9426), ("Cape Town", -33.9249, 18.4241),
          ("Lima", -12.0464, -77.0428), ("Oslo", 59.9139, 10.7522)]


def dms(v):
    v = abs(v)
    d = int(v); m = int((v - d) * 60); s = (v - d - m / 60) * 3600
    return (float(d), float(m), round(s, 4))


def make(path, n, size, when, place, rotate):
    random.seed(n)
    w, h = size
    pw, ph = (h, w) if rotate else (w, h)          # stored pixels; Orientation 6 displays them rotated 90 cw
    base = [random.randint(40, 215) for _ in range(3)]
    small = Image.new("RGB", (64, 64))
    px = small.load()
    for y in range(64):
        for x in range(64):
            px[x, y] = tuple(min(255, int(b + (x - 32) * 1.5 + (y - 32) * 0.8 * (i - 1))) for i, b in enumerate(base))
    im = small.resize((pw, ph), Image.BILINEAR)
    d = ImageDraw.Draw(im)
    u = min(pw, ph)
    d.rectangle([0, 0, pw, u // 4], fill=(0, 0, 0))
    d.text((u // 30, u // 40), f"Test Photo {n:02d}", font=ImageFont.truetype(FONT, u // 12), fill="white")
    d.text((u // 30, u // 8), f"{when:%Y-%m-%d}  {w}x{h}" + (f"  {place[0]}" if place else ""),
           font=ImageFont.truetype(FONT, u // 24), fill="yellow")
    for i in range(0, pw, max(1, pw // 8)):         # grid, so scaling and cropping are visible
        d.line([(i, u // 4), (i, ph)], fill=(255, 255, 255), width=max(1, u // 400))
    ex = Image.Exif()
    ex[0x010F], ex[0x0110] = "Test Camera", "Test Camera Model 1"
    if rotate:
        ex[0x0112] = 6
    ds = when.strftime("%Y:%m:%d %H:%M:%S")
    ex[0x0132] = ds
    sub = ex.get_ifd(0x8769)
    sub[0x9003] = sub[0x9004] = ds
    sub[0xA002], sub[0xA003] = w if not rotate else h, h if not rotate else w
    if place:
        g = ex.get_ifd(0x8825)
        g[1] = "N" if place[1] >= 0 else "S"; g[2] = dms(place[1])
        g[3] = "E" if place[2] >= 0 else "W"; g[4] = dms(place[2])
    im.save(path + ".part", "JPEG", quality=85, exif=ex)
    os.rename(path + ".part", path)
    t = when.timestamp()
    os.utime(path, (t, t))


def video(path, n, when):
    fs = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
          f"testsrc2=size=1280x720:rate=25:duration=5,drawbox=x=0:y=0:w=iw:h=260:color=black@0.7:t=fill,"
          f"drawtext=fontfile={FONT}:text='Test Video {n}':fontsize=90:fontcolor=white:x=40:y=30,"
          f"drawtext=fontfile={FONT}:text='%{{pts\\:hms}}':fontsize=110:fontcolor=yellow:x=40:y=130,format=yuv420p",
          "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=5", "-c:v", "libx264", "-preset", "veryfast",
          "-c:a", "aac", "-b:a", "96k", "-metadata", f"creation_time={when:%Y-%m-%dT%H:%M:%S}Z",
          "-movflags", "+faststart", "-f", "mp4", path + ".part"]
    subprocess.run(fs, check=True)
    os.rename(path + ".part", path)
    t = when.timestamp()
    os.utime(path, (t, t))


def main():
    rnd = random.Random(7)
    start = datetime.datetime(2019, 3, 1, 9, 0, 0)
    span = (datetime.datetime(2026, 9, 1) - start).total_seconds()
    folders = ["Trip"] * 12 + ["Family"] * 10 + ["Misc"] * 8
    gps = {2, 5, 8, 11, 14, 17, 22, 26}              # 1-based photo numbers with GPS
    rotated = {4, 19}
    for n in range(1, 31):
        when = start + datetime.timedelta(seconds=span * (n - 1) / 29 + rnd.randint(0, 40000))
        size = SIZES[(n * 3) % len(SIZES)] if n % 7 else (800, 600)
        folder = os.path.join(OUT, folders[n - 1])
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f"IMG_{n:04d}.jpg")
        place = PLACES[sorted(gps).index(n)] if n in gps else None
        if not os.path.exists(path):
            make(path, n, size, when, place, n in rotated)
    for n, when in ((1, datetime.datetime(2024, 7, 14, 12, 0, 0)), (2, datetime.datetime(2025, 12, 24, 18, 30, 0))):
        os.makedirs(os.path.join(OUT, "Family"), exist_ok=True)
        path = os.path.join(OUT, "Family", f"VID_{n:04d}.mp4")
        if not os.path.exists(path):
            video(path, n, when)


main()
