# Sparks of the Primes: Fantasia No. 1 in A♭ minor

A short film (9:02, 1080p, English subtitles) about the prime numbers, the zeros of Riemann's ζ, and Beethoven's last piano sonatas.
There is no narration: the music carries it, and short captions say what you are seeing.

*music and film: Bruno Cavalcanti with Claude*

**Watch it:** the film and its subtitles are in the [v1.0 release](https://github.com/brunocanti/sparks-of-the-primes/releases/tag/a-flat-minor-v1.0); on YouTube soon, on the Sparks of the Primes channel.

## An open musical experiment

This is a collaboration between a person and an AI, shared so others can enjoy it, question it and make it better.
The code that writes every note and draws every frame is here, so anything you hear or see can be changed.

**Help us get it right.** If a caption says something false, a note sounds wrong, or a picture misleads, please
[open an issue](https://github.com/brunocanti/sparks-of-the-primes/issues/new) with the time in the film and what should change. Math corrections matter most.
See [CONTRIBUTING.md](../../CONTRIBUTING.md).

**What comes next.** A♭ minor is the first. The plan is to make the music of the primes in every key, all 24 major
and minor, each one its own film.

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

## Build

Set up the repository once (see the [main README](../../README.md#build-macos)), then, from this folder:

```bash
export LONG=1
../../.venv/bin/python soundtrack.py && ../../.venv/bin/python holds.py && ../../.venv/bin/python soundtrack.py
./render.sh
```

`./render.sh preview` renders a fast low-resolution cut. The film lands in `out/`.

## Credits

- Piano: [Salamander Grand Piano](https://github.com/sfzinstruments/SalamanderGrandPiano) by Alexander Holm,
  CC BY 3.0.
- Animation: [Manim Community](https://www.manim.community/).
- Zeros of ζ: computed with [mpmath](https://mpmath.org/).

## Special thanks

- **Ludwig van Beethoven**, for the Recitativo and Arioso of Op. 110 and the Arietta of Op. 111.
- **Johann Sebastian Bach**, whose Well-Tempered Clavier walks through all 24 keys, the road this project hopes to follow.
- **Jacob Collier**, for hearing the notes that live between the piano's keys.
- **Grant Sanderson (3Blue1Brown)**, for showing that mathematics can be watched.

## License

Code: [MIT](../../LICENSE). The film and its music: [CC BY 4.0](../../LICENSE-film.md). Share and remix them, with credit.
