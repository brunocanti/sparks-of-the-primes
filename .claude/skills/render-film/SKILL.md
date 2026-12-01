---
name: render-film
description: Build one of the series' films end to end (soundtrack, reading-time holds, video chunks, final mp4) and check the result. Use when asked to render, preview, rebuild or debug a film in keys/<key>/, or before publishing one.
---

# Render a film

Every film is built from its own folder, `keys/<key>/`, with the shared `.venv` and `piano/` at the root.
`keys/a-flat-minor/` is the reference pipeline. A new key may simplify it, but keep the same shape.

## The pipeline

1. **`soundtrack.py`** composes the score on a seconds timeline, renders it on the sampled piano, and writes
   `soundtrack.wav`, `data/events.json` and `data/cues.json` (the onset of every scene, the order of scenes).
2. **`holds.py`** reads the captions in `scenes.py` and gives each one reading time (~14 characters a second
   + 0.5 s). Where a scene is too short, it bends the tempo slower around the caption, never a stop.
   It writes `data/holds.json`.
3. **`soundtrack.py` again** so the score follows the bent tempo.
4. **`render.sh`** masters the audio, renders the scenes with Manim in 4-second chunks in parallel (every
   frame is a pure function of time), concatenates them and muxes the film into `out/`.

```bash
cd keys/a-flat-minor
export LONG=1        # the A♭ minor film is published in its long version; build only that one
../../.venv/bin/python soundtrack.py && ../../.venv/bin/python holds.py && ../../.venv/bin/python soundtrack.py
./render.sh          # or ./render.sh preview for a fast low-resolution cut
```

## Rules

- **One render at a time.** Renders use every core. Never start a second one.
- **Never edit `scenes.py` (or the score) while a render runs.** The chunks read the file as they start;
  a half-edited file gives a film with two versions in it.
- Run in the background and wait for it to finish; a full render takes a long time.
- Always run Python with the root `.venv`.

## Checking the result

Before calling a film done:

- `ffprobe out/*.mp4`: duration, 1080p, audio present.
- Extract a frame at each caption and read it (`ffmpeg -ss <t> -i film.mp4 -frames:v 1 frame.png`):
  nothing overlaps, nothing cut off, every caption on screen long enough to read.
- Listen to the transitions between scenes; that is where seams show.
- Every claim on screen passes the `true-on-screen` skill.
- The finished film goes in a GitHub Release, never in git (`out/` is ignored).
