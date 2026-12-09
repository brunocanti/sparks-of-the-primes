# Sparks of the Primes: Fantasia No. 2 in C♯ minor

A short film (7:57, drawn at 720p and scaled to 4K, English subtitles) about the wheel of the small primes, the
twins that sit beside each meeting, the silences of Riemann's ζ, and a drum whose rim carries the primes.
There is no narration: the music carries it, and short captions say what you are seeing.

*music and film: Bruno Cavalcanti with Claude*

**Watch it:** the film and its subtitles are in the [v1.0 release](https://github.com/brunocanti/sparks-of-the-primes/releases/tag/c-sharp-minor-v1.0); on YouTube soon, on the Sparks of the
Primes channel.

## What it is about

Every prime keeps its own time. Drummers 2, 3, 5, 7, 11, 13 join one by one; where they all meet (6, 30, 210, 2,310,
30,030) the numbers look the same both ways, and only a few steps get through, sometimes a pair of twins. Getting
through is not being prime: 209 = 11 × 19, and 30,031 = 59 × 509.

Then all the primes at once: the hand of ζ(½ + it). Where it finds the center the music falls silent, and each
silence adds one wave; a hundred of them build the staircase of the primes. Take x away and a wobble is left; bent
into a ring it becomes a drum whose notes keep apart, as the silences do. The film ends with a fugue in the mirror
(θ(1/x) = √x · θ(x), ξ(s) = ξ(1 − s)) and every silence on the line ½.

On screen, each claim is proved, checked or open, and says which. The Riemann Hypothesis was proved in November 2026
(Levent Alpöge with Claude, checked in Lean). That the zeros keep apart like the notes of a random drum is
Montgomery's conjecture: checked by computer (Odlyzko), not proved. The drum bent from the wobble is our
construction, not a theorem.

**Help us get it right.** If a caption says something false, a note sounds wrong, or a picture misleads, please
[open an issue](https://github.com/brunocanti/sparks-of-the-primes/issues/new) with the time in the film and what
should change. See [CONTRIBUTING.md](../../CONTRIBUTING.md).

## Sections

| Time | Section |
|---|---|
| 0:00 | Opening |
| 0:32 | Prelude |
| 0:45 | Passacaglia on the wheel, after Bach |
| 1:26 | Passacaglia: the rain, texture after Chopin, Op. 25 No. 1 |
| 2:31 | Interlude: 59 × 509, texture after Beethoven, Op. 27 No. 2 |
| 3:13 | Nocturne: the silences |
| 4:50 | Toccata: the moon drum, after Bach |
| 5:30 | Fugue in the mirror, after Bach |

## How it is made

- `film.py` is the whole film: one playhead walks the numbers, every frame is a pure function of time, and the
  numbers on screen are checked by `assert`s before anything is drawn. It writes the score, plays it on the sampled
  grand piano (`sampler.py`) and recorded percussion (`perc.py`), and muxes the film into `out/`.
- `fugue.py` writes the closing fugue and its mirror.
- `moon_drum.py` computes the notes of the round drum and of the drum whose rim carries the primes' wobble
  (`data/moon_drum.npz`).
- `make_srt.py` reads the captions off the frames and writes the English subtitles.
- `data/` also holds the values of ζ along the critical line that the hand follows.

## Build

Set up the repository once (see the [main README](../../README.md#build-macos)). The drums are
VSCO 2 Community Edition percussion by Versilian Studios (CC0): put the files listed in
`samples/vsco2-perc/_list.txt` under `samples/vsco2-perc/`. Then, from this folder:

```bash
../../.venv/bin/python film.py --audio          # sound only
../../.venv/bin/python film.py --4k --jobs 8     # the film, into out/
../../.venv/bin/python make_srt.py               # the subtitles
```

## Credits

- Piano: [Salamander Grand Piano](https://github.com/sfzinstruments/SalamanderGrandPiano) by Alexander Holm,
  CC BY 3.0.
- Timpani, bass drum and gong: VSCO 2 Community Edition by Versilian Studios, CC0.
- Textures after Bach, Beethoven (Op. 27 No. 2), Chopin (Op. 25 No. 1) and Debussy: public domain.
- ζ and its zeros: computed with [mpmath](https://mpmath.org/).

## License

Code: [MIT](../../LICENSE). The film and its music: [CC BY 4.0](../../LICENSE-film.md). Share and remix them, with credit.
