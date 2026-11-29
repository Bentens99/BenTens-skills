---
name: visualize
description: Turn a topic the user is studying (pasted text, a file, a lecture section, or the concept just discussed) into a short Manim animation that builds intuition, then learn from the user's feedback on it. Manual only, run when the user types /visualize.
disable-model-invocation: true
argument-hint: "[topic text | file path | nothing = the concept just discussed]"
---

# /visualize

Make one short Manim video that shows an idea moving, verify every frame, send it, and
learn from the reaction. Works on macOS, Windows and Linux.

Paths used below:
- `SKILL` = the folder this SKILL.md is in (usually `~/.claude/skills/visualize`).
- `DATA` = where this computer's setup and the user's own lessons live. Get it once per
  session with `python3 SKILL/helpers/vizpaths.py` (Windows: `python` or `py`). It is `SKILL`
  itself for a copied or linked install, and a fixed folder outside the skill for a plugin
  install, so plugin updates keep the setup and the lessons.
- `PY` = the `"python"` value in `DATA/.viz_config.json` (the skill's own Python 3.12 venv
  with Manim 0.22.1). If that file is missing, Step 0 creates it.
- `OUT` = `<current project>/visualizations/`

The user typed: `/visualize $ARGUMENTS`

Modes, from the arguments:
- `feedback <video name or path>: <text>` (or feedback given right after a video in this
  conversation): go to Step 5 for that video. Read its `.py` first.
- anything else: a new video, Steps 0 to 4.

## Step 0: setup, preflight and lessons
1. **First run on this computer** (no `DATA/.viz_config.json`): tell the user in one short
   message that the skill will now download what it needs (uv, Python 3.12, Manim and its
   libraries, about 300 MB, a few minutes, nothing needs admin rights except possibly one
   system library), and wait for their OK. Then run, with any Python 3.8+ (`python3` on macOS
   and Linux, `python` or `py` on Windows; if none exists, use `uv run --python 3.12`
   after installing uv as in "Environment repair"):
   `python3 SKILL/helpers/setup_env.py --yes --lang he` (use `--lang en` if the user writes
   in English). Run it in the background and wait for it; it can take several minutes.
   - Exit 0: ready. Exit 3: it printed a command that needs the user's password (Homebrew on
     macOS, apt/dnf on Linux). Show that command, ask the user to run it in their own terminal,
     then run setup_env.py again. Exit 2: the user declined; stop.
2. Once per session, run `PY SKILL/helpers/doctor.py`. If it fails, run setup_env.py again
   (with the user's OK), then doctor again. If it still fails, stop and show the user the output.
3. Read `SKILL/lessons.md` in full, and also `DATA/lessons.md` if `DATA` is not `SKILL` and
   that file exists (the user's own lessons). Every lesson applies unless the user says otherwise for
   this video. The plan in Step 2 names the lessons it applies.

## Step 1: get the source
- No argument and no concept discussed in this conversation: ask the user for the topic.
- Text argument: that is the source.
- File argument: read only what is needed (PDF: the pages for the named section; notebook: the
  relevant cells; image: look at it).
- No argument: the concept discussed most recently in this conversation, plus the source it came from.
- NotebookLM: never read it on your own. If the project has a `.notebooklm` marker file or its
  CLAUDE.md names a NotebookLM notebook, ask "a relevant notebook exists, read from it?" and
  read only on a yes (load the NotebookLM tooling then). Listing notebooks is itself NotebookLM
  work, so do not run it just to check.

## Step 2: scope and plan, one message, then wait
Chat messages (this plan, the delivery, feedback replies) are in the language the user wrote
in, following any chat format their CLAUDE.md sets. On-screen captions use `caption_lang`
from `DATA/.viz_config.json` (Hebrew by default). Send one message and wait for the user's OK:
1. **Core idea** in one sentence, and the source locations it rests on (page, slide, line).
2. **Beat plan**: 4 to 7 beats with seconds each, total 60 to 90 s. If the idea needs more,
   propose numbered parts instead of one long video.
3. **Color map**: which entity gets which role color.
4. **Equation links** (only if the source has equations): for each equation, what moving thing
   it is tied to and which variable gets turned.
5. **Additions**: anything beyond the source, each marked as an addition.
6. **Lessons applied**: lesson ids from lessons.md.

## Design rules
1. **The live demonstration is the spine.** Each video is designed from scratch for its topic.
   No fixed arc. Start from the physical or geometric picture moving. Picture before symbols.
2. **Equations only if the source has them, and never alone on screen.** An equation sits beside
   the picture. Symbols share the color of the thing they stand for. When the thing changes,
   its symbol pulses (`Indicate(e[i])`) in the same beat. Turn one variable at a time with a
   `ValueTracker` and let picture and equation respond together (`live_number` for values).
   A derivation step appears only if it maps to a visible change; otherwise show the final
   relation with its source.
3. **No topic is refused.** Without natural geometry, use a visual metaphor and say on screen
   that it is a metaphor.
4. **Rigor matches the source.** No simplification that changes the physics or math. Anything
   added beyond the source carries `addition_tag()`.
5. **One idea per beat. Minimal motion.** Nothing decorative. Hold 1 to 2 s after a beat lands.
6. **Optional "pause and predict"** beat before the mechanism: a caption question, 3 s hold.
   On by default; skip if the user says so.
7. **Contrast** where the topic has two regimes (coherent vs incoherent, under vs over damped):
   show both side by side near the end, then one takeaway sentence.

## Visual style
- Background `BG`. Role colors: `C1` blue (entity 1 / input), `C2` orange (entity 2),
  `CX` yellow (interaction / key result), `OK` green (correct / converged), `SCAFF` grey
  (axes, scaffolding, additions). One color per entity for the whole video.
- Captions: in the configured language, top of frame, at most about 8 words, one idea. Use
  `caption()` (it handles right-to-left for Hebrew); put every symbol in `M(...)`, never inside
  caption text.
- Equations: Computer Modern via `eq()` / `eqc()`, white by default, default `size=0.35`
  for all equations in a video so sizes match.
- 1080p60 final. 60 to 90 s.

## Technical rules (verified with Manim 0.22.1; no LaTeX needed on any system)
- No LaTeX: never use `MathTex`, `Tex`, `DecimalNumber`, `Integer`, `Brace` labels with
  tex, or axis number labels (they call LaTeX). Use `eq`, `eqc`, `live_number`.
- `from vizkit import *` gives Manim plus the helpers. Scenes subclass `VizScene` and call
  `self.beat("short_name")` right after each beat lands.
- Axes and NumberLine: never `include_numbers=True` or `add_coordinates()` (LaTeX). Label
  ticks with `eq()` if needed. `Brace` itself is fine (no LaTeX); label it with `eq()`.
- `eqc([...])`: each piece must parse as mathtext on its own, and each `\frac{..}{..}` and
  `\sqrt{..}` stays whole inside one piece. It raises otherwise; merge pieces and retry.
- Mathtext is a LaTeX subset (verified): no `\begin{aligned}`, `\color`, or
  `\vphantom`; `\text{}` works for Latin only, never Hebrew. Multi-line derivations are separate `eq()` rows arranged with `VGroup.arrange(DOWN)`.
- Content that leaves the frame on purpose (wavefronts, long rays): set
  `mob.viz_offframe_ok = True`, otherwise the gate fails it.
- Caption text goes through `heb()` / `caption()` only. Plain `Text` silently renders nothing
  for many pure-Hebrew strings; `heb()` uses MarkupText with the font chosen at setup, and
  raises on empty output.
- Template: `SKILL/templates/scene_template.py`. Full worked example built with vizkit:
  `SKILL/examples/fringe_visibility.py` (Young fringes, a live knob, equations tied to the picture).
- `Indicate` inside a `play(..., rate_func=linear)`: the play-level `rate_func` overrides
  Indicate's there-and-back, so the symbol stays enlarged and yellow. Put the rate on the
  tracker only: `self.play(knob.animate(rate_func=linear).set_value(5), Indicate(e[2]))`.
- `self.beat(...)` logs the time of the call, and verify.py grabs that frame. Call it right
  after the play whose end state is the picture you want checked, not after a later pulse.
- History-based drawings (traces, running averages) rely on updaters: run.py renders with
  `--disable_caching` so re-renders never skip them. Do not remove it.

## Step 3: build and render
1. Write `OUT/YYYY-MM-DD_<english-slug>.py` from the template (create `OUT` if needed).
   Multi-part topics: `..._<slug>_part1.py`, `_part2`. Re-renders after feedback are new
   files `..._<slug>_v2.py` (then `_v3`), so earlier versions stay for comparison. The scene
   class name is the slug in CamelCase.
2. Draft: `PY SKILL/helpers/run.py OUT/<file>.py <SceneClass> --draft --expect-seconds N`
3. Read every contact sheet and every beat frame it lists (they are images). Check for:
   overlapping elements, clipped text, unrendered or empty equations, wrong glyphs, captions
   colliding with the picture, color-coding breaks, and anything that contradicts the source.
   First draft: read every sheet and every beat frame. Later rounds: read every sheet, plus
   the beat frames of beats you changed.
4. Fix and re-render: the first draft plus at most 3 fix rounds. If a defect survives the
   third fix round, stop and tell the user, with the frame, instead of sending. A gate PASS
   is necessary, not sufficient: the visual read decides.
5. Final: same command with `--final`. It writes `OUT/<file>.mp4` and checks it again. Look at
   the final sheets once more (font sizes and positions can shift between qualities).

## Step 4: deliver
- Send the MP4 with SendUserFile.
- In chat: 3 lines on what each part
  shows, then the correctness audit as a list: each equation or claim, its source location,
  and "תואם למקור" or "תוספת".
- Ask for feedback: free text, timestamps welcome, optional 1 to 5 rating.

## Step 5: feedback loop
1. Split the feedback into **video-specific** (fix in this video) and **general** (should change
   every future video). When unsure, ask which it is.
2. Append each general point to `DATA/lessons.md` right away, in its format. No approval needed.
   If `DATA` is not `SKILL` and that file is missing, create it with the header and empty
   `## P` and `## T` sections from `SKILL/lessons.md` first. Never write lessons into `SKILL`
   when `DATA` is elsewhere: a plugin update would erase them.
3. Re-render with the fixes, verify again (Step 3), send again, and name the lessons applied.
4. If a lesson now appears 2 or more times, or conflicts with a rule in this file, propose an
   exact diff to SKILL.md and apply it only after the user approves. Never edit SKILL.md otherwise.
5. If two lessons conflict, show both to the user and ask which wins. Do not overwrite.
6. Technical discoveries (a bug and its fix) go into `DATA/lessons.md` as `T` lessons.
7. End the feedback turn by quoting the lesson lines you added, so the user sees what was learned.

## Housekeeping
- Never commit or push the skill folder. If it is under version control, tell the user when
  lessons.md or SKILL.md changed so they can commit.
- `.cache/` inside `OUT` holds drafts, frames and logs. It is safe to delete at any time.

## Environment repair (only with the user's OK, it downloads packages)
Run `python3 SKILL/helpers/setup_env.py --yes` again (Windows: `python` or `py`). It is safe
to repeat: it reuses what already works and fixes what is missing, then runs doctor.py.
- No Python at all: install uv first, then run the script through it.
  macOS / Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh`
  Windows (PowerShell): `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`
  then `uv run --python 3.12 SKILL/helpers/setup_env.py --yes`
- To start over, delete `DATA/.venv` and `DATA/.viz_config.json`, then run setup again.
