from manimlib import *

from basemath import digit_char, digit_value, normalize, validate_base
from scenes.base import BaseScene

LINE_PAD = .15
CHAR_WIDTH = .4
ROW_HEIGHT = .6
FRAME_MARGIN = 1.1


class TenToN(BaseScene):
    """Base 10 -> base N by repeated division."""

    def __init__(self, number, base, **kwargs):
        self.number = number
        self.base = base
        super().__init__(f"{number}-B10_to_B{base}", **kwargs)

    def construct(self):
        base = self.base
        validate_base(base)
        number = int(normalize(self.number, 10))

        main_group = VGroup()
        i = 0
        while True:  # at least one row, so 0 still gets a division step
            if i == 0:
                tex_num = Tex(str(number))
                v_line = Line(
                    start=tex_num.get_top() + LINE_PAD * UP,
                    end=tex_num.get_bottom() + DOWN * LINE_PAD,
                ).shift(RIGHT * (len(str(number)) / 2 * CHAR_WIDTH))
            else:
                tex_num = group[-2]
                v_line = Line(group[-3].get_end(), group[-3].get_end() + DOWN * ROW_HEIGHT)

            number, digit = divmod(number, base)
            divider = Tex(str(base)).next_to(v_line)
            quotient = Tex(str(number)).move_to(divider.get_center() + DOWN * ROW_HEIGHT)
            h_line = Line(v_line.get_end(), v_line.get_end() + max(quotient.get_width(), 1) * RIGHT)
            remainder = Tex(digit_char(digit)).move_to(tex_num.get_bottom() + DOWN * .4)

            if i == 0:
                group = VGroup(tex_num, v_line, divider, h_line, quotient, remainder)
            else:
                group = VGroup(v_line, divider, h_line, quotient, remainder)
            main_group.add(group)
            i += 1
            if number == 0:
                break

        if i > 10:
            main_group.scale(.9)
        main_group.to_corner(UL).shift(RIGHT)

        frame = self.camera.frame
        scale_factor = main_group.get_width() * FRAME_MARGIN / frame.get_width()
        frame.scale(max(scale_factor, 1))
        if scale_factor > 1:
            frame.move_to(main_group)

        if self.animated:
            speed = 1
            for grp in main_group:
                # grp[0] is the number on the first row and the vertical line afterwards;
                # grp[-5:-2] are always v_line, divider, h_line.
                self.play(FadeIn(VGroup(grp[0], grp[-5], grp[-4], grp[-3])), run_time=1 / speed)
                self.play(FadeIn(grp[-2]), run_time=1 / speed)
                self.play(FadeIn(grp[-1]), run_time=1 / speed)
                speed += .8
        else:
            self.add(main_group)

        # Arrow showing that remainders are read bottom to top (pointless for a single row).
        arrow = VGroup()
        if len(main_group) > 1:
            r = 2 if len(main_group) > 5 else 0
            arrow = Arrow(
                main_group[-1][-1].get_bottom() + LEFT * (r + 1),
                main_group[r][-1].get_left() + LEFT * (r + 1),
            )
            if self.animated:
                self.play(ShowCreation(arrow))
            else:
                self.add(arrow)

        result = VGroup(
            Tex(f"({self.number})_{{10}}"), Tex("="), VGroup(Tex("("))
        ).arrange(RIGHT).next_to(main_group[0]).shift(RIGHT * 3)
        self.add(result)

        buff = .2
        boxes = VGroup()
        for grp in main_group[::-1]:
            box = SurroundingRectangle(grp[-1])
            self.add(box)
            boxes.add(box)
            res = grp[-1].copy()
            if self.animated:
                self.play(res.animate.move_to(result[2].get_center() + RIGHT * buff), run_time=.3)
            else:
                res.move_to(result[2].get_center() + RIGHT * buff)
                self.add(res)
            result[-1].add(res)
            buff += .15
        closing = Tex(f")_{{{base}}}").move_to(result[2].get_right() + RIGHT * .25)
        result.add(closing)

        if self.animated:
            self.play(FadeOut(main_group), FadeOut(VGroup(arrow, boxes)))
            self.play(result.animate.move_to(ORIGIN), self.frame.animate.move_to(ORIGIN))
        self.wait(2)


class NToTen(BaseScene):
    """Base N -> base 10 by expanding powers of the base."""

    def __init__(self, number, base, **kwargs):
        self.number = number
        self.base = base
        super().__init__(f"{number}-B{base}_to_B10", **kwargs)

    def construct(self):
        base = self.base
        num = normalize(self.number, base)
        n = len(num)
        # Digits from least to most significant, with their place values.
        terms = [(num[n - 1 - i], base ** i) for i in range(n)]

        num_group = VGroup(*[Tex(c) for c in num]).arrange(RIGHT).shift(UP * 2)
        indices = VGroup(*[
            Tex(f"{i}", fill_color=BLUE, fill_opacity=.5)
            .move_to(num_group[n - i - 1].get_top() + UP * .4).scale(.8)
            for i in range(n)
        ])
        self.add(num_group, indices)

        def with_plus(items):
            group = VGroup()
            for i, item in enumerate(items):
                group.add(item)
                if i != len(items) - 1:
                    group.add(Tex("+"))
            return group

        equation = with_plus([
            Tex(fr"{c} \cdot {{{base}}}^{{{i}}}", t2c={f"{{{base}}}^{{{i}}}": BLUE})
            for i, (c, _) in enumerate(terms)
        ])
        equation2 = with_plus([
            VGroup(Tex(f"{digit_value(c)}"), Tex(r"\cdot"), Tex(f"{p}", t2c={f"{p}": BLUE})).arrange(RIGHT)
            for c, p in terms
        ])
        equation3 = with_plus([Tex(f"{digit_value(c) * p}") for c, p in terms])

        scl = 1 if n < 8 else .8
        equation.arrange(RIGHT).shift(UP).scale(scl)
        equation2.arrange(RIGHT).move_to(equation.get_center() + DOWN).scale(scl)
        equation3.arrange(RIGHT).move_to(equation2.get_center() + DOWN).scale(scl)
        total = sum(digit_value(c) * p for c, p in terms)
        summ = Tex(f"{total}").move_to(equation3.get_center() + DOWN)
        result = VGroup(
            Tex(f"({num})_{{{base}}}"), Tex("="), Tex(f"({total})_{{10}}")
        ).arrange(RIGHT).move_to(summ.get_center() + DOWN)

        frame = self.camera.frame
        frame.scale(max(equation2.get_width() * FRAME_MARGIN / frame.get_width(), 1))

        if self.animated:
            for i in range(n):
                self.play(
                    TransformFromCopy(num_group[n - 1 - i], equation[i * 2][0]),
                    TransformFromCopy(indices[i], equation[i * 2][-1]),
                    FadeIn(equation[i * 2][1:]),
                )
                if i != n - 1:
                    self.add(equation[i * 2 + 1])

            for i in range(n):
                self.play(
                    TransformFromCopy(equation[i * 2][0], equation2[i * 2][0]),
                    TransformFromCopy(equation[i * 2][1], equation2[i * 2][1]),
                    TransformFromCopy(equation[i * 2][2:], equation2[i * 2][2]),
                )
                if i != n - 1:
                    self.add(equation2[i * 2 + 1])

            for i in range(n):
                self.play(TransformFromCopy(equation2[i * 2], equation3[i * 2]))
                if i != n - 1:
                    self.add(equation3[i * 2 + 1])
            self.play(TransformFromCopy(equation3, summ), FadeIn(result[:-1]))
            self.play(TransformMatchingStrings(summ.copy(), result[-1]))
        else:
            self.add(equation, equation2, equation3, summ, result)
            self.wait(2)
