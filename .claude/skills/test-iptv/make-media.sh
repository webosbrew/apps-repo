#!/usr/bin/env bash
# Generate the synthetic IPTV media into $1: src/ (loop sources for the live writers), www/hls/*, www/ts, www/logos.
# Only what is missing is made. Every clip has a large burned-in label and a running timestamp, so moving vs frozen
# video and the channel on screen are obvious in a screenshot.
set -euo pipefail
DIR=${1:?usage: make-media.sh DATA_DIR}
SRC=$DIR/src WWW=$DIR/www
mkdir -p "$SRC" "$WWW"/{hls,ts,logos}

FONT=$(fc-match -f '%{file}' 'DejaVu Sans Mono:bold' 2>/dev/null || true)
[ -f "$FONT" ] || FONT=/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf
[ -f "$FONT" ] || { echo "no usable font for drawtext (install fonts-dejavu-core)" >&2; exit 1; }

# video LABEL SECONDS WIDTHxHEIGHT RATE -> lavfi video source with the label and a running timestamp (sizes scale with height)
video() {
  local h=${3#*x} s
  s=$((h / 1080)); [ "$s" -ge 1 ] || s=0
  echo "testsrc2=size=$3:rate=$4:duration=$2,drawbox=x=0:y=0:w=iw:h=ih*0.28:color=black@0.7:t=fill,\
drawtext=fontfile=$FONT:text='$1':fontsize=h*0.065:fontcolor=white:x=w*0.02:y=h*0.03,\
drawtext=fontfile=$FONT:text='%{pts\:hms}':fontsize=h*0.15:fontcolor=yellow:x=w*0.02:y=h*0.11,format=yuv420p"
}
tone() { echo "sine=frequency=$1:sample_rate=48000:duration=$2"; }

# WebVTT-able SRT with a cue every 5 s: srt SECONDS FILE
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
HLS=(-f hls -hls_time 6 -hls_playlist_type vod -hls_flags independent_segments)

# Live loop sources: 60 s (a multiple of the 6 s segment), keyframe every 2 s, so the writers can stream-copy.
f=$SRC/news.mp4
if [ ! -e "$f" ]; then
  "${FF[@]}" -f lavfi -i "$(video 'Test News - LIVE 1080p25 H.264' 60 1920x1080 25)" -f lavfi -i "$(tone 440 60)" \
    -c:v libx264 -profile:v high -preset veryfast -b:v 4M -maxrate 4.5M -bufsize 8M -g 50 -keyint_min 50 -sc_threshold 0 \
    -c:a aac -b:a 128k -ac 2 -ar 48000 -shortest "$f.part.mp4"
  mv "$f.part.mp4" "$f"
fi
f=$SRC/sport.mp4
if [ ! -e "$f" ]; then
  "${FF[@]}" -f lavfi -i "$(video 'Test Sport - LIVE 720p50 H.264' 60 1280x720 50)" -f lavfi -i "$(tone 660 60)" \
    -c:v libx264 -profile:v high -preset veryfast -b:v 3M -maxrate 3.5M -bufsize 6M -g 100 -keyint_min 100 -sc_threshold 0 \
    -c:a aac -b:a 128k -ac 2 -ar 48000 -shortest "$f.part.mp4"
  mv "$f.part.mp4" "$f"
fi

# Test Movies: VOD HLS, 1080p24, audio renditions eng 440 Hz / jpn 880 Hz, WebVTT subtitle rendition eng.
d=$WWW/hls/movies
if [ ! -e "$d/master.m3u8" ]; then
  rm -rf "$d"; mkdir -p "$d"; tmp=$(mktemp -d); srt 90 "$tmp/en.srt"
  "${FF[@]}" -f lavfi -i "$(video 'Test Movies - VOD 1080p24 H.264' 90 1920x1080 24)" \
    -f lavfi -i "$(tone 440 90)" -f lavfi -i "$(tone 880 90)" -i "$tmp/en.srt" \
    -map 0:v -map 1:a -map 2:a -map 3:s \
    -c:v libx264 -profile:v high -preset veryfast -b:v 4M -maxrate 4.5M -bufsize 8M -g 48 -keyint_min 48 -sc_threshold 0 \
    -c:a aac -b:a 128k -ac 2 -c:s webvtt "${HLS[@]}" \
    -hls_segment_filename "$d/%v_%03d.ts" -master_pl_name ffmpeg-master.m3u8 \
    -var_stream_map 'v:0,agroup:aud,s:0,sgroup:subs,name:video a:0,agroup:aud,language:eng,name:eng a:1,agroup:aud,language:jpn,name:jpn' \
    "$d/%v.m3u8"
  # ffmpeg's own master has generic NAMEs, no subtitle language and a codec string with the audio on the video line:
  # write the master by hand around the playlists it made.
  rm -f "$d/ffmpeg-master.m3u8"; vtt=$(cd "$d" && ls *_vtt.m3u8)
  cat >"$d/master.m3u8" <<M3U
#EXTM3U
#EXT-X-VERSION:4
#EXT-X-MEDIA:TYPE=AUDIO,GROUP-ID="aud",NAME="English 440Hz",LANGUAGE="eng",DEFAULT=YES,AUTOSELECT=YES,CHANNELS="2",URI="eng.m3u8"
#EXT-X-MEDIA:TYPE=AUDIO,GROUP-ID="aud",NAME="Japanese 880Hz",LANGUAGE="jpn",DEFAULT=NO,AUTOSELECT=YES,CHANNELS="2",URI="jpn.m3u8"
#EXT-X-MEDIA:TYPE=SUBTITLES,GROUP-ID="subs",NAME="English",LANGUAGE="eng",DEFAULT=NO,AUTOSELECT=YES,FORCED=NO,URI="$vtt"
#EXT-X-STREAM-INF:BANDWIDTH=4700000,RESOLUTION=1920x1080,FRAME-RATE=24.000,CODECS="avc1.640028,mp4a.40.2",AUDIO="aud",SUBTITLES="subs"
video.m3u8
M3U
  rm -rf "$tmp"
fi

# Test HEVC: VOD HLS with fMP4 segments, HEVC Main 1080p24 + AAC.
d=$WWW/hls/hevc
if [ ! -e "$d/master.m3u8" ]; then
  rm -rf "$d"; mkdir -p "$d"
  "${FF[@]}" -f lavfi -i "$(video 'Test HEVC - VOD 1080p24 HEVC Main' 60 1920x1080 24)" -f lavfi -i "$(tone 440 60)" \
    -c:v libx265 -profile:v main -preset veryfast -b:v 4M -maxrate 4.5M -bufsize 8M -tag:v hvc1 \
    -x265-params keyint=48:min-keyint=48:scenecut=0:log-level=error \
    -c:a aac -b:a 128k -ac 2 "${HLS[@]}" -hls_segment_type fmp4 -hls_fmp4_init_filename init.mp4 \
    -hls_segment_filename "$d/seg_%03d.m4s" "$d/index.m3u8"
  # Master playlist with the codecs a player needs to decide before fetching segments.
  printf '#EXTM3U\n#EXT-X-VERSION:7\n#EXT-X-STREAM-INF:BANDWIDTH=4500000,RESOLUTION=1920x1080,FRAME-RATE=24.000,CODECS="hvc1.1.6.L120.90,mp4a.40.2"\nindex.m3u8\n' >"$d/master.m3u8"
fi

# Test TS: progressive MPEG-TS, H.264 + AC3 5.1, 120 s.
f=$WWW/ts/test.ts
if [ ! -e "$f" ]; then
  "${FF[@]}" -f lavfi -i "$(video 'Test TS - progressive TS H.264 + AC3 5.1' 120 1920x1080 25)" -f lavfi -i "$(tone 440 120)" \
    -c:v libx264 -profile:v high -preset veryfast -b:v 4M -maxrate 4.5M -bufsize 8M -g 50 \
    -af 'pan=5.1|FL=c0|FR=c0|FC=c0|LFE=c0|BL=c0|BR=c0' -c:a ac3 -b:a 384k -f mpegts "$f.part"
  mv "$f.part" "$f"
fi

# Channel logos, 256x256 PNG.
for pair in news:NEWS:0x1565c0 sport:SPORT:0x2e7d32 movies:MOVIES:0x6a1b9a hevc:HEVC:0xc62828 ts:TS:0xef6c00 broken:BROKEN:0x455a64; do
  IFS=: read -r id text col <<<"$pair"
  [ -e "$WWW/logos/$id.png" ] || "${FF[@]}" -f lavfi -i "color=c=$col:s=256x256,drawbox=x=8:y=8:w=240:h=240:color=white:t=6,drawtext=fontfile=$FONT:text='$text':fontsize=$((200 / (${#text} > 4 ? ${#text} - 1 : 3))):fontcolor=white:x=(w-text_w)/2:y=(h-text_h)/2" \
    -frames:v 1 "$WWW/logos/$id.png"
done
