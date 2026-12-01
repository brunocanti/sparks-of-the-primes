---
name: counterpoint-search
description: Find or check a melody that works against a copy of itself, as a canon, an inversion or a mirror, by counting clashes on a grid. Use when two voices must combine (canon at a prime delay, a line and its upside-down image), or to report how well they fit in numbers ("0 clashes in 49 eighths").
---

# Counterpoint by search

Two voices made from one line are a natural fit for this series: delays can be prime numbers, a mirror can be a
symmetry of the keyboard. The ear decides at the end, but a computer can try thousands of options first.

## Check a line

From a key folder:

```bash
../../.venv/bin/python ../../.claude/skills/counterpoint-search/canon_check.py "C5:1 E5:1 G5:1 A5:1.5 G5:.5 F5:2 E5:4" --kind canon --prime-delays
../../.venv/bin/python ../../.claude/skills/counterpoint-search/canon_check.py "<line>" --kind mirror      # x -> 136 - x
../../.venv/bin/python ../../.claude/skills/counterpoint-search/canon_check.py "<line>" --kind invert --axis 67
```

It prints the best delays with clashes, shared slots and voice crossings.

## The rules it counts

- **Consonant** (mod 12): unison/octave, minor and major 3rd, 5th, minor and major 6th.
- **Clash**: 2nds, 7ths, the tritone, and the 4th between two voices (species-counterpoint habit).
- Counted on a grid (`--grid .5` = every eighth note) wherever both voices sound.
- A good canon or mirror has **0–2 clashes per 16 slots**, and any clash should be short and on a weak beat.

## Searching for a subject (not only checking one)

When no line works, search for one. The pattern used for "O espelho" in C major:

1. Fix the rhythm first (a cell from 2s and 3s, or prime gaps).
2. Build the line note by note with a **beam search**: keep the best ~200 partial lines.
3. At each new note, reject it if the copy (canon, inversion or mirror) would clash with what is already there.
4. Score the survivors with the `good-melody` measures (steps, one peak, motif reuse, ends home), keep the top.
5. Render the best few with `piano-sketch` and **listen**. Clash-free but dull is still rejected.

## Useful true facts

- The mirror `x -> 136 - x` (around A♭4) sends white keys to white keys. It turns the C major chord into A minor:
  C↔E, G↔A. So a C major tune's mirror is heard in A minor. The other white-key mirror axis is D.
- Inversion around any note keeps intervals but flips their direction; in a diatonic key it usually changes
  the mode, so check by ear.
- A canon whose delay is a prime number of beats never lines up with a bar of 2, 4 or 6 beats except at the
  multiples of that prime. That is audible as the voices "sliding" against the meter.

Report results in numbers, then in words: "0 clashes in 49 eighths; the second voice enters 5 eighths later,
upside down, so it sounds in A minor while the first is in C major."
