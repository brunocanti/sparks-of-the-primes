# Skills for working on this repo with Claude

Clone the repo, open it with [Claude Code](https://claude.com/claude-code), and these skills load by themselves
from `.claude/skills/`. Each is a folder with a `SKILL.md`, plus scripts where useful. `CLAUDE.md` at the root
tells Claude the layout and the rules. The skills are plain text: people can read them too.

| Skill | What it does | Script |
| --- | --- | --- |
| `new-key` | Claim a key, copy `keys/_template`, write PLAN.md, first sound | |
| `piano-sketch` | Notes in, Salamander piano wav + m4a out, with pedal and just-intonation cents | `sketch.py` |
| `good-melody` | What makes a melody beautiful and memorable (pitch, **rhythm**, form), measured on ~1,200 real melodies | `melody_score.py`, `corpus_study.py` |
| `counterpoint-search` | Does a line work as a canon, inversion or mirror? Clash counts per delay | `canon_check.py` |
| `true-on-screen` | Proved vs checked up to N vs open; compute or cite every caption; a facts list per key | |
| `render-film` | Soundtrack → reading-time holds → chunks → film; one render at a time; how to check it | |

## Ideas for more

- `just-intonation`: harmonics, cents, the 7th/11th/13th harmonics on a piano.
- `film-look`: the series' type, colours and motion.
- `listener-notes`: explain a theme to someone who is not a musician.
- `feedback-to-fix`: turn "at 2:31, X sounds off" into the scene, the code and a fix.

Pull requests with new skills are welcome.
