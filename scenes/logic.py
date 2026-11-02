"""Bitwise AND / OR / XOR of two numbers, shown column by column with a truth table."""
from manimlib import *

from basemath import normalize, to_base, to_binary
from scenes.base import BaseScene

# name -> (LaTeX operator, on-screen label, bit function)
OPERATIONS = {
    "AND": (r"\land", "ET", lambda a, b: a & b),
    "OR": (r"\lor", "OU", lambda a, b: a | b),
    "XOR": (r"\oplus", "XOR", lambda a, b: a ^ b),
}


def create_truth_table(headers, rows, cell_w=1.2, cell_h=.6, font_size=32):
    """Grid of cells: table[0] is the header row, table[r][c][1] the text of a cell."""

    def make_row(values):
        row = VGroup()
        for val in values:
            rect = Rectangle(width=cell_w, height=cell_h, color=GREY, fill_opacity=1, fill_color=BLACK)
            text = Tex(val, color=WHITE, font_size=font_size).move_to(rect.get_center())
            row.add(VGroup(rect, text))
        return row.arrange(RIGHT, buff=0)

    return VGroup(make_row(headers), *[make_row(r) for r in rows]).arrange(DOWN, buff=0)


class LogicScene(BaseScene):
    has_table = True

    def __init__(self, number1, number2, base, operation, **kwargs):
        if operation not in OPERATIONS:
            raise ValueError(f"Unsupported operation {operation!r}. Use one of {', '.join(OPERATIONS)}.")
        self.number1 = number1
        self.number2 = number2
        self.base = base
        self.operation = operation
        super().__init__(f"{operation}{number1}-{number2}-B{base}", **kwargs)

    def construct(self):
        base = self.base
        symbol, label, op = OPERATIONS[self.operation]
        num1 = normalize(self.number1, base)
        num2 = normalize(self.number2, base)
        show_in_base = base != 2

        rows = [[a, b, op(a, b)] for a in (0, 1) for b in (0, 1)]
        table = create_truth_table(
            headers=["A", "B", f"A {symbol} B"],
            rows=[[str(v) for v in row] for row in rows],
        ).to_edge(DR + UP)
        if self.animated or self.show_table:
            self.add(table)

        bin1 = to_binary(num1, base)
        bin2 = to_binary(num2, base)
        width = max(len(bin1), len(bin2))
        bin1, bin2 = bin1.zfill(width), bin2.zfill(width)
        bin_result = ''.join(str(op(int(a), int(b))) for a, b in zip(bin1, bin2))

        if show_in_base:
            main_tex = Tex(f"({num1})_{{{base}}} {symbol} ({num2})_{{{base}}}").to_edge(UP)
            self.add(main_tex)
            # Glyph counts of "(num1)_{base}" and "(num2)_{base}" inside main_tex.
            len_1 = len(num1 + str(base)) + 2
            len_2 = len(num2 + str(base)) + 2

        bin1_tex = VGroup(*[Tex(c) for c in bin1]).arrange(RIGHT, buff=.1)
        bin2_tex = VGroup(*[Tex(c) for c in bin2]).arrange(RIGHT, buff=.1).next_to(bin1_tex, DOWN * 2)

        if show_in_base:
            equ = VGroup(
                VGroup(main_tex[:len_1].copy(), Tex("="), bin1_tex.copy()).arrange(RIGHT),
                VGroup(main_tex[-len_2:].copy(), Tex("="), bin2_tex.copy()).arrange(RIGHT),
            ).arrange(RIGHT * 2).next_to(main_tex, DOWN * 2).scale(.85)

        op_label = Text(label).next_to(bin1_tex, LEFT + DOWN * .7).scale(.7)
        line = Line(bin2_tex.get_right() + DOWN * .45, bin2_tex.get_left() + DOWN * .45)
        result = VGroup(*[Tex(c) for c in bin_result]).arrange(RIGHT, buff=.1).next_to(bin2_tex, DOWN * 2)

        if show_in_base:
            result_in_base = Tex(f"({to_base(int(bin_result, 2), base)})_{{{base}}}").next_to(result, DOWN * 2)

        if not self.animated:
            if show_in_base:
                self.add(equ)
            self.add(bin1_tex, bin2_tex, op_label, line, result)
            if show_in_base:
                self.add(result_in_base)
            self.wait()
            return

        if show_in_base:
            self.play(
                TransformMatchingParts(main_tex[:len_1].copy(), equ[0][0]),
                TransformMatchingParts(main_tex[-len_2:].copy(), equ[1][0]),
            )
            self.play(FadeIn(equ[0][1:]))
            self.play(FadeIn(equ[1][1:]))
            self.play(
                TransformMatchingShapes(equ[0][-1].copy(), bin1_tex),
                TransformMatchingShapes(equ[1][-1].copy(), bin2_tex),
                FadeIn(op_label),
            )
        else:
            self.play(FadeIn(bin1_tex), FadeIn(bin2_tex), FadeIn(op_label))

        self.play(Write(line))

        for i in reversed(range(width)):
            row = table[2 * int(bin1[i]) + int(bin2[i]) + 1]
            self.play(
                Indicate(bin1_tex[i]),
                Indicate(bin2_tex[i]),
                FadeIn(result[i]),
                *[Indicate(cell[1]) for cell in row],
            )
        if show_in_base:
            self.play(Write(result_in_base))

        if not self.show_table:
            self.play(FadeOut(table))
