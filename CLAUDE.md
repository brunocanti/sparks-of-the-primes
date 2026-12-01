# The Music of the Primes

A series of short piano films about the prime numbers, one per musical key. No narration: music carries each
film, short captions say what you see. Read `README.md` and `CONTRIBUTING.md` first.

## Layout

- `keys/<key>/`: one film, built from its own folder. `keys/a-flat-minor/` is done and is the reference pipeline.
- `keys/_template/`: copy it to start a key (see the `new-key` skill).
- `piano/` (Salamander grand, CC BY 3.0) and `.venv/` are shared at the root and not in git.
- Always run Python with the root venv: `../../.venv/bin/python` from a key folder.

## Rules

1. **Every claim on screen is mathematically true**, and says how sure it is: proved, checked up to N, or open.
   Compute it or cite it. Use the `true-on-screen` skill.
2. **Rhythm is never forgotten.** Every theme designs its durations on purpose, as carefully as its pitches.
3. **Beauty first.** A clever rule that sounds bad is rejected. Hear it (`piano-sketch`), score it
   (`good-melody`), check two voices by numbers (`counterpoint-search`).
4. **One render at a time**, and never edit a film's `scenes.py` or score while it renders (`render-film`).
5. **Explain for non-musicians.** Say what the math is, what to listen for, and what the rhythm does.
6. Lean on Bach, Beethoven and other public-domain music in the same key. Keep the series' own look; do not
   imitate other channels' visual styles.
7. Finished films go in GitHub Releases, never in git. Credit line: the people who made it, with Claude.

## Skills (in `.claude/skills/`)

| Skill | Use it to |
| --- | --- |
| `new-key` | claim a key and start its folder |
| `piano-sketch` | hear an idea on the piano in a minute |
| `good-melody` | make a line sing, and measure it against ~1,200 real melodies |
| `counterpoint-search` | find a canon, inversion or mirror that fits, counted in clashes |
| `true-on-screen` | check every caption |
| `render-film` | build and check a film |
