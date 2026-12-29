"""Generate the synthetic test music library into $1 (Artist/Album/NN - Title.ext). Only missing files are made.

12 tracks, 3 albums, 2 artists; every track is a distinct synthetic melody (no speech), 60-120 s,
with title/artist/album/track/year/genre tags, embedded cover art (MP3, FLAC), mixed formats, and
synced lyrics on some tracks (LRC sidecar, embedded in the tags) plus one plain-text lyric.
"""
import os, subprocess, sys, tempfile, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1]
SR = 44100
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

# artist, album, year, genre, wave, ext, colour, [(title, seconds, root_midi_note)]
ALBUMS = [
    ("Test Artist One", "Sine Sunrise", 2019, "Ambient", "sine", "mp3", (230, 140, 40), [
        ("Dawn Tone", 90, 57), ("Morning Arpeggio", 75, 60), ("Noon Drift", 100, 62), ("Slow Light", 120, 55)]),
    ("Test Artist One", "Square Dusk", 2021, "Chiptune", "square", "flac", (120, 60, 170), [
        ("Pixel Evening", 80, 64), ("Eight Bit Sunset", 65, 67), ("Carrier Wave", 110, 59), ("Last Cartridge", 95, 52)]),
    ("Test Artist Two", "Triangle Night", 2023, "Electronic", "triangle", "mp3", (30, 70, 150), [
        ("Midnight Ramp", 70, 53), ("Starfield", 105, 65), ("Quiet Interval", 60, 58), ("Opus Lullaby", 85, 61)]),
]
OPUS = ("Test Artist Two", "Triangle Night", "Opus Lullaby")  # the one Opus track
PENTA = [0, 2, 4, 7, 9, 12, 9, 7]  # major pentatonic walk; the pattern is rotated per track


def synth(kind, root, seconds, seed):
    n = int(SR * seconds)
    t = np.arange(n) / SR
    step = 0.4 + 0.05 * (seed % 5)          # note length differs per track
    idx = (t / step).astype(int)
    pat = np.roll(PENTA, seed)
    midi = root + np.array(pat)[idx % len(pat)] + 12 * ((idx // 32) % 2)
    f = 440.0 * 2 ** ((midi - 69) / 12)
    phase = 2 * np.pi * np.cumsum(f) / SR
    if kind == "sine":
        w = np.sin(phase)
    elif kind == "square":
        w = 0.6 * np.sign(np.sin(phase))
    else:
        w = 2 / np.pi * np.arcsin(np.sin(phase))
    local = (t % step) / step
    env = np.minimum(1, local * 40) * (1 - 0.6 * local)  # per-note attack/decay
    fade = np.minimum(1, np.minimum(t, seconds - t) / 1.0)
    w = w * env * fade * 0.5
    return (np.stack([w, w * 0.9], 1) * 32767).astype("<i2")


def lrc(seconds, title):
    lines = [f"[ti:{title}]"]
    for i, ts in enumerate(range(0, seconds - 4, 4)):
        lines.append(f"[{ts // 60:02d}:{ts % 60:02d}.00]Test lyric line {i + 1} of {title}")
    return "\n".join(lines) + "\n"


def inject_uslt(path, text):
    """ffmpeg writes MP3 lyrics as a TXXX frame, which players ignore: add a real USLT frame to the ID3v2.3 tag."""
    b = open(path, "rb").read()
    assert b[:3] == b"ID3" and b[3] == 3, "expected an ID3v2.3 tag"
    old = (b[6] << 21) | (b[7] << 14) | (b[8] << 7) | b[9]
    body = b"\x01eng" + b"\xff\xfe\x00\x00" + b"\xff\xfe" + text.encode("utf-16-le")
    frame = b"USLT" + len(body).to_bytes(4, "big") + b"\x00\x00" + body
    n = old + len(frame)
    hdr = b[:6] + bytes([(n >> 21) & 127, (n >> 14) & 127, (n >> 7) & 127, n & 127])
    open(path, "wb").write(hdr + frame + b[10:])


def cover(path, artist, album, colour):
    im = Image.new("RGB", (600, 600), colour)
    d = ImageDraw.Draw(im)
    for i in range(0, 600, 40):
        d.line([(i, 0), (600, 600 - i)], fill=tuple(min(255, c + 40) for c in colour), width=6)
    f1, f2 = ImageFont.truetype(FONT, 46), ImageFont.truetype(FONT, 28)
    d.rectangle([0, 380, 600, 600], fill=(0, 0, 0))
    d.text((24, 400), album, font=f1, fill="white")
    d.text((24, 470), artist, font=f2, fill="yellow")
    im.save(path, "JPEG", quality=90)


def main():
    tmp = tempfile.mkdtemp()
    seed = 0
    for artist, album, year, genre, kind, ext, colour, tracks in ALBUMS:
        adir = os.path.join(OUT, artist, album)
        os.makedirs(adir, exist_ok=True)
        art = os.path.join(tmp, album + ".jpg")
        cover(art, artist, album, colour)
        for no, (title, secs, root) in enumerate(tracks, 1):
            seed += 1
            opus = (artist, album, title) == OPUS
            e = "opus" if opus else ext
            dest = os.path.join(adir, f"{no:02d} - {title}.{e}")
            # synced lyrics: sidecar on Dawn Tone, embedded on Morning Arpeggio (MP3) and Pixel Evening (FLAC);
            # plain (unsynced) embedded on Midnight Ramp.
            embedded = None
            if title in ("Morning Arpeggio", "Pixel Evening"):
                embedded = lrc(secs, title)
            elif title == "Midnight Ramp":
                embedded = "\n".join(f"Plain lyric line {i} of {title}" for i in range(1, 7)) + "\n"
            if title == "Dawn Tone" and not os.path.exists(dest[:-4] + ".lrc"):
                open(dest[:-4] + ".lrc", "w").write(lrc(secs, title))
            if os.path.exists(dest):
                continue
            wav = os.path.join(tmp, "t.wav")
            with wave.open(wav, "wb") as w:
                w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
                w.writeframes(synth(kind, root, secs, seed).tobytes())
            cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", wav]
            if e in ("mp3", "flac"):
                cmd += ["-i", art, "-map", "0:a", "-map", "1:v", "-c:v", "mjpeg", "-disposition:v", "attached_pic",
                        "-metadata:s:v", "title=Album cover", "-metadata:s:v", "comment=Cover (front)"]
            cmd += {"mp3": ["-c:a", "libmp3lame", "-b:a", "192k", "-id3v2_version", "3"],
                    "flac": ["-c:a", "flac"], "opus": ["-c:a", "libopus", "-b:a", "96k"]}[e]
            md = dict(title=title, artist=artist, album_artist=artist, album=album, track=f"{no}/{len(tracks)}",
                      date=str(year), genre=genre)
            if embedded and e != "mp3":
                md["LYRICS"] = embedded
            for k, v in md.items():
                cmd += ["-metadata", f"{k}={v}"]
            subprocess.run(cmd + [dest + ".part." + e], check=True)
            if embedded and e == "mp3":
                inject_uslt(dest + ".part." + e, embedded)
            os.rename(dest + ".part." + e, dest)
        if album == "Triangle Night":   # Opus can't carry cover art via ffmpeg: folder image
            folder_img = os.path.join(adir, "cover.jpg")
            if not os.path.exists(folder_img):
                cover(folder_img, artist, album, colour)


main()
