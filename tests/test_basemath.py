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
