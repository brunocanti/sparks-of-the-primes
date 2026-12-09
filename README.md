# Sparks of the Primes

A series of short films about the prime numbers, one for each musical key. No narration: the music carries each
film, and short captions say what you are seeing. Every claim on screen is meant to be mathematically true.

*music and film: Bruno Cavalcanti with Claude*

## The films

| Key | Film | About | Watch |
|---|---|---|---|
| A♭ minor | [Fantasia No. 1](keys/a-flat-minor) | overtones, the Pythagorean comma, the zeros of ζ, the Riemann Hypothesis; after Beethoven's Op. 110 and Op. 111 | [v1.0 release](https://github.com/brunocanti/sparks-of-the-primes/releases/tag/a-flat-minor-v1.0) |
| C♯ minor | [Fantasia No. 2](keys/c-sharp-minor) | the wheel of the small primes, twins at every meeting, the silences of ζ, a drum whose rim carries the primes; after Bach, Chopin, Beethoven and Debussy | [v1.0 release](https://github.com/brunocanti/sparks-of-the-primes/releases/tag/c-sharp-minor-v1.0) |

Bach's Well-Tempered Clavier walks through all 24 major and minor keys. This project hopes to follow the same road:
a film in every key, each with its own question about the primes.

## Make a film in your key

Every key is open to anyone. Pick one below, [claim it](../../issues/new?template=claim-a-key.md), copy
`keys/_template/`, and make the primes sing in it. The [how-to is in CONTRIBUTING](CONTRIBUTING.md#make-a-film-in-a-key).

| Major | Status | Minor | Status |
| --- | --- | --- | --- |
| C | in progress | A | open |
| G | open | E | open |
| D | open | B | open |
| A | open | F♯ | open |
| E | open | C♯ | **[done](keys/c-sharp-minor)** |
| B | open | G♯ / A♭ | **[done](keys/a-flat-minor)** |
| F♯ / G♭ | open | E♭ / D♯ | open |
| D♭ | open | B♭ | open |
| A♭ | open | F | open |
| E♭ | open | C | open |
| B♭ | open | G | open |
| F | open | D | open |

Each row pairs a major key with its relative minor. G♯ minor and A♭ minor are the same key, spelled two ways.

### Working with Claude

The repo comes with [Claude Code skills](.claude/skills/) and a [`CLAUDE.md`](CLAUDE.md): open the folder in
Claude Code and it knows the layout, the rules (true math, rhythm always, one render at a time) and the tools:
hear an idea on the piano, score a melody against ~1,200 real ones, search for canons and mirrors, check every
caption.

## An open musical experiment

This is a collaboration between a person and an AI, shared so others can enjoy it, question it and make it better.
The code that writes every note and draws every frame is here, so anything you hear or see can be changed.

**Help us get it right.** If a caption says something false, a note sounds wrong, or a picture misleads, please
[open an issue](../../issues/new) with the film, the time in it, and what should change. Math corrections matter
most. See [CONTRIBUTING.md](CONTRIBUTING.md). Ideas for what a key should be about are welcome too.

## How the repository is laid out

```
keys/<key>/     one film: its score, scenes, data and render script (each film is built from its own folder)
keys/_template/ the starting point for a new key
.claude/skills/ skills for working on the films with Claude Code
piano/          the sampled grand piano, shared by every film (downloaded by fetch_piano.sh, not in git)
.venv/          the Python environment, shared by every film (not in git)
```

Inside a film folder:

- `soundtrack.py` composes the score on a seconds timeline, plays it on the sampled piano (`sampler.py`), adds sine
  layers, and writes `soundtrack.wav` plus `data/cues.json`, the onset times the pictures follow.
- `scenes.py` holds the Manim scenes. Every frame is a pure function of time, so scenes render in parallel chunks.
- `render.sh` runs everything and muxes the film into `out/`.

## Build (macOS)

Once, at the repository root:

```bash
brew install ffmpeg cairo pango pkg-config
brew install --cask font-linux-libertine
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./fetch_piano.sh
```

Then build a film from its folder, as its own README says.

## Credits

- Piano: [Salamander Grand Piano](https://github.com/sfzinstruments/SalamanderGrandPiano) by Alexander Holm,
  CC BY 3.0.
- Animation: [Manim Community](https://www.manim.community/).

## Special thanks

- **Ludwig van Beethoven**, for the late sonatas.
- **Johann Sebastian Bach**, whose Well-Tempered Clavier walks through all 24 keys, the road this project hopes to follow.
- **Jacob Collier**, for hearing the notes that live between the piano's keys.
- **Grant Sanderson (3Blue1Brown)**, for showing that mathematics can be watched.

## License

Code: [MIT](LICENSE). The films and their music: [CC BY 4.0](LICENSE-film.md). Share and remix them, with credit.
