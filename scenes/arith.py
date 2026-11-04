"""Binary addition (with carries) and long multiplication (shift and add), done on paper."""
from manimlib import *

from basemath import add_rows, column_bits_to_str, normalize, partial_products, to_base, to_binary
from scenes.base import BaseScene

COL = .55            # horizontal distance between columns
ROW = .8             # vertical distance between rows
CARRY_COLOR = YELLOW
LABEL_SCALE = .45

SYMBOLS = {"ADD": "+", "MUL": r"\times"}
ADD_RULES = ["0 + 0 = 0", "0 + 1 = 1", "1 + 1 = 10", "1 + 1 + 1 = 11"]  # indexed by number of 1s
MUL_RULES = [r"0 \times 0 = 0", r"0 \times 1 = 0", r"1 \times 0 = 0", r"1 \times 1 = 1"]


def column_x(col):
    """Columns are numbered from the right (0 = units)."""
    return -col * COL


def digit_row(digits, y, shift=0):
    """Right-aligned digits; returns (VGroup, {column: mobject})."""
    by_col = {}
    for j, d in enumerate(digits):
        col = len(digits) - 1 - j + shift
        by_col[col] = Tex(d).move_to([column_x(col), y, 0])
    return VGroup(*by_col.values()), by_col


def carry_marks(carries, y):
    """Small carry digits above their column (only non-zero carries)."""
    by_col = {
        col: Tex(str(c)).scale(.5).set_color(CARRY_COLOR).move_to([column_x(col), y, 0])
        for col, c in enumerate(carries) if c
    }
    return VGroup(*by_col.values()), by_col


def rules_box(sections):
    """Side box listing the bit rules; returns (group, {section: [rule mobjects]})."""
    parts, rules = VGroup(), {}
    for title, lines in sections:
        rules[title] = [Tex(line).scale(.7) for line in lines]
        parts.add(VGroup(Text(title).scale(.45), *rules[title]).arrange(DOWN, buff=.2))
    parts.arrange(DOWN, buff=.45)
    box = SurroundingRectangle(parts, color=WHITE, buff=.25, stroke_opacity=.7)
    return VGroup(parts, box), rules


class ArithScene(BaseScene):
    has_table = True

    def __init__(self, number1, number2, base, operation, **kwargs):
        if operation not in SYMBOLS:
            raise ValueError(f"Unsupported operation {operation!r}. Use ADD or MUL.")
        self.number1, self.number2 = number1, number2
        self.base, self.operation = base, operation
        super().__init__(f"{operation}{number1}-{number2}-B{base}", **kwargs)

    def construct(self):
        base, op = self.base, self.operation
        num1, num2 = normalize(self.number1, base), normalize(self.number2, base)
        bin1, bin2 = to_binary(num1, base), to_binary(num2, base)
        symbol = SYMBOLS[op]

        header = VGroup()
        if base != 2:
            header = VGroup(
                Tex(rf"({num1})_{{{base}}} {symbol} ({num2})_{{{base}}}"),
                VGroup(
                    Tex(rf"({num1})_{{{base}}} = ({bin1})_2"),
                    Tex(rf"({num2})_{{{base}}} = ({bin2})_2"),
                ).arrange(RIGHT, buff=1).scale(.8),
            ).arrange(DOWN, buff=.4)

        if op == "ADD":
            grid, plan = self.build_addition(bin1, bin2)
            rules = [("addition", ADD_RULES)]
        else:
            grid, plan = self.build_multiplication(bin1, bin2)
            rules = [("multiplication", MUL_RULES), ("addition", ADD_RULES)]

        value = int(bin1, 2) + int(bin2, 2) if op == "ADD" else int(bin1, 2) * int(bin2, 2)
        result_bits = format(value, "b")
        if base == 2:
            final = Tex(rf"({bin1})_2 {symbol} ({bin2})_2 = ({result_bits})_2")
        else:
            final = Tex(rf"({num1})_{{{base}}} {symbol} ({num2})_{{{base}}} = ({result_bits})_2"
                        rf" = ({to_base(value, base)})_{{{base}}}")

        table, rule_mobs = rules_box(rules)
        table_shown = self.animated or self.show_table
        calc = VGroup(*([header] if base != 2 else []), grid, final).arrange(DOWN, buff=.6)
        calc.set_max_width(FRAME_WIDTH * (.6 if table_shown else .9)).set_max_height(FRAME_HEIGHT - .6)
        if table_shown:
            table.set_max_height(FRAME_HEIGHT - .6).to_edge(RIGHT, buff=.4)
            calc.move_to(LEFT * 1.8)
            self.add(table)
        else:
            calc.move_to(ORIGIN)

        if not self.animated:
            self.add(calc)
            self.wait()
            return

        self.rule_mobs = rule_mobs
        if len(header):
            self.play(Write(header[0]))
            self.play(FadeIn(header[1]))
        plan()
        self.play(Write(final))
        if not self.show_table:
            self.play(FadeOut(table))
        self.wait(2)

    def indicate_rule(self, section, index):
        rules = self.rule_mobs.get(section, [])
        return [Indicate(rules[index])] if 0 <= index < len(rules) else []

    # --- addition -----------------------------------------------------------

    def build_addition(self, bin1, bin2):
        result, carries = add_rows([bin1, bin2])
        width = len(result)
        row1, cols1 = digit_row(bin1, 0)
        row2, cols2 = digit_row(bin2, -ROW)
        plus = Tex("+").move_to([column_x(width), -ROW, 0])
        line = Line([column_x(width) - COL / 2, -1.5 * ROW, 0], [COL / 2, -1.5 * ROW, 0])
        res_row, res_cols = digit_row(column_bits_to_str(result).lstrip("0") or "0", -2 * ROW)
        marks, mark_cols = carry_marks(carries, .6 * ROW)
        label = Text("retenues").scale(LABEL_SCALE).set_color(CARRY_COLOR) \
            .move_to([column_x(width + 1.5), .6 * ROW, 0])
        grid = VGroup(row1, row2, plus, line, res_row, marks, *([label] if len(marks) else []))

        def plan():
            self.play(FadeIn(row1), FadeIn(row2), FadeIn(plus))
            self.play(ShowCreation(line), *([FadeIn(label)] if len(marks) else []))
            for col in range(width):
                ones = int(cols1[col].get_string() if col in cols1 else 0) \
                    + int(cols2[col].get_string() if col in cols2 else 0) + carries[col]
                anims = [Indicate(m) for m in (cols1.get(col), cols2.get(col), mark_cols.get(col)) if m]
                if col in res_cols:
                    anims.append(FadeIn(res_cols[col]))
                if col + 1 in mark_cols:
                    anims.append(FadeIn(mark_cols[col + 1], shift=LEFT * .2))
                self.play(*anims, *self.indicate_rule("addition", ones), run_time=.6)

        return grid, plan

    # --- multiplication -----------------------------------------------------

    def build_multiplication(self, bin1, bin2):
        partials = partial_products(bin1, bin2)
        result, carries = add_rows([digits + "0" * shift for _, digits, shift in partials])
        width = max(len(result), len(bin1), len(bin2))

        row1, cols1 = digit_row(bin1, 0)
        row2, cols2 = digit_row(bin2, -ROW)
        times = Tex(r"\times").move_to([column_x(width), -ROW, 0])
        line1 = Line([column_x(width) - COL / 2, -1.5 * ROW, 0], [COL / 2, -1.5 * ROW, 0])

        carry_y = -2.1 * ROW
        top = -2.7 * ROW
        partial_rows, partial_cols, partial_labels = [], [], []
        for i, (bit, digits, shift) in enumerate(partials):
            y = top - i * ROW
            row, cols = digit_row(digits, y, shift)
            if bit == "0":
                row.set_color(GREY_B)
            partial_rows.append(row)
            partial_cols.append(cols)
            partial_labels.append(
                Tex(rf"\times {bit}").scale(.55).set_color(GREY_B).move_to([COL * 1.6, y, 0])
            )
        last_y = top - (len(partials) - 1) * ROW
        plus = Tex("+").move_to([column_x(width), last_y, 0]) if len(partials) > 1 else VGroup()
        line2 = Line([column_x(width) - COL / 2, last_y - ROW / 2, 0], [COL / 2, last_y - ROW / 2, 0])
        res_row, res_cols = digit_row(column_bits_to_str(result).lstrip("0") or "0", last_y - ROW)
        marks, mark_cols = carry_marks(carries, carry_y)
        label = Text("retenues").scale(LABEL_SCALE).set_color(CARRY_COLOR) \
            .move_to([column_x(width + 1.5), carry_y, 0])

        grid = VGroup(row1, row2, times, line1, *partial_rows, *partial_labels, plus, line2, res_row,
                      marks, *([label] if len(marks) else []))

        def plan():
            self.play(FadeIn(row1), FadeIn(row2), FadeIn(times))
            self.play(ShowCreation(line1))
            # One partial product per multiplier bit: copy the multiplicand (x1) or zeros (x0), shifted.
            for i, (bit, _, _) in enumerate(partials):
                make = TransformFromCopy(row1, partial_rows[i]) if bit == "1" else FadeIn(partial_rows[i])
                self.play(Indicate(cols2[i]), make, FadeIn(partial_labels[i]),
                          *[Indicate(self.rule_mobs["multiplication"][k]) for k in self.mul_rule_rows(bit)])
            if len(partials) > 1:
                self.play(FadeIn(plus), ShowCreation(line2), *([FadeIn(label)] if len(marks) else []))
            else:
                self.play(ShowCreation(line2))
            # Then add the partial products column by column.
            for col in range(len(result)):
                column = [cols[col] for cols in partial_cols if col in cols]
                ones = sum(int(m.get_string()) for m in column) + carries[col]
                anims = [Indicate(m) for m in column]
                if col in mark_cols:
                    anims.append(Indicate(mark_cols[col]))
                if col in res_cols:
                    anims.append(FadeIn(res_cols[col]))
                if col + 1 in mark_cols:
                    anims.append(FadeIn(mark_cols[col + 1], shift=LEFT * .2))
                self.play(*anims, *self.indicate_rule("addition", ones), run_time=.6)

        return grid, plan

    @staticmethod
    def mul_rule_rows(bit):
        """Rules used when multiplying every bit of the multiplicand by `bit`: x * bit."""
        return [1, 3] if bit == "1" else [0, 2]
