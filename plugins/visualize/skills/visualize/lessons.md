# /visualize lessons

Read in full at the start of every run. Append new lessons at the end of their section.
`P` = pedagogy and style lessons from the user. `T` = technical lessons.
Format: id, date, source video, rule, why. `seen` counts how often the user raised it;
at 2 or more, propose promoting it into SKILL.md (with approval).

## P: from the user

(none yet: your feedback after each video is recorded here)

## T: technical

- **T1** (2026-11-10, vizkit smoke test)
  Rule: Hebrew only through `heb()` (MarkupText). Plain `Text` returns an empty mobject for
  many pure-Hebrew strings with no error.
  Why: young_interference lost its panel titles "קוהרנטי" and "בלתי תלוי" this way, and the
  old contact-sheet review did not catch it.

- **T2** (2026-11-10, cold-run test)
  Rule: render with `--disable_caching` (run.py does). Cached animations skip updaters.
  Why: a cosine trace came out as a straight diagonal on a re-render while the gate passed.

- **T3** (2026-11-10, cold-run test)
  Rule: never pass `rate_func=` to a whole `play()` that contains `Indicate`; put it on the
  tracker with `.animate(rate_func=linear)`.
  Why: the play-level rate overrode Indicate and left symbols enlarged and yellow for good.

- **T4** (2026-11-10, cold-run test)
  Rule: call `self.beat()` right after the play whose end state should be checked.
  Why: a beat logged after a later pulse captured the wrong moment.

- **T5** (2026-11-15, what-is-coherence)
  Rule: in mathtext write `\leq` and `\geq`; `\le` and `\ge` do not parse.
  Why: the first draft failed on `0\le|\gamma|\le1`.

- **P8** (2026-11-21, quaternion-rotation, seen 1, cause not yet confirmed by the user)
  Rule: when a concept is a new encoding of something the viewer already knows (quaternion =
  axis-angle repackaged), say so on screen in one sentence, then name what the new form adds
  that the old one lacks (here: composition by one product, no singularity).
  Why: the user called the video "excellent" but still asked whether a quaternion is "just"
  the axis-angle turn or something more. The video showed both without stating the relation.
