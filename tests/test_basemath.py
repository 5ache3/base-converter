import pytest

from basemath import (
    bits_to_digit, digit_bits, digit_char, digit_value,
    normalize, to_base, to_binary, validate_base,
)


@pytest.mark.parametrize("number, base, expected", [
    ("3f1b", 16, "3F1B"),
    ("0x3F1B", 16, "3F1B"),
    ("0b1011", 2, "1011"),
    ("0o17", 8, "17"),
    (1251, 10, "1251"),
    (101101, 2, "101101"),
])
def test_normalize(number, base, expected):
    assert normalize(number, base) == expected


@pytest.mark.parametrize("number, base", [("12", 2), ("G", 16), ("9", 8), ("A0X1", 16), ("", 10), ("0x", 16)])
def test_normalize_rejects_invalid_digits(number, base):
    with pytest.raises(ValueError):
        normalize(number, base)


@pytest.mark.parametrize("base", [1, 17, 2.0, "10"])
def test_validate_base_rejects(base):
    with pytest.raises(ValueError):
        validate_base(base)


def test_digit_roundtrip():
    for v in range(16):
        assert digit_value(digit_char(v)) == v


@pytest.mark.parametrize("n", [0, 1, 9, 10, 15, 16, 255, 1251, 16155, 2**70 + 3])
@pytest.mark.parametrize("base", range(2, 17))
def test_to_base_roundtrip(n, base):
    assert int(to_base(n, base), base) == n


def test_to_binary():
    assert to_binary("3F1B", 16) == "11111100011011"
    assert to_binary("762", 10) == "1011111010"


@pytest.mark.parametrize("value, base, expected", [(1, 4, "01"), (5, 8, "101"), (10, 16, "1010"), (1, 16, "0001")])
def test_digit_bits(value, base, expected):
    assert digit_bits(value, base) == expected


@pytest.mark.parametrize("bits, expected", [("0", "0"), ("1001", "9"), ("1010", "A"), ("1111", "F"), ("11", "3")])
def test_bits_to_digit(bits, expected):
    assert bits_to_digit(bits) == expected


# --- fractional numbers ---

from fractions import Fraction

from basemath import expand, group_bits, parse_number, split_point, strip_number


@pytest.mark.parametrize("number, base, expected", [
    ("12.375", 10, "12.375"),
    (".5", 10, "0.5"),
    ("5.", 10, "5"),
    ("0x1.8", 16, "1.8"),
    ("c.6", 16, "C.6"),
])
def test_normalize_fraction(number, base, expected):
    assert normalize(number, base, allow_fraction=True) == expected


@pytest.mark.parametrize("number, base", [(".", 10), ("1.2.3", 10), ("1.2", 2)])
def test_normalize_fraction_rejects(number, base):
    with pytest.raises(ValueError):
        normalize(number, base, allow_fraction=True)


def test_normalize_rejects_point_by_default():
    with pytest.raises(ValueError):
        normalize("1.2", 10)


def test_parse_number():
    assert parse_number("12.375", 10) == Fraction(99, 8)
    assert parse_number("1100.011", 2) == Fraction(99, 8)
    assert parse_number("C.6", 16) == Fraction(99, 8)
    assert parse_number("12.1", 3) == Fraction(16, 3)


@pytest.mark.parametrize("value, base, plain, exact", [
    (Fraction(99, 8), 2, "1100.011", True),
    (Fraction(1, 10), 2, "0.0(0011)", False),
    (Fraction(16, 3), 10, "5.(3)", False),
    (Fraction(1, 7), 10, "0.(142857)", False),
    (Fraction(99, 8), 16, "C.6", True),
    (Fraction(5), 2, "101", True),
    (Fraction(0), 2, "0", True),
])
def test_expand(value, base, plain, exact):
    e = expand(value, base)
    assert e.plain() == plain
    assert e.exact == exact


def test_expand_truncates_long_cycles():
    # 1/17 in base 10 repeats every 16 digits, longer than the precision.
    e = expand(Fraction(1, 17), 10, precision=8)
    assert e.truncated and e.plain() == "0.05882352..."


def test_expand_steps_are_the_multiplications():
    steps = expand(Fraction(3, 8), 2).steps
    assert steps == [(Fraction(3, 8), Fraction(3, 4), 0), (Fraction(3, 4), Fraction(3, 2), 1),
                     (Fraction(1, 2), Fraction(1), 1)]


def test_expand_tex_overline():
    assert expand(Fraction(1, 10), 2).tex() == r"0.0\overline{0011}"


@pytest.mark.parametrize("value", [Fraction(99, 8), Fraction(1, 10), Fraction(22, 7), Fraction(1234567, 1000)])
@pytest.mark.parametrize("base", [2, 3, 8, 10, 16])
def test_expand_roundtrip_when_exact(value, base):
    e = expand(value, base, precision=64)
    if e.exact:
        assert parse_number(f"{e.int_digits}.{e.frac_digits}".rstrip("."), base) == value


def test_group_bits():
    assert group_bits("1100", "011", 4) == (["1100"], ["0110"], 0, 1)
    assert group_bits("11010", "1", 3) == (["011", "010"], ["100"], 1, 2)


def test_split_and_strip():
    assert split_point("12.375") == ("12", "375")
    assert split_point("12") == ("12", "")
    assert strip_number("0011", "1000") == ("11", "1")
    assert strip_number("000", "") == ("0", "")


# --- signed integers ---

from basemath import add_one, check_fits, from_signed, invert_bits, signed_range, to_signed


@pytest.mark.parametrize("n, rep, bits, pattern", [
    (-6, "sm", 8, "10000110"),
    (6, "sm", 8, "00000110"),
    (-6, "c2", 8, "11111010"),
    (6, "c2", 8, "00000110"),
    (-128, "c2", 8, "10000000"),
    (127, "c2", 8, "01111111"),
    (-1, "c2", 4, "1111"),
    (-7, "sm", 4, "1111"),
    (0, "sm", 4, "0000"),
    (0, "c2", 4, "0000"),
])
def test_to_and_from_signed(n, rep, bits, pattern):
    assert to_signed(n, rep, bits) == pattern
    assert from_signed(pattern, rep) == n


def test_sign_magnitude_negative_zero():
    assert from_signed("1000", "sm") == 0


@pytest.mark.parametrize("rep, bits, expected", [("sm", 8, (-127, 127)), ("c2", 8, (-128, 127)), ("c2", 4, (-8, 7))])
def test_signed_range(rep, bits, expected):
    assert signed_range(rep, bits) == expected


@pytest.mark.parametrize("n, rep, bits", [(-128, "sm", 8), (128, "c2", 8), (-9, "c2", 4)])
def test_check_fits_rejects(n, rep, bits):
    with pytest.raises(ValueError, match="does not fit"):
        check_fits(n, rep, bits)


@pytest.mark.parametrize("rep, bits", [("x", 8), ("c2", 1), ("c2", 33)])
def test_validate_signed_rejects(rep, bits):
    with pytest.raises(ValueError):
        signed_range(rep, bits)


@pytest.mark.parametrize("pattern", ["1", "1021", ""])
def test_from_signed_rejects(pattern):
    with pytest.raises(ValueError):
        from_signed(pattern, "c2")


def test_invert_and_add_one():
    assert invert_bits("00000110") == "11111001"
    assert add_one("11111001") == ("11111010", [0, 0, 0, 0, 0, 0, 1, 1])
    assert add_one("0111") == ("1000", [1, 1, 1, 1])
    assert add_one("1111")[0] == "0000"  # overflow dropped


@pytest.mark.parametrize("bits", [4, 8])
@pytest.mark.parametrize("rep", ["sm", "c2"])
def test_signed_roundtrip_whole_range(rep, bits):
    low, high = signed_range(rep, bits)
    for n in range(low, high + 1):
        assert from_signed(to_signed(n, rep, bits), rep) == n


def test_twos_complement_is_invert_plus_one():
    for n in range(1, 129):
        assert add_one(invert_bits(format(n, "b").zfill(8)))[0] == to_signed(-n, "c2", 8)


def test_parse_signed_int():
    from basemath import parse_signed_int
    assert parse_signed_int("-6") == -6 and parse_signed_int("+6") == 6 and parse_signed_int(6) == 6
    for bad in ["-", "1.5", "-0x6", "6a", ""]:
        with pytest.raises(ValueError):
            parse_signed_int(bad)


# --- binary arithmetic ---

from basemath import add_rows, column_bits_to_str, partial_products


def test_add_rows_two_operands():
    result, carries = add_rows(["1011", "0110"])
    assert column_bits_to_str(result) == "10001"
    # carries into columns 0..4 from the right: 1+0=1, 1+1=10, 0+1+1=10, 1+0+1=10, final carry
    assert carries == [0, 0, 1, 1, 1]


def test_add_rows_carries_above_one():
    # three rows of 1 in the same column: 1+1+1 = 11, carry 1
    result, carries = add_rows(["1", "1", "1"])
    assert column_bits_to_str(result) == "11" and carries == [0, 1]
    # seven ones: 7 = 111, carry 3 into column 1
    result, carries = add_rows(["1"] * 7)
    assert column_bits_to_str(result) == "111" and carries == [0, 3, 1]


@pytest.mark.parametrize("a", range(0, 40, 3))
@pytest.mark.parametrize("b", range(0, 40, 7))
def test_add_rows_matches_int_addition(a, b):
    result, _ = add_rows([format(a, "b"), format(b, "b")])
    assert int(column_bits_to_str(result), 2) == a + b


def test_partial_products():
    assert partial_products("1011", "110") == [("0", "0000", 0), ("1", "1011", 1), ("1", "1011", 2)]


@pytest.mark.parametrize("a", [1, 5, 11, 13, 255])
@pytest.mark.parametrize("b", [1, 2, 6, 7, 170])
def test_long_multiplication_matches_int(a, b):
    rows = [digits + "0" * shift for _, digits, shift in partial_products(format(a, "b"), format(b, "b"))]
    result, _ = add_rows(rows)
    assert int(column_bits_to_str(result), 2) == a * b


# --- powers of 2 decomposition ---

from basemath import power_of_two_steps


def test_power_of_two_steps():
    assert power_of_two_steps(48) == [(48, 5, 16), (16, 4, 0)]
    assert power_of_two_steps(1) == [(1, 0, 0)]
    assert power_of_two_steps(0) == []


@pytest.mark.parametrize("n", [1, 2, 7, 48, 100, 1251, 2**16 - 1, 2**40 + 5])
def test_power_of_two_steps_match_binary(n):
    steps = power_of_two_steps(n)
    exponents = [k for _, k, _ in steps]
    assert sum(2 ** k for k in exponents) == n
    assert exponents == sorted(exponents, reverse=True)
    bits = format(n, "b")
    assert exponents == [len(bits) - 1 - i for i, b in enumerate(bits) if b == "1"]
    assert steps[-1][2] == 0


@pytest.mark.parametrize("n", [-1, 2.5, "8"])
def test_power_of_two_steps_rejects(n):
    with pytest.raises(ValueError):
        power_of_two_steps(n)
