from fractions import Fraction
from math import floor

from manimlib import *

from basemath import (
    DEFAULT_PRECISION, digit_char, digit_value, expand, normalize,
    parse_number, split_point, validate_base,
)
from scenes.base import BaseScene, sit_points_on_baseline

LINE_PAD = .15
CHAR_WIDTH = .4
ROW_HEIGHT = .6
FRAME_MARGIN = 1.1


def number_tex(value):
    """LaTeX for an exact Fraction: integer, finite decimal, or \\frac{a}{b}."""
    value = Fraction(value)
    if value.denominator == 1:
        return str(value.numerator)
    decimal = expand(value, 10, precision=12)
    if decimal.exact:
        return decimal.plain()
    return rf"\frac{{{value.numerator}}}{{{value.denominator}}}"


def division_ladder(number, base):
    """Rows of the repeated-division layout for a non-negative int.

    Each row ends with (v_line, divider, h_line, quotient, remainder); the
    first row also starts with the number itself. There is always at least
    one row, so 0 still gets a division step.
    """
    ladder = VGroup()
    while True:
        if len(ladder) == 0:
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

        if len(ladder) == 0:
            group = VGroup(tex_num, v_line, divider, h_line, quotient, remainder)
        else:
            group = VGroup(v_line, divider, h_line, quotient, remainder)
        ladder.add(group)
        if number == 0:
            return ladder


def reading_arrow(ladder):
    """Arrow showing that remainders are read bottom to top (None for a single row)."""
    if len(ladder) < 2:
        return None
    r = 2 if len(ladder) > 5 else 0
    return Arrow(
        ladder[-1][-1].get_bottom() + LEFT * (r + 1),
        ladder[r][-1].get_left() + LEFT * (r + 1),
    )


def play_ladder(scene, ladder):
    speed = 1
    for grp in ladder:
        # grp[0] is the number on the first row and the vertical line afterwards;
        # grp[-5:-2] are always v_line, divider, h_line.
        scene.play(FadeIn(VGroup(grp[0], grp[-5], grp[-4], grp[-3])), run_time=1 / speed)
        scene.play(FadeIn(grp[-2]), run_time=1 / speed)
        scene.play(FadeIn(grp[-1]), run_time=1 / speed)
        speed += .8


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

        main_group = division_ladder(number, base)
        if len(main_group) > 10:
            main_group.scale(.9)
        main_group.to_corner(UL).shift(RIGHT)

        frame = self.camera.frame
        scale_factor = main_group.get_width() * FRAME_MARGIN / frame.get_width()
        frame.scale(max(scale_factor, 1))
        if scale_factor > 1:
            frame.move_to(main_group)

        if self.animated:
            play_ladder(self, main_group)
        else:
            self.add(main_group)

        arrow = reading_arrow(main_group)
        if arrow is None:
            arrow = VGroup()
        elif self.animated:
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


class FracTenToN(BaseScene):
    """Base 10 number with a fractional part -> base N.

    Integer part by repeated division (read bottom to top), fractional part
    by repeated multiplication (read top to bottom).
    """

    def __init__(self, number, base, precision=DEFAULT_PRECISION, **kwargs):
        self.number = number
        self.base = base
        self.precision = precision
        super().__init__(f"{number}-B10_to_B{base}-{precision}d", **kwargs)

    def construct(self):
        base = self.base
        validate_base(base)
        num = normalize(self.number, 10, allow_fraction=True)
        value = parse_number(num, 10)
        expansion = expand(value, base, self.precision)

        # --- integer part: division ladder ---
        ladder = division_ladder(floor(value), base)
        remainder_boxes = VGroup(*[SurroundingRectangle(grp[-1]) for grp in ladder])
        up_arrow = reading_arrow(ladder)
        ladder_parts = VGroup(ladder, remainder_boxes)
        if up_arrow is not None:
            ladder_parts.add(up_arrow)
        int_block = VGroup(Text("partie entière").scale(.6), ladder_parts) \
            .arrange(DOWN, aligned_edge=LEFT, buff=.5)

        # --- fractional part: multiplication rows ---
        steps = expansion.steps
        frac_block = VGroup()
        if steps:
            rows = VGroup(*[
                VGroup(Tex(number_tex(frac)), Tex(r"\times"), Tex(str(base)), Tex("="), Tex(number_tex(product)))
                .arrange(RIGHT, buff=.15)
                for frac, product, _ in steps
            ]).arrange(DOWN, aligned_edge=LEFT, buff=.35)
            digits_x = rows.get_right()[0] + .8
            digits = VGroup(*[
                Tex(digit_char(d)).move_to([digits_x, row.get_center()[1], 0])
                for row, (_, _, d) in zip(rows, steps)
            ])
            digit_boxes = VGroup(*[SurroundingRectangle(d) for d in digits])
            down_arrow = VGroup()
            if len(digits) > 1:
                down_arrow = Arrow(digits[0].get_top(), digits[-1].get_bottom(), buff=0) \
                    .next_to(digit_boxes, RIGHT, buff=.3)

            # How the multiplications stopped: the digits repeat, or they were cut off.
            ending = VGroup()
            if expansion.repeat_start is not None:
                start = expansion.repeat_start
                back = steps[-1][1] - steps[-1][2]
                rows[start][0].set_color(TEAL)
                ending = VGroup(
                    Tex(number_tex(back)).set_color(TEAL), Tex(r"\to"),
                    Text("se répète").scale(.6).set_color(TEAL),
                ).arrange(RIGHT, buff=.2).next_to(rows, DOWN, buff=.35, aligned_edge=LEFT)
                anchor = down_arrow if len(digits) > 1 else digit_boxes
                brace = Brace(digit_boxes[start:], RIGHT).set_color(TEAL)
                ending.add(brace.next_to(anchor, RIGHT, buff=.15).match_y(digit_boxes[start:]))
            elif expansion.truncated:
                ending = Tex(r"\vdots").next_to(rows, DOWN, buff=.25)

            frac_block = VGroup(
                Text("partie fractionnaire").scale(.6),
                VGroup(rows, digits, digit_boxes, down_arrow, ending),
            ).arrange(DOWN, aligned_edge=LEFT, buff=.5)

        relation = r"\approx" if expansion.truncated else "="
        result = Tex(rf"({num})_{{10}} {relation} ({expansion.tex()})_{{{base}}}")

        blocks = VGroup(int_block, frac_block).arrange(RIGHT, aligned_edge=UP, buff=1.2)
        content = VGroup(blocks, result).arrange(DOWN, buff=.8)
        content.set_max_width(FRAME_WIDTH - 1).set_max_height(FRAME_HEIGHT - .8).move_to(ORIGIN)

        if not self.animated:
            self.add(content)
            self.wait()
            return

        self.play(FadeIn(int_block[0]))
        play_ladder(self, ladder)
        self.play(ShowCreation(remainder_boxes), *([ShowCreation(up_arrow)] if up_arrow is not None else []))

        if steps:
            self.play(FadeIn(frac_block[0]))
            speed = 1
            for row, digit, box in zip(rows, digits, digit_boxes):
                self.play(FadeIn(row), run_time=1 / speed)
                self.play(FadeIn(digit), ShowCreation(box), run_time=1 / speed)
                speed += .5
            if len(digits) > 1:
                self.play(ShowCreation(down_arrow))
            if len(ending):
                self.play(FadeIn(ending))

        self.play(Write(result))
        self.wait(2)


class NToTen(BaseScene):
    """Base N -> base 10 by expanding powers of the base (negative powers for a fraction)."""

    def __init__(self, number, base, precision=DEFAULT_PRECISION, **kwargs):
        self.number = number
        self.base = base
        self.precision = precision
        name = f"{number}-B{base}_to_B10"
        if "." in str(number):
            name += f"-{precision}d"
        super().__init__(name, **kwargs)

    def construct(self):
        base = self.base
        num = normalize(self.number, base, allow_fraction=True)
        int_part, frac_part = split_point(num)
        powers = [len(int_part) - 1 - j for j in range(len(int_part))] + [-(k + 1) for k in range(len(frac_part))]

        chars = VGroup(*[Tex(c) for c in num]).arrange(RIGHT).shift(UP * 2)
        sit_points_on_baseline(chars, num)
        digit_mobs = [m for m, c in zip(chars, num) if c != "."]
        # (mobject, digit, power) from the lowest power to the highest.
        terms = sorted(zip(digit_mobs, int_part + frac_part, powers), key=lambda t: t[2])
        n = len(terms)

        indices = VGroup(*[
            Tex(f"{p}", fill_color=BLUE, fill_opacity=.5).move_to(mob.get_top() + UP * .4).scale(.8)
            for mob, _, p in terms
        ])
        self.add(chars, indices)

        def with_plus(items):
            group = VGroup()
            for i, item in enumerate(items):
                group.add(item)
                if i != len(items) - 1:
                    group.add(Tex("+"))
            return group

        place_values = [Fraction(base) ** p for _, _, p in terms]
        values = [digit_value(c) for _, c, _ in terms]
        equation = with_plus([
            Tex(fr"{c} \cdot {{{base}}}^{{{p}}}", t2c={f"{{{base}}}^{{{p}}}": BLUE})
            for _, c, p in terms
        ])
        equation2 = with_plus([
            VGroup(Tex(f"{v}"), Tex(r"\cdot"), Tex(number_tex(pv), t2c={number_tex(pv): BLUE})).arrange(RIGHT)
            for v, pv in zip(values, place_values)
        ])
        equation3 = with_plus([Tex(number_tex(v * pv)) for v, pv in zip(values, place_values)])

        scl = 1 if n < 8 else .8
        equation.arrange(RIGHT).shift(UP).scale(scl)
        equation2.arrange(RIGHT).move_to(equation.get_center() + DOWN).scale(scl)
        equation3.arrange(RIGHT).move_to(equation2.get_center() + DOWN).scale(scl)
        total = sum(v * pv for v, pv in zip(values, place_values))
        decimal = expand(total, 10, self.precision)
        summ = Tex(number_tex(total)).move_to(equation3.get_center() + DOWN)
        result = VGroup(
            Tex(f"({num})_{{{base}}}"),
            Tex(r"\approx" if decimal.truncated else "="),
            Tex(f"({decimal.tex()})_{{10}}"),
        ).arrange(RIGHT).move_to(summ.get_center() + DOWN)

        frame = self.camera.frame
        if frac_part:
            # Fractions are taller than whole numbers, so the fixed one-unit row
            # spacing above would overlap: stack the rows properly and fit the frame.
            VGroup(equation, equation2, equation3, summ, result) \
                .arrange(DOWN, buff=.45).next_to(chars, DOWN, buff=.7)
            everything = VGroup(indices, chars, equation, equation2, equation3, summ, result)
            frame.set_height(max(everything.get_height() + 1, FRAME_HEIGHT))
            frame.scale(max(equation2.get_width() * FRAME_MARGIN / frame.get_width(), 1))
            frame.move_to(everything)
        else:
            frame.scale(max(equation2.get_width() * FRAME_MARGIN / frame.get_width(), 1))

        if self.animated:
            for i, (mob, _, _) in enumerate(terms):
                self.play(
                    TransformFromCopy(mob, equation[i * 2][0]),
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
