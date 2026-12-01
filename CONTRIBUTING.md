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

## The next keys

The plan is a film in every major and minor key. Ideas for what each key should be about are welcome as issues.
