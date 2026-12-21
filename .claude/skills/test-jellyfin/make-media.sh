#!/usr/bin/env bash
# Generate the synthetic test clips into $1/movies. Only files that are missing are made.
# Each clip has a large burned-in running timestamp, so moving vs frozen video is obvious.
set -euo pipefail
OUT=${1:?usage: make-media.sh MEDIA_DIR}/movies
mkdir -p "$OUT"

FONT=$(fc-match -f '%{file}' 'DejaVu Sans Mono:bold' 2>/dev/null || true)
[ -f "$FONT" ] || FONT=/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf
[ -f "$FONT" ] || { echo "no usable font for drawtext (install fonts-dejavu-core)" >&2; exit 1; }

# video LABEL SECONDS -> lavfi video source with the title and a running timestamp
video() {
  echo "testsrc2=size=1920x1080:rate=24:duration=$2,drawbox=x=0:y=0:w=iw:h=300:color=black@0.7:t=fill,\
drawtext=fontfile=$FONT:text='$1':fontsize=70:fontcolor=white:x=40:y=30,\
drawtext=fontfile=$FONT:text='%{pts\:hms}':fontsize=160:fontcolor=yellow:x=40:y=120,format=yuv420p"
}
tone() { echo "sine=frequency=$1:sample_rate=48000:duration=$2"; }

# SRT with a cue every 5 s: srt SECONDS FILE
srt() {
  local n=1 t ts te
  for ((t = 5; t < $1; t += 5)); do
    ts=$(printf '%02d:%02d:%02d,000' $((t / 3600)) $((t % 3600 / 60)) $((t % 60)))
    te=$(printf '%02d:%02d:%02d,000' $(((t + 3) / 3600)) $(((t + 3) % 3600 / 60)) $(((t + 3) % 60)))
    printf '%d\n%s --> %s\nSubtitle %d at %d s\n\n' "$n" "$ts" "$te" "$n" "$t"
    n=$((n + 1))
  done >"$2"
}

FF=(ffmpeg -hide_banner -loglevel error -y)
X264=(-c:v libx264 -profile:v high -preset veryfast -b:v 4M -maxrate 4.5M -bufsize 8M -g 48)

f="$OUT/Test Movie AVC (2020).mkv"
if [ ! -e "$f" ]; then
  tmp=$(mktemp -d); srt 90 "$tmp/en.srt"
  "${FF[@]}" -f lavfi -i "$(video 'Test Movie AVC - 1080p24 H.264 High' 90)" \
    -f lavfi -i "$(tone 440 90)" -f lavfi -i "$(tone 880 90)" -i "$tmp/en.srt" \
    -map 0:v -map 1:a -map 2:a -map 3:s "${X264[@]}" -c:a aac -b:a 128k -ac 2 -c:s srt \
    -metadata:s:a:0 language=eng -metadata:s:a:0 title='English 440Hz' \
    -metadata:s:a:1 language=jpn -metadata:s:a:1 title='Japanese 880Hz' \
    -metadata:s:s:0 language=eng -metadata:s:s:0 title=English \
    -disposition:a:0 default -disposition:a:1 0 "$f.part.mkv"
  mv "$f.part.mkv" "$f"; rm -rf "$tmp"
fi

f="$OUT/Test Movie HEVC (2021).mp4"
if [ ! -e "$f" ]; then
  "${FF[@]}" -f lavfi -i "$(video 'Test Movie HEVC - 1080p24 HEVC Main' 60)" -f lavfi -i "$(tone 440 60)" \
    -c:v libx265 -profile:v main -preset veryfast -b:v 4M -maxrate 4.5M -bufsize 8M -tag:v hvc1 \
    -x265-params keyint=48:log-level=error -c:a aac -b:a 128k -ac 2 -metadata:s:a:0 language=eng \
    "$f.part.mp4"
  mv "$f.part.mp4" "$f"
fi

f="$OUT/Test Movie Surround (2022).mkv"
if [ ! -e "$f" ]; then
  "${FF[@]}" -f lavfi -i "$(video 'Test Movie Surround - H.264 + AC3 5.1' 60)" -f lavfi -i "$(tone 440 60)" \
    -map 0:v -map 1:a "${X264[@]}" -af 'pan=5.1|FL=c0|FR=c0|FC=c0|LFE=c0|BL=c0|BR=c0' \
    -c:a ac3 -b:a 384k -metadata:s:a:0 language=eng -metadata:s:a:0 title='English AC3 5.1' "$f.part.mkv"
  mv "$f.part.mkv" "$f"
fi
[ -e "$OUT/Test Movie Surround (2022).eng.srt" ] || srt 60 "$OUT/Test Movie Surround (2022).eng.srt"
