# The Music of the Primes, in A♭ minor

A short film (8:50, 1080p) about the prime numbers, the zeros of Riemann's ζ, and Beethoven's last piano sonatas.
There is no narration: the music carries it, and short captions say what you are seeing.

*music and film: Bruno Cavalcanti with Claude*

## What it is about

A string halved sings an octave higher; whole numbers don't behave like that. From there the film walks through
overtones, Euler's map of ×3 and ×5, the gap between twelve pure fifths and seven octaves (3¹² ≠ 2¹⁹, 23.46 cents),
the repeated A of Beethoven's Op. 110 Recitativo, the zeros of ζ on the critical line, and the explicit formula, where
one wave per zero adds up to the staircase of the primes. It ends with the 2026 Lean proof of the Riemann Hypothesis.

Every claim on screen is meant to be mathematically true. Where the music takes a liberty (the number of repeated A's,
the re-struck tied note) the film says so.

## Sections

| Time | Section |
|---|---|
| 0:00 | Prelude |
| 0:25 | Theme |
| 0:52 | Da capo |
| 1:37 | Circle of fifths |
| 1:57 | The gap |
| 2:23 | Recitativo, after Op. 110 |
| 3:03 | The zeros |
| 3:32 | Arioso, after Op. 110 |
| 4:24 | Arioso, ermattet |
| 5:18 | Variations on the sieve, after Op. 111 |
| 6:23 | Fugue, inverted |
| 7:25 | Fugue, the right way up |
| 8:16 | Coda, after Op. 111 |

## How it is made

- `soundtrack.py` composes the score on a seconds timeline, plays it on a sampled grand piano (`sampler.py`), adds
  sine layers (the comma's beating, the hum of 512 zeros, bells) and writes `soundtrack.wav` plus `data/cues.json`,
  the onset times the pictures follow.
- `holds.py` and `timewarp.py` give each caption enough reading time: the tempo eases a little, picture and sound
  together.
- `scenes.py` holds the Manim scenes. Every frame is a pure function of time, so scenes render in parallel chunks.
- `render.sh` runs everything and muxes the film into `out/`.
- `data/zeros.json` has the first 600 nontrivial zeros of ζ (`get_zeros.py` recomputes them with mpmath).

## Build (macOS)

```bash
brew install ffmpeg cairo pango pkg-config
brew install --cask font-linux-libertine
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./fetch_piano.sh
export LONG=1
.venv/bin/python soundtrack.py && .venv/bin/python holds.py && .venv/bin/python soundtrack.py
./render.sh
```

`./render.sh preview` renders a fast low-resolution cut.

## Credits

- Piano: [Salamander Grand Piano](https://github.com/sfzinstruments/SalamanderGrandPiano) by Alexander Holm,
  CC BY 3.0.
- Animation: [Manim Community](https://www.manim.community/).
- Zeros of ζ: computed with [mpmath](https://mpmath.org/).
