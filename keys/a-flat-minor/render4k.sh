#!/usr/bin/env bash
# The published film in 4K (3840x2160, 30 fps): the same scenes and the same mastered sound as render.sh,
# only the picture drawn again at four times the pixels. Run render.sh first (it makes the soundtrack, the cues
# and out/opening.wav); this one never touches them.   Usage: ./render4k.sh [S5 0 4]  (one chunk, to test)
set -e
cd "$(dirname "$0")"
[ -f ../../.venv/bin/activate ] && source ../../.venv/bin/activate
export PREVIEW=0 UHD=1
Q="-qh"                                   # scenes.py sets 3840x2160 at 30 fps when UHD=1
JOBS=${JOBS:-$(( $(sysctl -n hw.ncpu 2>/dev/null || nproc) / 2 ))}    # 4K frames take a lot of memory: half the cores
D=chunks_4k; mkdir -p $D logs
JOBLIST=chunks/jobs.txt; [ -f $JOBLIST ] || { echo "run render.sh first"; exit 1; }

render_one() {
  S=$1; O=$2; T=$3; N=$(printf '%s_%03d' "$S" "$O")
  [ -s "$D/$N.mp4" ] && { echo "have $N"; return 0; }                  # resumable
  if CHUNK_OFF=$O CHUNK_DUR=$T manim $Q --media_dir "$D/media_$N" -o "$N" scenes.py "$S" > "logs/4k_$N.txt" 2>&1; then
    cp "$(ls $D/media_$N/videos/scenes/*/$N.mp4)" "$D/$N.mp4" && rm -rf "$D/media_$N" && echo "ok $N"
  else
    echo "FAILED $N (see logs/4k_$N.txt)"; return 1
  fi
}
export -f render_one; export Q D

if [ -n "$1" ]; then render_one "$1" "$2" "$3"; exit; fi

awk '{w=($1=="S5"||$1=="S6")?0:1; print w, $0}' $JOBLIST | sort -n -s -k1,1 | cut -d' ' -f2- > $D/order.txt
echo "$(wc -l < $JOBLIST | tr -d ' ') chunks on $JOBS cores"
xargs -P "$JOBS" -L 1 bash -c 'render_one "$@"' _ < $D/order.txt

[ -s $D/S0.mp4 ] || { manim $Q --media_dir $D/media_S0 -o S0 opening.py S0 > logs/4k_S0.txt 2>&1
                      cp "$(ls $D/media_S0/videos/opening/*/S0.mp4)" $D/S0.mp4; }
echo "file 'S0.mp4'" > $D/list.txt
while read -r S O T; do echo "file '$(printf '%s_%03d' "$S" "$O").mp4'" >> $D/list.txt; done < $JOBLIST
ffmpeg -y -loglevel error -f concat -safe 0 -i $D/list.txt -c copy $D/video_noaudio.mp4
OPEN=8
ffmpeg -y -loglevel error -i $D/video_noaudio.mp4 -i soundtrack_mastered.wav -i out/opening.wav \
  -filter_complex "[1:a]adelay=${OPEN}000|${OPEN}000[s];[2:a][s]amix=inputs=2:normalize=0:duration=longest[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 256k -shortest out/The_Music_of_the_Primes_long_4k.mp4
echo done: out/The_Music_of_the_Primes_long_4k.mp4
