"""Signed integers in binary: sign-magnitude and two's complement, on a fixed width."""
from manimlib import *

from basemath import (
    SIGN_MAGNITUDE, add_one, check_fits, from_signed, invert_bits, parse_signed_int, to_signed,
)
from scenes.base import BaseScene

COL = .55          # horizontal distance between bit columns
ROW = .85          # vertical distance between rows of bits
LABEL_SCALE = .5
# Sign-magnitude: colours the sign bit. Two's complement: only the decoding scene uses it,
# for the top bit's negative weight -2^(n-1); that bit is not a sign flag.
SIGN_COLOR = RED
CARRY_COLOR = YELLOW

TITLES = {SIGN_MAGNITUDE: "signe et valeur absolue", "c2": "complément à 2"}


def file_safe(number):
    """Output names must not start with '-' (and '-' is our separator): -6 -> m6."""
    s = str(number).strip()
    return "m" + s[1:] if s.startswith("-") else s.lstrip("+")


def bit_row(pattern, y=0, start_col=0):
    """One Tex per bit, placed on the shared column grid."""
    return VGroup(*[
        Tex(b).move_to([(start_col + i) * COL, y, 0]) for i, b in enumerate(pattern)
    ])


def side_label(text, row, x):
    return Text(text).scale(LABEL_SCALE).move_to([x, row.get_center()[1], 0], aligned_edge=LEFT)


def title_block(representation, bits):
    return VGroup(
        Text(TITLES[representation]).scale(.7),
        Text(f"sur {bits} bits").scale(LABEL_SCALE).set_color(GREY_B),
    ).arrange(DOWN, buff=.15)


def fit(content):
    content.set_max_width(FRAME_WIDTH - 1).set_max_height(FRAME_HEIGHT - .6).move_to(ORIGIN)


class SignedToBinary(BaseScene):
    """Decimal integer -> bit pattern in sign-magnitude or two's complement."""

    def __init__(self, number, representation, bits, **kwargs):
        self.number = number
        self.representation = representation
        self.bits = bits
        super().__init__(f"{file_safe(number)}-B10_to_B2-{representation}-{bits}bits", **kwargs)

    def construct(self):
        n, rep, bits = parse_signed_int(self.number), self.representation, self.bits
        check_fits(n, rep, bits)
        pattern = to_signed(n, rep, bits)

        title = title_block(rep, bits)
        magnitude = Tex(rf"\lvert {n} \rvert = {abs(n)} = ({format(abs(n), 'b')})_2")
        label_x = bits * COL + .3

        steps = []  # (mobjects to show, label) in order, built top to bottom
        carry_marks, carry_columns = VGroup(), []
        y = 0
        if rep == SIGN_MAGNITUDE:
            mag_row = bit_row(pattern[1:], y, start_col=1)
            steps.append((mag_row, side_label(f"|{n}| sur {bits - 1} bits", mag_row, label_x)))
            y -= ROW * 1.3
            final = bit_row(pattern, y)
            final[0].set_color(SIGN_COLOR)
            mag_brace = Brace(final[1:], DOWN, buff=.15)
            mag_text = Text("valeur absolue").scale(LABEL_SCALE).next_to(mag_brace, DOWN, buff=.1)
            # A brace under a single bit is too small to read, so the sign just gets a label.
            sign_text = Text("signe " + ("−" if n < 0 else "+")).scale(LABEL_SCALE).set_color(SIGN_COLOR)
            sign_text.next_to(mag_text, LEFT, buff=.4).match_y(mag_text)
            steps.append((VGroup(final, sign_text, mag_brace, mag_text),
                          side_label("on ajoute le bit de signe", final, label_x)))
            grid = VGroup(*[m for step in steps for m in step])
            animate_steps = self.play_sign_magnitude
        else:
            first = bit_row(format(abs(n), "b").zfill(bits), y)
            if n >= 0:
                steps.append((first, side_label(f"{n} sur {bits} bits", first, label_x)))
                note = Text("positif : même écriture qu'en binaire naturel").scale(LABEL_SCALE) \
                    .next_to(first, DOWN, buff=.5, aligned_edge=LEFT)
                steps.append((note, VGroup()))
                final = first
            else:
                steps.append((first, side_label(f"|{n}| sur {bits} bits", first, label_x)))
                y -= ROW
                inverted_bits = invert_bits(format(abs(n), "b").zfill(bits))
                inverted = bit_row(inverted_bits, y)
                steps.append((inverted, side_label("on inverse les bits (complément à 1)", inverted, label_x)))
                y -= ROW
                plus = VGroup(Tex("+").move_to([-COL, y, 0]), Tex("1").move_to([(bits - 1) * COL, y, 0]))
                steps.append((plus, side_label("on ajoute 1", plus, label_x)))
                _, carries = add_one(inverted_bits)
                # A carry into column i is written small above column i of the inverted row
                # (the carry into the last column is the +1 itself, so it is not repeated).
                carry_columns = [i for i in range(bits - 1) if carries[i]]
                carry_marks = VGroup(*[
                    Tex("1").scale(.5).set_color(CARRY_COLOR).move_to([i * COL, inverted.get_top()[1] + .2, 0])
                    for i in carry_columns
                ])
                line = Line([-COL * 1.4, y - ROW / 2, 0], [(bits - .5) * COL, y - ROW / 2, 0])
                y -= ROW
                final = bit_row(pattern, y)
                steps.append((VGroup(line, final), side_label("complément à 2", final, label_x)))
            # The carries are part of the grid so they move with it, but appear one by one.
            grid = VGroup(*[m for step in steps for m in step], carry_marks)
            animate_steps = self.play_twos_complement
        self.carries = (carry_marks, carry_columns)

        result = Tex(rf"({n})_{{10}} = ({pattern})_2")
        content = VGroup(title, magnitude, grid, result).arrange(DOWN, buff=.6)
        fit(content)

        if not self.animated:
            self.add(content)
            self.wait()
            return

        self.play(FadeIn(title))
        self.play(Write(magnitude))
        animate_steps(steps, final)
        self.play(Write(result))
        self.wait(2)

    def play_sign_magnitude(self, steps, final):
        (mag_row, mag_label), (final_group, final_label) = steps
        self.play(FadeIn(mag_row, shift=DOWN * .2), FadeIn(mag_label))
        self.play(TransformFromCopy(mag_row, final_group[0][1:]), FadeIn(final_label))
        self.play(FadeIn(final_group[0][0], scale=1.5))
        self.play(*[FadeIn(m) for m in final_group[1:]], Indicate(final_group[0][0], color=SIGN_COLOR))

    def play_twos_complement(self, steps, final):
        first, first_label = steps[0]
        self.play(FadeIn(first, shift=DOWN * .2), FadeIn(first_label))
        if len(steps) == 2:  # positive: nothing to do
            self.play(FadeIn(steps[1][0]))
            return
        (inverted, inv_label), (plus, plus_label), (line_and_final, final_label) = steps[1:]
        self.play(
            LaggedStart(*[TransformFromCopy(a, b) for a, b in zip(first, inverted)], lag_ratio=.1),
            FadeIn(inv_label),
        )
        self.play(FadeIn(plus), FadeIn(plus_label), ShowCreation(line_and_final[0]))
        carry_marks, carry_columns = self.carries
        marks = dict(zip(carry_columns, carry_marks))
        # Add column by column from the right; a carry appears above the next column.
        for i in reversed(range(len(final))):
            anims = [FadeIn(final[i]), Indicate(inverted[i])]
            if i - 1 in marks:
                anims.append(FadeIn(marks[i - 1], shift=LEFT * .2))
            self.play(*anims, run_time=.5)
        self.play(FadeIn(final_label))


class BinaryToSigned(BaseScene):
    """Bit pattern -> decimal integer, read as sign-magnitude or two's complement."""

    def __init__(self, pattern, representation, **kwargs):
        self.pattern = str(pattern)
        self.representation = representation
        super().__init__(f"{pattern}-B2_to_B10-{representation}", **kwargs)

    def construct(self):
        pattern, rep = self.pattern, self.representation
        n = from_signed(pattern, rep)
        bits = len(pattern)

        title = title_block(rep, bits)
        row = bit_row(pattern)
        row[0].set_color(SIGN_COLOR)

        # Weight of each column; in two's complement the top bit counts negatively.
        weights = [2 ** (bits - 1 - i) for i in range(bits)]
        if rep == SIGN_MAGNITUDE:
            heads = [Text("signe").scale(.4).set_color(SIGN_COLOR)] + \
                    [Tex(f"2^{{{bits - 1 - i}}}").scale(.6) for i in range(1, bits)]
        else:
            weights[0] = -weights[0]
            heads = [Tex(f"-2^{{{bits - 1}}}").scale(.6).set_color(SIGN_COLOR)] + \
                    [Tex(f"2^{{{bits - 1 - i}}}").scale(.6) for i in range(1, bits)]
        heads = VGroup(*heads)
        for head, bit in zip(heads, row):
            head.next_to(bit, UP, buff=.35)

        counted = [i for i in range(bits) if pattern[i] == "1" and (rep != SIGN_MAGNITUDE or i > 0)]
        terms = [str(weights[i]) for i in counted] or ["0"]
        total = sum(weights[i] for i in counted)
        if rep == SIGN_MAGNITUDE:
            sum_tex = Tex(" + ".join(terms) + f" = {total}")
            sign_word = "négatif" if pattern[0] == "1" else "positif"
            sign_line = Tex(rf"\text{{bit de signe }} {pattern[0]} \Rightarrow \text{{{sign_word}}} : {n}")
            steps = VGroup(sum_tex, sign_line).arrange(DOWN, buff=.4)
        else:
            sum_tex = Tex(" + ".join(terms).replace("+ -", "- ") + f" = {total}")
            steps = VGroup(sum_tex)

        result = Tex(rf"({pattern})_2 = ({n})_{{10}}")
        content = VGroup(title, VGroup(heads, row), steps, result).arrange(DOWN, buff=.6)
        fit(content)

        if not self.animated:
            self.add(content)
            self.wait()
            return

        self.play(FadeIn(title))
        self.play(Write(row))
        self.play(LaggedStart(*[FadeIn(h, shift=DOWN * .2) for h in heads], lag_ratio=.1))
        for i in counted:
            self.play(Indicate(row[i]), Indicate(heads[i]), run_time=.5)
        self.play(Write(steps[0]))
        if rep == SIGN_MAGNITUDE:
            self.play(Indicate(row[0], color=SIGN_COLOR), Indicate(heads[0], color=SIGN_COLOR))
            self.play(Write(steps[1]))
        self.play(Write(result))
        self.wait(2)
