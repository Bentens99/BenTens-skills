"""<Topic>: <one-sentence core idea>.

Source: <file / pages / lines>.  Additions beyond the source: <list or "none">.
Render: see /visualize SKILL.md (helpers/run.py --draft, then --final).
"""
from vizkit import *  # Manim + eq, eqc, heb, caption, M, live_number, addition_tag, VizScene, palette


class Topic(VizScene):
    def construct(self):
        self.picture()
        # self.mechanism()
        # self.contrast()
        # self.takeaway()

    def picture(self):
        """Beat 1: the physical / geometric setup, moving. No equations yet."""
        cap = caption("כותרת קצרה של הרעיון")
        knob = ValueTracker(1.0)
        dot = always_redraw(lambda: Dot([knob.get_value(), 0, 0], color=C1))
        self.play(FadeIn(cap), FadeIn(dot))
        self.play(knob.animate.set_value(-1.0), run_time=2)
        self.beat("picture")

        # Equation tied to the picture: same color as its entity, live value, pulse on change.
        e = eqc([("x", C1), "=", r"\cos\theta"]).next_to(dot, UP, 0.6)
        val = live_number(knob.get_value, lambda m: m.next_to(e, RIGHT, 0.2), color=C1)
        self.play(Write(e))
        self.add(val)
        # rate_func goes on the tracker only, so Indicate keeps its there-and-back
        self.play(knob.animate(rate_func=linear).set_value(0.5), Indicate(e[0]), run_time=2)
        self.beat("equation_linked")
        self.wait(1)
