#!/usr/bin/env bash
# Generate the Stash test clips into $1: six short videos (5 MP4 H.264/AAC, 1 MKV), each with a large label and a
# running timestamp. Only files that are missing are made.
set -euo pipefail
OUT=${1:?usage: stash-clips.sh DIR}
mkdir -p "$OUT"
FONT=$(fc-match -f '%{file}' 'DejaVu Sans Mono:bold' 2>/dev/null || true)
[ -f "$FONT" ] || FONT=/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf
[ -f "$FONT" ] || { echo "no usable font for drawtext (install fonts-dejavu-core)" >&2; exit 1; }
FF=(ffmpeg -hide_banner -loglevel error -y)
# n WxH seconds hz ext
specs=("1 1280x720 20 330 mp4" "2 1280x720 25 392 mp4" "3 854x480 30 440 mp4" "4 1920x1080 20 523 mp4" "5 720x1280 20 587 mp4" "6 1280x720 25 659 mkv")
for s in "${specs[@]}"; do
  read -r n size secs hz ext <<<"$s"
  f="$OUT/Stash Test Clip $n.$ext"
  [ -e "$f" ] && continue
  w=${size%x*}; fs=$((w / 12)); ts=$((w / 6))
  vf="drawbox=x=0:y=0:w=iw:h=ih*0.45:color=black@0.7:t=fill,drawtext=fontfile=$FONT:text='Stash Test Clip $n':fontsize=$fs:fontcolor=white:x=(w-text_w)/2:y=h*0.06,drawtext=fontfile=$FONT:text='%{pts\:hms}':fontsize=$ts:fontcolor=yellow:x=(w-text_w)/2:y=h*0.2,format=yuv420p"
  "${FF[@]}" -f lavfi -i "testsrc2=size=$size:rate=25:duration=$secs,$vf" -f lavfi -i "sine=frequency=$hz:sample_rate=48000:duration=$secs" \
    -c:v libx264 -preset veryfast -b:v 2M -g 50 -c:a aac -b:a 128k -ac 2 -metadata title="Stash Test Clip $n" \
    -movflags +faststart "$f.part.$ext" 2>&1 || { rm -f "$f.part.$ext"; exit 1; }
  mv "$f.part.$ext" "$f"
done
