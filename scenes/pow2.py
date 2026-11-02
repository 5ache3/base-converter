"""Conversions between power-of-two bases (2, 4, 8, 16) via binary digit groups."""
from manimlib import *

from basemath import (
    DIGITS, GROUP_SIZE, POW2_BASES,
    bits_to_digit, digit_bits, digit_value, normalize,
)
from scenes.base import BaseScene

# Horizontal spacing between digits once they are spread out over their bit groups.
DIGIT_SPREAD = {2: .3, 4: .3, 8: .7, 16: .9}


def validate_pow2_base(*bases):
    for base in bases:
        if not isinstance(base, int):
            raise ValueError("base must be an integer")
        if base not in POW2_BASES:
            raise ValueError("bases must be powers of 2 (2, 4, 8, 16)")


def binary_lookup_table():
    """Side table of hex digits and their 4-bit binary form, plus its frame.

    Row k + 1 is the digit with value k (row 0 is the title).
    """
    table = VGroup(
        Text("nombres en binaire :"),
        *[
            VGroup(Tex(DIGITS[v]), Tex("="), Tex(f"{v:04b}")).arrange(RIGHT * 1.25)
            for v in range(16)
        ],
    ).arrange(DOWN).to_corner(RIGHT).scale(.65).shift(RIGHT).set_opacity(.7)
    box = SurroundingRectangle(table, color=WHITE, stroke_opacity=.7)
    return table, box


def indicate_row(table, value):
    row = table[value + 1]
    return Indicate(row[0]), Indicate(row[2])


class Pow2Scene(BaseScene):
    has_table = True

    def __init__(self, number, from_base, to_base, **kwargs):
        self.number = number
        self.from_base = from_base
        self.to_base = to_base
        super().__init__(f"{number}-B{from_base}_to_B{to_base}", **kwargs)

    def add_lookup_table(self):
        self.table, self.table_box = binary_lookup_table()
        if self.animated or self.show_table:
            self.add(self.table, self.table_box)

    def hide_lookup_table(self):
        self.play(FadeOut(VGroup(self.table, self.table_box)))


class FromBase2(Pow2Scene):
    """Binary -> base 2^k by grouping bits from the right."""

    def __init__(self, number, base, **kwargs):
        super().__init__(number, 2, base, **kwargs)

    def construct(self):
        base = self.to_base
        validate_pow2_base(base)
        num_str = normalize(self.number, 2)
        group_size = GROUP_SIZE[base]

        self.add_lookup_table()

        bits = VGroup(*[Tex(c) for c in num_str]).arrange(RIGHT, buff=.1).to_edge(UP).shift(LEFT + DOWN)

        # Groups are built right to left, then flipped back to reading order.
        # (The bits inside each group stay in right-to-left order.)
        rev_bits = bits[::-1]
        grouped_bits = VGroup(*[
            VGroup(*[b.copy() for b in rev_bits[i:i + group_size]])
            for i in range(0, len(num_str), group_size)
        ])[::-1]
        grouped_bits.arrange(RIGHT, buff=.3).move_to(bits.get_center()).shift(DOWN * 2)

        labels_group = VGroup(*[
            Tex(bits_to_digit(''.join(b.get_string() for b in group)[::-1]))
            .move_to(group.get_center() + DOWN * .75)
            for group in grouped_bits
        ])

        result = VGroup(*[c.copy() for c in labels_group]).arrange(RIGHT).next_to(labels_group, DOWN * 1.5)

        main_result = VGroup(
            VGroup(Tex("("), bits.copy(), Tex(")_{2}")).arrange(RIGHT, buff=.1),
            Tex("="),
            VGroup(Tex("("), result.copy(), Tex(f")_{{{base}}}")).arrange(RIGHT, buff=.1),
        ).arrange(RIGHT).move_to(ORIGIN).shift(DOWN * 2.5 + LEFT)

        if not self.animated:
            self.add(grouped_bits, labels_group, main_result)
            self.wait()
            return

        n_groups = len(grouped_bits)
        self.play(Write(bits))
        self.play(*[
            TransformMatchingParts(rev_bits[i * group_size:(i + 1) * group_size], grouped_bits[::-1][i])
            for i in range(n_groups)
        ])
        for label, group in zip(labels_group, grouped_bits):
            self.play(
                FadeIn(label), Indicate(group),
                *indicate_row(self.table, digit_value(label.get_string())),
            )
        self.play(TransformMatchingParts(labels_group.copy(), result))
        self.play(
            TransformMatchingParts(result, main_result[2][1]),
            FadeIn(VGroup(main_result[:2], main_result[2][0], main_result[2][2])),
        )

        if self.show_table:
            self.play(FadeOut(VGroup(grouped_bits, labels_group)), main_result.animate.move_to(ORIGIN + LEFT))
        else:
            self.hide_lookup_table()
            self.play(FadeOut(VGroup(grouped_bits, labels_group)), main_result.animate.move_to(ORIGIN))


class ToBase2(Pow2Scene):
    """Base 2^k -> binary by expanding each digit into k bits."""

    def __init__(self, number, base, **kwargs):
        super().__init__(number, base, 2, **kwargs)

    def construct(self):
        base = self.from_base
        validate_pow2_base(base)
        num_str = normalize(self.number, base)

        self.add_lookup_table()

        number_tex = VGroup(*[Tex(c) for c in num_str]).arrange(RIGHT, buff=.1).to_edge(UP) \
            .shift(DOWN + LEFT * (self.animated or self.show_table))
        spread = VGroup(*[Tex(c) for c in num_str]).arrange(RIGHT, buff=DIGIT_SPREAD[base]) \
            .next_to(number_tex, DOWN * 2)
        bin_num = VGroup(*[
            Tex(digit_bits(digit_value(c), base)).next_to(spread[i], DOWN)
            for i, c in enumerate(num_str)
        ])
        result = VGroup(
            VGroup(Tex("("), Tex(num_str), Tex(f")_{{{base}}}")).arrange(RIGHT, buff=.1),
            Tex("="),
            VGroup(Tex("("), VGroup(*[c.copy() for c in bin_num]).arrange(RIGHT, buff=.15), Tex(")_{2}"))
            .arrange(RIGHT, buff=.1),
        ).arrange(RIGHT).next_to(bin_num, DOWN * 2)

        if not self.animated:
            self.add(number_tex, spread, bin_num, result)
            self.wait()
            return

        self.play(Write(number_tex))
        self.play(TransformMatchingParts(number_tex, spread))
        for i, c in enumerate(num_str):
            self.play(FadeIn(bin_num[i]), Indicate(spread[i]), *indicate_row(self.table, digit_value(c)))
        self.play(
            TransformMatchingParts(bin_num.copy(), result[2][1]),
            FadeIn(VGroup(result[:2], result[2][0], result[2][-1])),
        )

        if self.show_table:
            self.play(FadeOut(VGroup(spread, bin_num)))
        else:
            self.hide_lookup_table()
            self.play(FadeOut(VGroup(spread, bin_num)), result.animate.move_to(ORIGIN))


class InterBase2(Pow2Scene):
    """Base 2^j -> base 2^k, going through binary."""

    def construct(self):
        from_base, to_base = self.from_base, self.to_base
        validate_pow2_base(from_base, to_base)
        str_num = normalize(self.number, from_base)
        group_size = GROUP_SIZE[to_base]

        num_tex = VGroup(*[Tex(c) for c in str_num]).arrange(RIGHT, buff=.1).to_edge(UP) \
            .shift(DOWN + LEFT * (self.animated or self.show_table))
        num_tex_sep = VGroup(*[Tex(c) for c in str_num]).arrange(RIGHT, buff=DIGIT_SPREAD[from_base]) \
            .next_to(num_tex, DOWN * 2)

        digit_bit_strings = [digit_bits(digit_value(c), from_base) for c in str_num]
        bits = VGroup(*[
            Tex(s).next_to(num_tex_sep[i], DOWN) for i, s in enumerate(digit_bit_strings)
        ])
        all_bits = ''.join(digit_bit_strings)
        bits2 = VGroup(*[Tex(c) for c in all_bits]).arrange(RIGHT, buff=.1).next_to(bits, DOWN * 2)

        # Regroup the bits from the right into groups for the target base.
        rev = all_bits[::-1]
        groups = [rev[i:i + group_size][::-1] for i in range(0, len(rev), group_size)][::-1]

        bits2_sep = VGroup(*[Tex(g) for g in groups]).arrange(RIGHT).move_to(bits2.get_center())
        target_group = VGroup(*[
            Tex(bits_to_digit(g)).next_to(bits2_sep[i], DOWN) for i, g in enumerate(groups)
        ])

        bits_2 = VGroup(*[
            VGroup(*[Tex(c) for c in s]).arrange(RIGHT, buff=.05).next_to(num_tex_sep[i], DOWN)
            for i, s in enumerate(digit_bit_strings)
        ])
        bits2_2 = VGroup(*[
            VGroup(*[Tex(c) for c in g]).arrange(RIGHT, buff=.05) for g in groups
        ]).arrange(RIGHT).move_to(bits2_sep.get_center())

        result = VGroup(
            VGroup(Tex("("), num_tex.copy(), Tex(f")_{{{from_base}}}")).arrange(RIGHT, buff=.1),
            Tex("="),
            VGroup(
                Tex("("),
                VGroup(*[Tex(c.get_string()) for c in target_group]).arrange(RIGHT, buff=.1),
                Tex(f")_{{{to_base}}}"),
            ).arrange(RIGHT, buff=.1),
        ).arrange(RIGHT).next_to(target_group, DOWN * 2)

        self.add_lookup_table()

        if not self.animated:
            self.add(num_tex, num_tex_sep, bits, bits2_sep, target_group, result)
            self.wait()
            return

        self.play(Write(num_tex))
        self.play(TransformMatchingShapes(num_tex, num_tex_sep))
        for i, c in enumerate(str_num):
            self.play(FadeIn(bits_2[i]), Indicate(num_tex_sep[i]), *indicate_row(self.table, digit_value(c)))

        self.play(TransformMatchingParts(VGroup(*bits_2).copy(), VGroup(*bits2_2)))

        for i, label in enumerate(target_group):
            self.play(
                FadeIn(label), Indicate(bits2_2[i]),
                *indicate_row(self.table, digit_value(label.get_string())),
            )

        self.play(
            TransformMatchingShapes(target_group.copy(), result[2][1]),
            FadeIn(VGroup(result[:2], result[2][0], result[2][2])),
        )
        if not self.show_table:
            self.hide_lookup_table()
