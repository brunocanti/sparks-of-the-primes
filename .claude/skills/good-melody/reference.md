# Reference: numbers and sources

## Corpus measurements

Produced by `corpus_study.py` from music21's corpus. Values are the 10th / 50th / 90th percentile; raw
numbers are in `corpus_stats.json`.

| measure | Bach chorale sopranos (300) | Essen folk songs (600) | Irish tunes (300) |
| --- | --- | --- | --- |
| steps (1–2 semitones) | .57 / .70 / .82 | .42 / .58 / .71 | .30 / .47 / .62 |
| repeated notes | .06 / .14 / .26 | .08 / .19 / .35 | .01 / .06 / .16 |
| leaps (≥ 4th) | .02 / .07 / .13 | .02 / .07 / .15 | .07 / .16 / .29 |
| mean interval (semitones) | 1.5 / 1.9 / 2.2 | 1.4 / 1.9 / 2.4 | 2.3 / 2.9 / 3.7 |
| range (semitones) | 9 / 12 / 15 | 8 / 12 / 14 | 15 / 19 / 24 |
| leap turns back | 0 / .75 / 1 | .33 / 1 / 1 | .43 / .75 / 1 |
| share of leaps going up | .40 / .75 / 1 | .40 / .75 / 1 | .45 / .57 / .79 |
| share of steps going down | .42 / .57 / .68 | .40 / .57 / .74 | .36 / .53 / .71 |
| longest same-direction run | 3 / 4 / 5 | 3 / 4 / 6 | 4 / 6 / 8 |
| key fit (Krumhansl) | .57 / .73 / .87 | .53 / .76 / .90 | .72 / .89 / .96 |
| 3-interval motif reuse | .17 / .40 / .69 | .10 / .38 / .68 | .53 / .71 / .86 |
| 3-duration rhythm reuse | .78 / .90 / 1 | .75 / .92 / 1 | .93 / .98 / 1 |
| distinct durations | 2 / 4 / 5 | 2 / 4 / 5 | 2 / 3 / 5 |
| top-2 durations' share | .80 / .90 / 1 | .77 / .90 / 1 | .76 / .97 / 1 |
| nPVI | 13 / 25 / 42 | 19 / 31 / 58 | 3 / 12 / 75 |
| ends on tonic | 82% | 73% | 69% |
| ends on a tonic-chord note | 93% | 90% | 84% |
| last note is the longest | 66% | 73% | 63% |
| last move is a step down | 65% | 68% | 17% |

These are whole melodies, several phrases long. For one phrase, expect a single peak and a clearer arch.

## Where the rules come from

| Source | Findings used |
| --- | --- |
| David Huron, *Sweet Anticipation* (2006) | Pitch proximity (steps dominate); step declination (more steps down); late-phrase declination; melodic arch; post-skip reversal; regression to the mean; expectation as the root of pleasure |
| von Hippel & Huron (2000), *Music Perception* | Post-skip reversal is largely explained by regression to the mean |
| Eugene Narmour, Implication–Realization model (1990) | Small intervals imply continuation; large intervals imply reversal |
| Vos & Troost (1989) | Large intervals tend to ascend, small ones to descend |
| Krumhansl & Kessler (1982) | Key profiles: how well each degree fits a key |
| Elizabeth Margulis, *On Repeat* (2014) | Repetition is what makes sound heard as music |
| William Caplin, *Classical Form* (1998) | Sentence and period |
| Patel & Daniele (2003) | nPVI applied to musical rhythm |
| Fux, *Gradus ad Parnassum*; Jeppesen | Species counterpoint: one climax, leaps recovered by step, contrary motion |

## A true fact found while building the skill

Mirroring C major around A♭ (x → 136 − x) turns the C major chord into the A minor chord:

- C ↔ E
- E ↔ C
- G ↔ A

So the mirror of a C major tune is heard in A minor, the relative minor.
