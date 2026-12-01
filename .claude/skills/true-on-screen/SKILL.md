---
name: true-on-screen
description: Make sure every claim on screen or in a description is mathematically true, and says exactly how sure it is (proved, checked up to N, conjectured). Use before writing or changing any caption, title, description or post, and when someone reports something false in a film.
---

# True on screen

The series makes one promise: **every claim on screen is mathematically true.** Beauty never excuses a false
or overstated sentence.

## Three kinds of statement, never mixed up

| Kind | How to say it | Example |
| --- | --- | --- |
| **Proved** | plainly, as a fact; name the prover when it helps | "Every odd number above 5 is a sum of three primes (Helfgott, 2013)." |
| **Checked up to N** | say the bound | "Every even number up to 4·10¹⁸ is a sum of two primes." |
| **Open** | say it is not known | "Whether every even number is a sum of two primes is still not proved." |

Ask the project owner before stating the status of a famous problem; statuses change and this series follows
the owner's record. Never write "proved" for something only checked, or "always" for a pattern seen in a range.

## How to check a claim

1. **Compute it.** If a number, count or pattern appears on screen, a script in the key's folder computes it,
   and the scene reads it from that script's output (`data/`), not from a hand-typed constant.
2. **Bound it.** Patterns in the primes are measured on a stated range ("among primes below 10⁸").
3. **Cite it.** A theorem gets a source: the paper, the year. Keep them in the key's `PLAN.md` under "Facts".
4. **Word it.** Read the sentence literally. "Primes avoid repeating their last digit" is false; "consecutive
   primes repeat their last digit less often than chance" is true (Lemke Oliver and Soundararajan, 2016).
5. **Music words too.** "Pure fifth = 3:2" is true; "the piano's fifth is pure" is not (it is 2 cents flat).

## Keep a facts list

In `keys/<key>/PLAN.md`, a section "Facts" holds every claim the film makes: the sentence, its kind
(proved / checked to N / open), the script or source that backs it, and the date checked.

## When someone reports an error

Thank them, check it the same way, fix the caption in `scenes.py` (each scene's `CAPS`), rebuild, and note the
fix in the release notes. Math corrections come first.
