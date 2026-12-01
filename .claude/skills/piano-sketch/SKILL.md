---
name: piano-sketch
description: Turn a musical idea into sound in a minute on the series' sampled grand piano (Salamander). Use whenever a theme, chord, canon or rhythm should be heard before it is judged, or when someone asks "what does this sound like?". Writes wav + m4a.
---

# Piano sketch

Never judge a theme on paper. Hear it.

## Quick: notes in, sound out

From a key folder (`keys/<key>/`):

```bash
../../.venv/bin/python ../../.claude/skills/piano-sketch/sketch.py "C5:1 E5:1 G5:2" "C3:4" --bpm 72 --pedal --out sketches/out/idea
```

- Each quoted argument is one voice; voices start together.
- A note is `Name+octave:beats`, like `F#4:.5`. `r:1` is a rest.
- `~cents` retunes one note: `E5~-14:1` is a pure major third above C (just intonation).
- Output: `idea.wav` and `idea.m4a` (loudness-normalised AAC, small enough to send to a phone).

## Full control: write a sketch script

When the rhythm comes from math (prime gaps, delays) or there are many voices, write a script in
`keys/<key>/sketches/` like `keys/_template/sketches/sketch.py`:

```python
import sampler                                   # keys/<key>/sampler.py, the same in every key
ev  = [(start_s, dur_s, midi, velocity, cents)]  # cents is optional
ped = [(down_s, up_s)]                           # sustain pedal
x   = sampler.render_events(ev, ped, total_s)    # stereo float32, 44100 Hz
```

Then normalise and encode:

```bash
ffmpeg -y -i out/idea.wav -af loudnorm=I=-16:TP=-1.5:LRA=11 -c:a aac -b:a 192k out/idea.m4a
```

## Habits that make sketches useful

- **Rhythm first.** Write the durations down on purpose. Never leave every note the same length by default.
- Velocity 55–65 for a melody, 35–48 for accompaniment. Lower voices a little softer.
- Pedal per harmony, lifted a few hundredths of a second before the change, or the sound turns to mud.
- Put the raw idea and the shaped one side by side (`1_x.m4a`, `1b_x_shaped.m4a`) so the difference is heard.
- Score the line with the `good-melody` skill before sending it.
- When you send a sketch to someone who is not a musician, tell them what to listen for in plain words.
- The piano must be downloaded first: `./fetch_piano.sh` at the repo root.
