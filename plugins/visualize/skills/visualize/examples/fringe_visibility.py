"""Fringe visibility: the contrast of Young's fringes is a direct readout of coherence.

Core idea: V = (Imax - Imin)/(Imax + Imin), and with I1 = I2, V = |gamma12|.
Source: optical_coherence_lecture.pdf, section 3.2, eqs. 22-29, Fig. 1 (V = |gamma12| = 0.75).
Additions beyond the source: the I2/I1 sweep values (beat 5); fringe spacing and scale are schematic.
Render: /visualize SKILL.md (helpers/run.py --draft, then --final).
"""
from vizkit import *

MASK_X, SCREEN_X, HALF_D = -6.2, -2.8, 0.55
PROF_X0, K = SCREEN_X + 0.25, 0.5          # profile: x = PROF_X0 + K * I
FRINGE = 1.3                               # schematic fringe period on screen
IMAX_C, IMIN_C = WHITE, GREY_B             # markers for I_max / I_min
VC = OK                                    # V, the measured result
Y_TOP = 2.65


def frac(num, den, gap=0.08):
    bar = Line(LEFT, RIGHT).set_width(max(num.width, den.width) + 0.15).set_stroke(WHITE, 2)
    return VGroup(num, bar, den).arrange(DOWN, buff=gap)


class FringeVisibility(VizScene):
    def construct(self):
        self.g = ValueTracker(1.0)    # |gamma12|
        self.r = ValueTracker(1.0)    # I2 / I1, with I1 = 1
        self.picture()
        self.measure()
        self.predict()
        self.knob()
        self.unequal()
        self.contrast()

    # ---------------------------------------------------------- model
    def I(self, y):
        i1, i2, g = 1.0, self.r.get_value(), self.g.get_value()
        return i1 + i2 + 2 * np.sqrt(i1 * i2) * g * np.cos(2 * PI * y / FRINGE)

    def imax(self):
        return 1 + self.r.get_value() + 2 * np.sqrt(self.r.get_value()) * self.g.get_value()

    def imin(self):
        return 1 + self.r.get_value() - 2 * np.sqrt(self.r.get_value()) * self.g.get_value()

    def vis(self):
        return (self.imax() - self.imin()) / (self.imax() + self.imin())

    # ---------------------------------------------------------- beat 1
    def picture(self):
        s1, s2 = np.array([MASK_X, HALF_D, 0]), np.array([MASK_X, -HALF_D, 0])
        mask = VGroup(
            Line([MASK_X, Y_TOP, 0], [MASK_X, HALF_D + 0.08, 0]),
            Line([MASK_X, HALF_D - 0.08, 0], [MASK_X, -HALF_D + 0.08, 0]),
            Line([MASK_X, -HALF_D - 0.08, 0], [MASK_X, -Y_TOP, 0]),
        ).set_stroke(SCAFF, 6)
        screen = Line([SCREEN_X, Y_TOP, 0], [SCREEN_X, -Y_TOP, 0]).set_stroke(GREY_A, 4)
        d1 = Dot(s1, color=C1)
        d2 = always_redraw(lambda: Dot(s2, radius=0.08 * (0.6 + 0.4 * self.r.get_value()),
                                       color=C2).set_opacity(0.25 + 0.75 * self.r.get_value()))
        cap = caption("שני חרירים מאירים מסך ונוצרים פסים")
        self.play(Create(mask), Create(screen), FadeIn(d1), FadeIn(d2), FadeIn(cap))

        lam, clock = 0.42, ValueTracker(0)

        def wavefronts():
            g = VGroup()
            for src, col in ((s1, C1), (s2, C2)):
                r = clock.get_value() % lam
                while r < SCREEN_X - MASK_X - 0.1:
                    if r > 0.05:
                        a = Arc(radius=r, start_angle=-PI / 3.2, angle=2 * PI / 3.2, arc_center=src)
                        g.add(a.set_stroke(col, 2, opacity=max(0.15, 0.8 - r / 5)))
                    r += lam
            return g

        waves = always_redraw(wavefronts)
        self.add(waves)
        self.play(clock.animate(rate_func=linear).set_value(3 * lam), run_time=3)

        y_p = ValueTracker(Y_TOP - 0.1)
        P = always_redraw(lambda: Dot([SCREEN_X, y_p.get_value(), 0], color=CX))
        p1 = always_redraw(lambda: Line(s1, P.get_center()).set_stroke(C1, 2.5))
        p2 = always_redraw(lambda: Line(s2, P.get_center()).set_stroke(C2, 2.5))
        prof = always_redraw(lambda: ParametricFunction(
            lambda y: np.array([PROF_X0 + K * self.I(y), y, 0]),
            t_range=[min(y_p.get_value(), Y_TOP - 0.11), Y_TOP - 0.1, 0.01],
            color=CX, stroke_width=3))
        i_axis = Arrow([PROF_X0, -Y_TOP - 0.15, 0], [PROF_X0 + K * 4.4, -Y_TOP - 0.15, 0],
                       buff=0, stroke_width=2, color=SCAFF, max_tip_length_to_length_ratio=0.08)
        i_lab = eq("I", 0.25, SCAFF).next_to(i_axis, RIGHT, 0.08)
        self.play(FadeOut(waves), FadeIn(P), Create(p1), Create(p2), Create(i_axis), FadeIn(i_lab))
        self.add(prof)
        cap2 = caption("כל נקודה על המסך מקבלת עוצמה אחרת")
        self.play(Transform(cap, cap2))
        self.play(y_p.animate(rate_func=linear).set_value(-Y_TOP + 0.1), run_time=5)
        self.beat("profile_drawn")

        # freeze the profile as a live curve over the full screen
        prof.clear_updaters()
        self.remove(prof)
        self.prof = always_redraw(lambda: ParametricFunction(
            lambda y: np.array([PROF_X0 + K * self.I(y), y, 0]),
            t_range=[-Y_TOP + 0.1, Y_TOP - 0.1, 0.01], color=CX, stroke_width=3))
        self.add(self.prof)
        self.play(FadeOut(P), FadeOut(p1), FadeOut(p2))
        self.cap = cap
        self.wait(0.5)

    # ---------------------------------------------------------- beat 2
    def measure(self):
        y_lo = -Y_TOP + 0.1
        def marker(f, col):
            return always_redraw(lambda: DashedLine(
                [PROF_X0 + K * f(), Y_TOP - 0.1, 0], [PROF_X0 + K * f(), y_lo, 0],
                dash_length=0.08).set_stroke(col, 2))
        m_max, m_min = marker(self.imax, IMAX_C), marker(self.imin, IMIN_C)
        l_max = always_redraw(lambda: eq(r"I_{\max}", 0.24, IMAX_C).move_to(
            [PROF_X0 + K * self.imax(), Y_TOP + 0.05, 0], aligned_edge=DOWN))
        l_min = always_redraw(lambda: eq(r"I_{\min}", 0.24, IMIN_C).move_to(
            [PROF_X0 + K * self.imin(), -Y_TOP - 0.35, 0], aligned_edge=UP))
        cap = caption("ניגודיות: כמה רחוק המקסימום מהמינימום")
        self.play(Transform(self.cap, cap), Create(m_max), Create(m_min), FadeIn(l_max), FadeIn(l_min))

        # equation 23 beside the picture, symbols colored like the markers
        num = eqc([(r"I_{\max}", IMAX_C), "-", (r"I_{\min}", IMIN_C)], 0.32)
        den = eqc([(r"I_{\max}", IMAX_C), "+", (r"I_{\min}", IMIN_C)], 0.32)
        lhs = eqc([("V", VC), "="], 0.32)
        v_eq = VGroup(lhs, frac(num, den)).arrange(RIGHT, buff=0.15).move_to([3.4, 0.9, 0])
        src = heb("(23)", 20, SCAFF).next_to(v_eq, RIGHT, 0.3)
        self.play(Write(v_eq), FadeIn(src))
        self.play(Indicate(num[0], color=IMAX_C), Indicate(num[2], color=IMIN_C))

        # live readouts: Imax, Imin, V
        def row(tex, col, f, y):
            lab = eq(tex, 0.3, col).move_to([2.6, y, 0], aligned_edge=RIGHT)
            val = live_number(f, lambda m, lab=lab: m.next_to(lab, RIGHT, 0.15), size=0.3, color=col)
            return lab, val
        rows = [row(r"I_{\max}=", IMAX_C, self.imax, -0.7),
                row(r"I_{\min}=", IMIN_C, self.imin, -1.25),
                row("V=", VC, self.vis, -1.9)]
        for lab, val in rows:
            self.add(val)
            self.play(FadeIn(lab), run_time=0.4)
        self.wait(1.5)
        self.beat("v_measured")
        self.v_eq, self.v_src, self.rows = v_eq, src, rows
        self.markers = (m_max, m_min)

    # ---------------------------------------------------------- beat 3
    def predict(self):
        cap = caption("מה יקרה לפסים כש", M(r"|\gamma_{12}|"), "קטן?", color=CX)
        self.play(Transform(self.cap, cap))
        self.wait(3)
        self.beat("predict")

    # ---------------------------------------------------------- beat 4
    def knob(self):
        # eq 22 on top of the panel, |gamma12| as its own piece
        law = eqc(["I=", ("I_1", C1), "+", ("I_2", C2), "+", r"2\sqrt{I_1I_2}",
                   (r"|\gamma_{12}|", CX), r"\cos[\omega_0\tau-\alpha_{12}(\tau)]"], 0.25)
        law.move_to([3.55, 2.35, 0])
        src = heb("(22)", 20, SCAFF).next_to(law, DOWN, 0.12).align_to(law, RIGHT)
        g_lab = eq(r"|\gamma_{12}|=", 0.3, CX).move_to([5.6, -1.9, 0], aligned_edge=RIGHT)
        g_val = live_number(self.g.get_value, lambda m: m.next_to(g_lab, RIGHT, 0.15), size=0.3, color=CX)
        self.add(g_val)  # value appears with its label, never a blank "="
        self.play(Write(law), FadeIn(src), FadeIn(g_lab))
        self.law = law

        def go(val, cap_parts, beat, rt=3):
            self.play(self.g.animate(rate_func=smooth).set_value(val), Indicate(law[6]), run_time=rt)
            self.play(Transform(self.cap, caption(*cap_parts)))
            self.wait(1.5)
            self.beat(beat)

        go(0.75, ("קוהרנטיות חלקית: המינימום לא מתאפס",), "partial_075")
        go(0.0, ("אין קוהרנטיות: עוצמה אחידה, אין פסים",), "incoherent")
        go(1.0, ("קוהרנטיות מלאה: המינימום יורד לאפס",), "coherent", rt=2.5)
        eqv = eqc([("V", VC), "=", (r"|\gamma_{12}|", CX)], 0.34)
        eqv.next_to(VGroup(self.rows[2][0], g_lab), DOWN, 0.35)
        cond = eqc(["(", ("I_1", C1), "=", ("I_2", C2), ")"], 0.26).next_to(eqv, RIGHT, 0.2)
        self.play(Write(eqv), FadeIn(cond))
        self.wait(1.5)
        self.beat("v_equals_gamma")
        self.eqv, self.cond, self.g_lab, self.g_val, self.law_src = eqv, cond, g_lab, g_val, src

    # ---------------------------------------------------------- beat 5
    def unequal(self):
        cap = caption("גם באור קוהרנטי לגמרי, עוצמות שונות מקטינות את", M("V"))
        law28 = eqc([("V", VC), "=", (r"\frac{2\sqrt{I_1I_2}}{I_1+I_2}", WHITE),
                     (r"|\gamma_{12}|", CX)], 0.32).move_to(self.v_eq)
        src28 = heb("(28)", 20, SCAFF).next_to(law28, RIGHT, 0.3)
        self.play(Transform(self.cap, cap), FadeOut(self.eqv), FadeOut(self.cond),
                  ReplacementTransform(self.v_eq, law28), ReplacementTransform(self.v_src, src28))
        r_lab = eq(r"I_2/I_1=", 0.3, C2).move_to([5.6, -0.7, 0], aligned_edge=RIGHT)
        r_val = live_number(self.r.get_value, lambda m: m.next_to(r_lab, RIGHT, 0.15), size=0.3, color=C2)
        tag = addition_tag(VGroup(r_lab, r_val), UP)
        self.add(r_val)
        self.play(FadeIn(r_lab), FadeIn(tag))
        self.play(self.r.animate(rate_func=smooth).set_value(0.25), Indicate(law28[2]), run_time=3.5)
        self.wait(1.5)
        self.beat("unequal_025")
        self.play(self.r.animate(rate_func=smooth).set_value(1.0), run_time=2)
        self.wait(0.5)
        self.play(*[FadeOut(m) for m in self.mobjects if m is not self.cap], FadeOut(self.cap))

    # ---------------------------------------------------------- beat 6
    def contrast(self):
        cap = caption("שלושה מקרים מתוך ההרצאה")
        self.add_cap = cap
        self.play(FadeIn(cap))

        def panel(gv, title):
            ax = Axes(x_range=[0, 4, 1], y_range=[0, 4.4, 1], x_length=3.9, y_length=3.0,
                      axis_config={"color": SCAFF, "include_ticks": False})
            curve = ax.plot(lambda x: 2 + 2 * gv * np.cos(2 * PI * x / FRINGE), x_range=[0, 3.9, 0.01],
                            color=CX, stroke_width=3)
            t = heb(title, 24).next_to(ax, UP, 0.2)
            vals = eqc([(r"|\gamma_{12}|", CX), "=", f"{gv:g}", r"\;\Rightarrow\;", ("V", VC), "=", f"{gv:g}"],
                       0.26).next_to(ax, DOWN, 0.25)
            return VGroup(t, ax, curve, vals)

        panels = VGroup(panel(1.0, "קוהרנטיות מלאה"), panel(0.75, "חלקית"),
                        panel(0.0, "אין קוהרנטיות")).arrange(RIGHT, buff=0.55).shift(DOWN * 0.1)
        for p in panels:
            self.play(FadeIn(p[0]), Create(p[1]), Create(p[2]), FadeIn(p[3]), run_time=1.2)
        self.beat("three_cases")
        take = caption("ניגודיות הפסים מודדת ישירות את הקוהרנטיות", color=VC, edge=DOWN, buff=0.35)
        self.play(FadeIn(take))
        self.wait(3)
        self.beat("takeaway")
