# How to help

Thank you for watching closely. Three kinds of help are the most useful.

## 1. Something on screen isn't true

Every caption and label is meant to be mathematically correct. If one isn't, open an issue with:

- the film (its key) and the time in it (for example `A♭ minor, 2:31`),
- the text as it appears,
- what is wrong, and a true version if you have one, with a source.

## 2. Something sounds wrong

A wrong note, a chord that doesn't fit, a passage that doesn't feel like Beethoven. Give the time and describe
what you hear. You don't need to be a musician: "this sounds off at 4:40" is a fine issue.

## 3. Something looks confusing

A picture that misleads, text that overlaps, a moment that goes by too fast to read.

## Changing the code

- Each film lives in `keys/<key>/`. Captions live in its `scenes.py`, in each scene's `CAPS` list (text, start, end).
- The score lives in its `soundtrack.py`; each `note(...)` call is one chord or note.
- Build from the film folder (see its README), and use `./render.sh preview` for a quick look.
- Open a pull request with a short note on what changed and why, and the time in the film it touches.

## Make a film in a key

The plan is a film in every major and minor key, and anyone can make one.

1. **Pick an open key** in the table in the [README](README.md#make-a-film-in-your-key).
2. **Claim it** with an issue from the ["Claim a key"](../../issues/new?template=claim-a-key.md) template: the key,
   the question about the primes, the music it leans on. One claim per key at a time; a claim with no activity
   for two months is open again.
3. **Copy the template** and make sound on day one:

   ```bash
   cp -R keys/_template keys/<key>          # e.g. keys/d-minor
   cd keys/<key> && ../../.venv/bin/python sketches/sketch.py
   ```

4. **Write `PLAN.md`** before the scenes: the question, the music, the theme **and its rhythm**, the shape, and
   the facts list (every claim, with its status: proved, checked up to N, or open).
5. **Build** from `keys/a-flat-minor/`: copy `soundtrack.py`, `holds.py`, `scenes.py` and `render.sh` and cut what
   you do not need.
6. **Open a pull request** early, even half done, so others can listen and help. The finished film goes in a
   GitHub Release (`v1.0-<key>`), never in git.

The rules every film keeps:

- every claim on screen is true, and says how sure it is;
- the rhythm is designed, not left for later;
- if it does not sound good, the math is not enough;
- the series' own look, not another channel's.

With [Claude Code](https://claude.com/claude-code), the skills in [`.claude/skills/`](.claude/skills/) walk through
each step (`new-key`, `piano-sketch`, `good-melody`, `counterpoint-search`, `true-on-screen`, `render-film`).
