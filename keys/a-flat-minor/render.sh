#!/usr/bin/env bash
# 1) soundtrack  2) every scene cut in CHUNK-second pieces, rendered in parallel on all cores
# 3) concat + mux.  Usage: ./render.sh [preview]     (env: CHUNK=4 JOBS=<cores>)
set -e
cd "$(dirname "$0")"
[ -f ../../.venv/bin/activate ] && source ../../.venv/bin/activate
Q=-qh; export PREVIEW=0; [ "$1" = "preview" ] && { Q=-ql; PREVIEW=1; }
CHUNK=${CHUNK:-4}
JOBS=${JOBS:-$(sysctl -n hw.ncpu 2>/dev/null || nproc)}

python3 holds.py > /dev/null
python3 soundtrack.py
ffmpeg -y -loglevel error -i soundtrack.wav -af "acompressor=threshold=-24dB:ratio=1.6:attack=30:release=600,loudnorm=I=-16:TP=-1.5:LRA=18" -ar 44100 soundtrack_mastered.wav

# real scene durations (fermatas included) come from the soundtrack's cues, in film order
rm -rf chunks; mkdir -p chunks out logs
JOBLIST=chunks/jobs.txt
python3 - "$CHUNK" > $JOBLIST <<'PY'
import json, sys
c = float(sys.argv[1]); R = json.load(open('data/cues.json'))['scene_real']
for S in json.load(open('data/cues.json'))['order']:
    D, o = R[S], 0.0
    while o < D - 1e-6:
        print(S, int(o), round(min(c, D - o), 3)); o += c
PY
# heaviest scenes first so the slow pieces don't finish last
sort -k1,1 -s $JOBLIST | awk '{w=($1=="S5"||$1=="S6")?0:1; print w, $0}' | sort -n -s -k1,1 | cut -d' ' -f2- > chunks/order.txt
echo "$(wc -l < $JOBLIST | tr -d ' ') chunks on $JOBS cores"

render_one() {
  S=$1; O=$2; D=$3; N=$(printf '%s_%03d' "$S" "$O")
  if CHUNK_OFF=$O CHUNK_DUR=$D manim $Q --media_dir "chunks/media_$N" -o "$N" scenes.py "$S" > "logs/$N.txt" 2>&1; then
    cp "$(ls chunks/media_$N/videos/scenes/*/$N.mp4)" "chunks/$N.mp4" && echo "ok $N"
  else
    echo "FAILED $N (see logs/$N.txt)"; return 1
  fi
}
export -f render_one; export Q
xargs -P "$JOBS" -L 1 bash -c 'render_one "$@"' _ < chunks/order.txt

# the opening (opening.py): OPEN seconds of title on the string's harmonics before the Prelude
OPEN=8
python3 opening.py
manim $Q --media_dir chunks/media_S0 -o S0 opening.py S0 > logs/S0.txt 2>&1
cp "$(ls chunks/media_S0/videos/opening/*/S0.mp4)" chunks/S0.mp4

echo "file '../chunks/S0.mp4'" > out/list.txt
while read -r S O D; do echo "file '../chunks/$(printf '%s_%03d' "$S" "$O").mp4'" >> out/list.txt; done < $JOBLIST
ffmpeg -y -loglevel error -f concat -safe 0 -i out/list.txt -c copy out/video_noaudio.mp4
ffmpeg -y -loglevel error -i out/video_noaudio.mp4 -i soundtrack_mastered.wav -i out/opening.wav \
  -filter_complex "[1:a]adelay=${OPEN}000|${OPEN}000[s];[2:a][s]amix=inputs=2:normalize=0:duration=longest[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 256k -shortest out/The_Music_of_the_Primes.tmp.mp4
OUT=out/The_Music_of_the_Primes$([ "$LONG" = 1 ] && echo _long || true).mp4
mv out/The_Music_of_the_Primes.tmp.mp4 $OUT
echo done: $OUT
