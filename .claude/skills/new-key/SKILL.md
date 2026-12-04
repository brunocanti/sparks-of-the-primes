---
name: new-key
description: Start a film of "Sparks of the Primes" (a new Fantasia) in a new musical key, from claiming the key to the first sound. Use when someone wants to make, claim or plan a film for a key, or asks how to start contributing a whole film.
---

# Start a new key

The series aims at all 24 major and minor keys, like Bach's Well-Tempered Clavier. Each key is one film with
its own question about the primes, and its own folder: `keys/<key>/`.

## 1. Claim the key

- Look at the key table in the root `README.md`. Pick an **open** key.
- Open an issue with the **"Claim a key"** template: the key, the prime-number idea, the music you want to lean
  on. This avoids two people making the same key.
- Folder names are lowercase, sharps and flats spelled out: `c-major`, `f-sharp-minor`, `b-flat-major`.

## 2. Make the folder

```bash
cp -R keys/_template keys/<key>
```

That gives:

- `README.md`: the film's page (fill it as the film takes shape);
- `PLAN.md`: the idea, the music, the shape, the rhythm, and the facts list;
- `sampler.py`: the shared piano, already pointing at the root `piano/`;
- `sketches/sketch.py`: a starter that plays a prime-number idea.

While the film is private, add `keys/<key>/` to `.gitignore` (as `keys/c-major/` is now). Remove the line when
you share it.

## 3. Fill PLAN.md before any code

Answer, in plain words:

- **The question.** One question about the primes a curious person can understand. Ideally one with a real
  answer (proved), or an honest open ending.
- **The music.** One or two pieces in this key by Bach, Beethoven or others in the public domain that the
  film leans on for texture and form.
- **The theme and its rhythm.** Where the melody comes from and how its rhythm is built. Rhythm is never left
  for later.
- **The shape.** Scenes in order, with roughly how long each is.
- **Facts.** Every claim the film will make, with its status (see `true-on-screen`).

## 4. First sound

```bash
cd keys/<key>
../../.venv/bin/python sketches/sketch.py
```

Then iterate with the skills:

- `piano-sketch` to hear ideas;
- `good-melody` to make lines sing;
- `counterpoint-search` for canons and mirrors;
- `true-on-screen` for every caption;
- `render-film` when scenes exist.

Copy `soundtrack.py`, `holds.py`, `scenes.py` and `render.sh` from `keys/a-flat-minor/` when you are ready for
pictures, and cut what you do not need.

## 5. Ship it

- Update the key table in the root `README.md` (in progress → done, with links).
- Upload the film to a GitHub Release named `v1.0-<key>`; the mp4 never goes in git.
- Credit line in the film and its README: the people who made it, with Claude if Claude helped.
