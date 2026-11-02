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
