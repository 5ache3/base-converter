"""Base 10 -> base 2 by subtracting powers of 2.

List the powers of 2 up to the number, subtract the largest one that fits,
and repeat on what is left until 0. The powers used are the 1 bits.
"""
from math import ceil

from manimlib import *

from basemath import normalize, power_of_two_steps
from scenes.base import BaseScene

POWER_COLOR = BLUE
PICK_COLOR = YELLOW
ZERO_COLOR = GREY_B
LABEL_SCALE = .5
TABLE_ROW = .8     # vertical distance between the rows of the powers table
STEP_ROW = .8      # vertical distance between subtraction rows
MAX_STEP_ROWS = 4  # more subtractions than this are split into columns...
MAX_STEP_COLUMNS = 3  # ...but no more than this many


def power_tex(k):
    return Tex(f"2^{{{k}}}").set_color(POWER_COLOR)


def with_plus(items):
    group = VGroup()
    for i, item in enumerate(items):
        if i:
            group.add(Tex("+"))
        group.add(item)
    return group


def powers_table(top, exponents):
    """Columns 2^top ... 2^0 (highest on the left): power, value, bit.

    Returns (headers, values, bits, boxes): the first three are indexed by
    column (column 0 is 2^top); boxes maps an exponent in `exponents` to the
    rectangle around its column.
    """
    ks = range(top, -1, -1)
    headers = VGroup(*[power_tex(k) for k in ks])
    values = VGroup(*[Tex(str(2 ** k)) for k in ks])
    bits = VGroup(*[
        Tex("1").set_color(PICK_COLOR) if k in exponents else Tex("0").set_color(ZERO_COLOR)
        for k in ks
    ])
    widest = max(m.get_width() for m in [*headers, *values])
    col = widest + .6
    for i, (h, v, b) in enumerate(zip(headers, values, bits)):
        h.move_to([i * col, TABLE_ROW, 0])
        v.move_to([i * col, 0, 0])
        b.move_to([i * col, -TABLE_ROW, 0])
    boxes = {
        k: Rectangle(width=widest + .4, height=TABLE_ROW * 2 + .75, color=PICK_COLOR).move_to([i * col, 0, 0])
        for i, k in enumerate(ks) if k in exponents
    }
    return headers, values, bits, boxes


def subtraction_rows(steps):
    """One row per step: left - 2^k = rest, then an arrow to the kept power 2^k.

    Parts of a row are (left, minus, power value, equals, rest, arrow, kept power).
    Long lists are split into up to MAX_STEP_COLUMNS columns, read top to bottom
    then left to right; within a column the signs line up.
    """
    rows = VGroup(*[
        VGroup(Tex(str(left)), Tex("-"), Tex(str(2 ** k)), Tex("="), Tex(str(rest)),
               Tex(r"\rightarrow").set_color(GREY_B), power_tex(k))
        for left, k, rest in steps
    ])
    n_cols = min(ceil(len(rows) / MAX_STEP_ROWS), MAX_STEP_COLUMNS)
    per_col = ceil(len(rows) / n_cols)
    columns = VGroup(*[align_rows(rows[i:i + per_col]) for i in range(0, len(rows), per_col)])
    columns.arrange(RIGHT, aligned_edge=UP, buff=1.2)
    return rows


def align_rows(rows):
    """Stack subtraction rows, numbers right-aligned and signs centred in shared columns."""
    widths = [max(row[j].get_width() for row in rows) for j in range(len(rows[0]))]
    gaps = [.25, .25, .25, .25, .5, .3]
    lefts = [0]
    for w, gap in zip(widths, gaps):
        lefts.append(lefts[-1] + w + gap)
    for i, row in enumerate(rows):
        y = -i * STEP_ROW
        for j, part in enumerate(row):
            if j in (0, 2):  # numbers being subtracted: right-aligned
                part.move_to([lefts[j] + widths[j], y, 0], aligned_edge=RIGHT)
            elif j in (1, 3, 5):  # signs and arrow: centred
                part.move_to([lefts[j] + widths[j] / 2, y, 0])
            else:  # rest and kept power: left-aligned
                part.move_to([lefts[j], y, 0], aligned_edge=LEFT)
        row[6].align_to(row[0], DOWN)  # the exponent rises above the line, not the 2
    return rows


def decomposition(n, exponents):
    """n = 2^a + 2^b + ...  /  = value + value + ..., with the "=" signs aligned."""
    powers = with_plus([power_tex(k) for k in exponents]).arrange(RIGHT, buff=.2)
    values = with_plus([Tex(str(2 ** k)) for k in exponents]).arrange(RIGHT, buff=.2)
    line1 = VGroup(Tex(str(n)), Tex("="), powers).arrange(RIGHT, buff=.25)
    for part in powers[::2]:  # sit the 2s on the baseline, exponents above
        part.align_to(line1[0], DOWN)
    line2 = VGroup(Tex("="), values).arrange(RIGHT, buff=.25)
    line2.next_to(line1, DOWN, buff=.4)
    line2.shift(RIGHT * (line1[1].get_x() - line2[0].get_x()))
    return VGroup(line1, line2)


def fit(content):
    content.set_max_width(FRAME_WIDTH - 1).set_max_height(FRAME_HEIGHT - .6).move_to(ORIGIN)


class PowersOfTwo(BaseScene):
    """Base 10 -> base 2 by repeatedly subtracting the largest power of 2 that fits."""

    def __init__(self, number, **kwargs):
        self.number = number
        super().__init__(f"{number}-B10_to_B2-powers", **kwargs)

    def construct(self):
        n = int(normalize(self.number, 10))
        steps = power_of_two_steps(n)
        exponents = [k for _, k, _ in steps]
        binary = format(n, "b")

        title = Text("décomposition en puissances de 2").scale(.7)
        result = VGroup(Tex(rf"({n})_{{10}}"), Tex("="), Tex(rf"({binary})_2")).arrange(RIGHT)

        if n == 0:
            note = Text("0 ne contient aucune puissance de 2").scale(LABEL_SCALE)
            content = VGroup(title, note, result).arrange(DOWN, buff=.7)
            fit(content)
            if self.animated:
                self.play(FadeIn(title))
                self.play(FadeIn(note))
                self.play(Write(result))
                self.wait(2)
            else:
                self.add(content)
                self.wait()
            return

        top = exponents[0]
        # Where the list stops: the next power is already larger than n.
        bound = Tex(
            rf"2^{{{top}}} = {2 ** top} \le {n} < {2 ** (top + 1)} = 2^{{{top + 1}}}",
            t2c={f"2^{{{top}}}": POWER_COLOR, f"2^{{{top + 1}}}": POWER_COLOR},
        ).scale(.8)
        headers, values, bits, boxes = powers_table(top, exponents)
        table = VGroup(headers, values, bits, *boxes.values())

        rule = Text("on soustrait la plus grande puissance de 2 possible").scale(LABEL_SCALE).set_color(GREY_A)
        rows = subtraction_rows(steps)
        sums = decomposition(n, exponents)

        content = VGroup(
            VGroup(title, bound).arrange(DOWN, buff=.25),
            table,
            VGroup(rule, rows).arrange(DOWN, buff=.4),
            sums,
            result,
        ).arrange(DOWN, buff=.55)
        fit(content)

        if not self.animated:
            self.add(content)
            self.wait()
            return

        # 1. The powers of 2, from 2^0 up to the largest one that is not above n.
        self.play(FadeIn(title))
        self.play(LaggedStart(*[
            FadeIn(VGroup(h, v), shift=DOWN * .2) for h, v in reversed(list(zip(headers, values)))
        ], lag_ratio=.15))
        self.play(Write(bound))

        # 2. Subtract the largest power that fits, keep its exponent, repeat on what is left.
        self.play(FadeIn(rule))
        column = {k: i for i, k in enumerate(range(top, -1, -1))}
        speed = 1
        for i, (row, k) in enumerate(zip(rows, exponents)):
            c = column[k]
            left = row[0]
            if i == 0:
                self.play(FadeIn(left), run_time=1 / speed)
            else:
                self.play(TransformFromCopy(rows[i - 1][4], left), run_time=1 / speed)
            self.play(ShowCreation(boxes[k]), Indicate(values[c], color=PICK_COLOR), run_time=1 / speed)
            self.play(FadeIn(row[1]), TransformFromCopy(values[c], row[2]), run_time=1 / speed)
            self.play(FadeIn(row[3]), FadeIn(row[4]), run_time=1 / speed)
            self.play(FadeIn(row[5]), TransformFromCopy(headers[c], row[6]), FadeIn(bits[c], shift=DOWN * .2),
                      run_time=1 / speed)
            speed += .5
        self.play(Indicate(rows[-1][4]))

        # 3. The kept powers add up to n.
        line1, line2 = sums
        self.play(FadeIn(line1[:2]))
        self.play(*[
            TransformFromCopy(row[6], term) for row, term in zip(rows, line1[2][::2])
        ], FadeIn(line1[2][1::2]))
        self.play(FadeIn(line2[0]), TransformFromCopy(line1[2], line2[1]))

        # 4. Every power that was not used gets a 0, and the bits are the answer.
        zeros = [b for b, k in zip(bits, range(top, -1, -1)) if k not in exponents]
        if zeros:
            self.play(LaggedStart(*[FadeIn(z, shift=DOWN * .2) for z in zeros], lag_ratio=.1))
        self.play(FadeIn(result[:2]), TransformFromCopy(bits, result[2]))
        self.wait(2)
