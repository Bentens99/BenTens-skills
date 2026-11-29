"""vizkit: helpers for /visualize Manim scenes (no LaTeX on this machine).

Import in a scene file:  from vizkit import *
run.py puts this folder on PYTHONPATH and sets VIZ_CACHE.

Contents
  palette     BG, C1, C2, CX, OK, SCAFF        role colors (see SKILL.md)
  eq()        mathtext -> cached SVG -> SVGMobject, one shared font scale
  eqc()       same, but each piece gets its own color and is addressable: e[2]
  heb()       Hebrew Text; refuses Greek/math glyphs (they render wrong)
  caption()   mixed Hebrew + math row, laid out right-to-left
  live_number()  a number that updates every frame, built from CM digit glyphs
  addition_tag() grey "תוספת" tag for content beyond the source
  VizScene    Scene subclass: background, beat log, frame-bounds and
              caption-overlap checks written to VIZ_CACHE/checks_<Scene>.json
"""
import hashlib
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from manim import *  # noqa: E402,F401,F403

# ---------------------------------------------------------------- palette
BG = "#0F1117"
C1 = BLUE_C       # entity 1 / input / source 1
C2 = ORANGE       # entity 2 / second source
CX = YELLOW       # interaction / key result / cross term
OK = GREEN_C      # correct / converged
SCAFF = GREY_B    # scaffolding, axes, additions

# Per-machine settings written by setup_env.py (font that renders Hebrew here, caption language)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vizpaths import CONFIG as _CONFIG  # noqa: E402

try:
    _CFG = json.loads(_CONFIG.read_text())
except (OSError, ValueError):
    _CFG = {}
HEB_FONT = os.environ.get("VIZ_HEB_FONT", _CFG.get("heb_font", "Arial Hebrew"))
CAPTION_LANG = os.environ.get("VIZ_LANG", _CFG.get("caption_lang", "he"))
CACHE = Path(os.environ.get("VIZ_CACHE", Path.cwd() / ".cache"))
EQ_DIR = CACHE / "eq"
EQ_DIR.mkdir(parents=True, exist_ok=True)

_SVG_NS = "{http://www.w3.org/2000/svg}"
_MEMO = {}


# ---------------------------------------------------------------- equations
def _svg_path(tex):
    name = hashlib.md5(tex.encode()).hexdigest()[:14]
    path = EQ_DIR / f"{name}.svg"
    if not path.exists():
        plt.rcParams.update({"svg.fonttype": "path", "mathtext.fontset": "cm"})
        fig = plt.figure()
        fig.patch.set_visible(False)  # else the background becomes a filled block
        fig.text(0, 0, f"${tex}$", fontsize=40)
        try:
            fig.savefig(path, format="svg", bbox_inches="tight", pad_inches=0.02, transparent=True)
        except ValueError as ex:
            path.unlink(missing_ok=True)
            raise ValueError(f"vizkit: matplotlib mathtext cannot parse {tex!r} "
                             f"(mathtext is a LaTeX subset; each eqc piece must parse alone): {ex}") from None
        finally:
            plt.close(fig)
    return path


def _svg_counts(path):
    """(glyph uses, rule paths) in a mathtext SVG. Rules are paths outside <defs>."""
    root = ET.parse(path).getroot()
    in_defs = set()
    for d in root.iter(f"{_SVG_NS}defs"):
        in_defs.update(id(e) for e in d.iter())
    uses = sum(1 for e in root.iter(f"{_SVG_NS}use"))
    rules = sum(1 for e in root.iter(f"{_SVG_NS}path") if id(e) not in in_defs)
    rects = sum(1 for e in root.iter(f"{_SVG_NS}rect") if id(e) not in in_defs)
    return uses, rules + rects


def _load(tex):
    if tex not in _MEMO:
        path = _svg_path(tex)
        m = SVGMobject(str(path), height=None)
        if not m.submobjects or m.width < 1e-3:
            raise RuntimeError(f"vizkit: equation rendered empty: {tex!r}")
        _MEMO[tex] = m
    return _MEMO[tex].copy()


_UNIT = {}


def _unit():
    """Manim units per native SVG unit so a capital I is 1.0 tall."""
    if "k" not in _UNIT:
        _UNIT["k"] = 1.0 / _load("I").height
    return _UNIT["k"]


def eq(tex, size=0.35, color=WHITE, height=None):
    """Equation from mathtext. size = height of a capital letter, shared by all
    equations so font size stays consistent. height= forces ink height instead."""
    m = _load(tex)
    if height is not None:
        m.set_height(height)
    else:
        m.scale(size * _unit())
    m.set_fill(color, 1).set_stroke(width=0)
    return m


class EqC(VGroup):
    """Equation whose pieces are separate groups: e[i] is piece i (glyphs + rules)."""


def eqc(parts, size=0.35, default=WHITE):
    """Colored equation rendered as ONE layout (correct spacing and baselines).

    parts: list of tex strings or (tex, color) tuples, joined in order.
    Returns EqC where e[i] is piece i, ready for Indicate / set_color / braces.
    Works because mathtext emits glyphs in source order, then rule lines
    (fraction and root bars) in source order. Verified on Manim 0.22.1 /
    matplotlib 3.11.2; raises if the counts do not line up.
    """
    norm = [(p, default) if isinstance(p, str) else (p[0], p[1]) for p in parts]
    # A space only after a trailing \\command ("\\langle" + "E" must not become "\\langleE").
    # Elsewhere join directly: a space before "^2" detaches the superscript (verified).
    full_tex = ""
    for t, _ in norm:
        if re.search(r"\\[A-Za-z]+$", full_tex) and re.match(r"[A-Za-z]", t):
            full_tex += " "
        full_tex += t
    full = eq(full_tex, size)
    counts = [_svg_counts(_svg_path(t)) for t, _ in norm]
    g_tot = sum(c[0] for c in counts)
    r_tot = sum(c[1] for c in counts)
    subs = full.submobjects
    if len(subs) != g_tot + r_tot:
        raise RuntimeError(
            f"vizkit.eqc: piece counts {counts} do not match {len(subs)} shapes in {full_tex!r}; "
            "split the pieces differently (keep \\frac and \\sqrt whole inside one piece)")
    glyphs, rules = subs[:g_tot], subs[g_tot:]
    out = EqC()
    gi = ri = 0
    for (t, col), (g, r) in zip(norm, counts):
        piece = VGroup(*glyphs[gi:gi + g], *rules[ri:ri + r])
        piece.set_fill(col, 1)
        out.add(piece)
        gi += g
        ri += r
    lefts = [min(sm.get_left()[0] for sm in p[:c[0]]) for p, c in zip(out, counts) if c[0]]
    if any(b < a - 0.02 for a, b in zip(lefts, lefts[1:])):
        raise RuntimeError(f"vizkit.eqc: pieces came out of order in {full_tex!r}; "
                           "merge the pieces around the structure that reorders glyphs")
    return out


# ---------------------------------------------------------------- Hebrew text
_BAD = re.compile(r"[Ͱ-Ͽ←-⇿∀-⋿⟨⟩√±×÷]")


def heb(s, size=28, color=WHITE):
    """Caption text (Hebrew or English). Greek letters and math symbols fall back to a
    wrong glyph in text fonts, so they are refused: put them in eq() via caption()."""
    bad = _BAD.findall(s)
    if bad:
        raise ValueError(f"vizkit.heb: move {''.join(bad)!r} out of Hebrew text into eq(): {s!r}")
    # MarkupText, not Text: on this Mac (Manim 0.22.1, ManimPango 0.7.1) Text silently
    # returns an EMPTY mobject for many pure-Hebrew strings ("תוספת", "שלום עולם").
    esc = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    m = MarkupText(esc, font=HEB_FONT, font_size=size, color=color)
    if not m.submobjects:
        raise RuntimeError(f"vizkit.heb: Pango rendered nothing for {s!r}")
    return m


class M(str):
    """Marks a caption part as math: caption("הפרש הזמנים", M(r"\\tau"), "גדל")."""


def caption(*parts, size=28, color=WHITE, math_size=None, edge=UP, buff=0.3):
    """Caption row, right-to-left for Hebrew (config caption_lang). str = text, M(...) = math.
    Tagged so VizScene can warn when it overlaps other content."""
    ms = math_size or size / 80
    mobs = [eq(p, ms, color) if isinstance(p, M) else heb(p, size, color) for p in parts]
    row = VGroup(*mobs).arrange(LEFT if CAPTION_LANG == "he" else RIGHT, buff=0.15)
    max_w = config.frame_width - 1.0
    if row.width > max_w:
        row.scale_to_fit_width(max_w)
    row.to_edge(edge, buff=buff)
    row.viz_caption = True
    return row


def addition_tag(mob, direction=UR):
    """Grey tag marking content that goes beyond the source material."""
    t = heb("תוספת" if CAPTION_LANG == "he" else "addition", 18, SCAFF)
    box = SurroundingRectangle(t, color=SCAFF, buff=0.06, corner_radius=0.05, stroke_width=1.5)
    return VGroup(box, t).next_to(mob, direction, buff=0.1)


# ---------------------------------------------------------------- live numbers
def _number(s, size, color):
    g = VGroup(*[eq(ch, size, color) for ch in s]).arrange(RIGHT, buff=0.04 * size / 0.35,
                                                           aligned_edge=DOWN)
    ref = eq("0", size)
    for ch, m in zip(s, g):
        if ch in "-+":
            m.set_y(g.get_bottom()[1] + ref.height / 2)
    return g


def live_number(get_value, place, fmt="{:.2f}", size=0.35, color=WHITE):
    """A number that redraws every frame from Computer Modern digit glyphs.

    get_value: callable returning a float (e.g. tracker.get_value)
    place:     callable(mob) -> mob, positions it each frame
               (e.g. lambda m: m.next_to(e[3], RIGHT, 0.1))
    """
    return always_redraw(lambda: place(_number(fmt.format(get_value()), size, color)))


# ---------------------------------------------------------------- scene base
class VizScene(Scene):
    """Base scene: background, beat log and layout checks.

    Call self.beat("name") right after the moment each beat lands; verify.py
    extracts a full-size frame at every beat. Checks run at the end of every
    play/wait (not mid-animation). Content that may leave the frame on purpose
    (wavefronts, long rays): set mob.viz_offframe_ok = True.
    """
    margin = 0.05

    def setup(self):
        self.camera.background_color = BG
        self._beats = []
        self._issues = []

    def beat(self, name):
        self._beats.append({"name": name, "t": round(self.renderer.time, 3)})

    def _family_has_points(self, m):
        return any(sm.has_points() for sm in m.get_family())

    def _check(self):
        t = round(self.renderer.time, 3)
        fw, fh = config.frame_width / 2, config.frame_height / 2
        boxes = []
        for m in self.mobjects:
            # ValueTracker stores its value as a point at (value, 0, 0): not visible content
            if (isinstance(m, ValueTracker) or not self._family_has_points(m)
                    or getattr(m, "viz_offframe_ok", False)):
                continue
            l, r = m.get_left()[0], m.get_right()[0]
            b, top = m.get_bottom()[1], m.get_top()[1]
            if l < -fw + self.margin or r > fw - self.margin or b < -fh + self.margin or top > fh - self.margin:
                self._issues.append({"t": t, "kind": "out_of_frame", "mob": type(m).__name__,
                                     "box": [round(float(x), 2) for x in (l, r, b, top)]})
            boxes.append((m, l, r, b, top))
        for m, l, r, b, top in boxes:
            if not getattr(m, "viz_caption", False):
                continue
            for o, l2, r2, b2, t2 in boxes:
                if o is m or getattr(o, "viz_caption", False):
                    continue
                if l < r2 and l2 < r and b < t2 and b2 < top:
                    self._issues.append({"t": t, "kind": "caption_overlap_possible",
                                         "mob": type(o).__name__})

    def play(self, *args, **kwargs):
        super().play(*args, **kwargs)
        self._check()

    def wait(self, *args, **kwargs):
        super().wait(*args, **kwargs)
        self._check()

    def tear_down(self):
        super().tear_down()
        seen, uniq = set(), []
        for i in self._issues:  # one entry per (kind, mob) run, keep first time
            key = (i["kind"], i["mob"], tuple(i.get("box", [])))
            if key not in seen:
                seen.add(key)
                uniq.append(i)
        out = CACHE / f"checks_{type(self).__name__}.json"
        out.write_text(json.dumps({"beats": self._beats, "issues": uniq,
                                   "duration": round(self.renderer.time, 3)}, indent=1))


__all__ = [n for n in dir() if not n.startswith("_")]
