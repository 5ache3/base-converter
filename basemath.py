"""Pure number-base helpers. No manim dependency, so they can be unit tested."""
from fractions import Fraction
from math import floor

DIGITS = "0123456789ABCDEF"
DEFAULT_PRECISION = 8  # max fractional digits before an expansion is cut off
MIN_BASE, MAX_BASE = 2, 16
PREFIXES = {2: "0B", 8: "0O", 16: "0X"}

# Bits per digit for the bases that map directly onto binary.
GROUP_SIZE = {2: 1, 4: 2, 8: 3, 16: 4}
POW2_BASES = tuple(GROUP_SIZE)


def validate_base(base):
    if not isinstance(base, int):
        raise ValueError("base must be an integer")
    if not MIN_BASE <= base <= MAX_BASE:
        raise ValueError(f"base must be between {MIN_BASE} and {MAX_BASE}")


def normalize(number, base, allow_fraction=False):
    """Return `number` as an upper-case digit string valid in `base`.

    Accepts ints or strings, and strips a Python-style 0b/0o/0x prefix.
    With allow_fraction, one radix point is accepted ("12.375", ".5", "5.");
    the result is then "int.frac", or just "int" if the fraction is empty.
    """
    validate_base(base)
    num = str(number).upper()
    prefix = PREFIXES.get(base)
    if prefix and num.startswith(prefix):
        num = num[len(prefix):]

    if allow_fraction and num.count(".") == 1:
        int_part, frac_part = num.split(".")
        if not (int_part or frac_part) or not _valid_digits(int_part + frac_part, base):
            raise ValueError(f"{number} is not a valid base {base} number")
        int_part = int_part or "0"
        return f"{int_part}.{frac_part}" if frac_part else int_part

    if not num or not _valid_digits(num, base):
        raise ValueError(f"{number} is not a valid base {base} number")
    return num


def _valid_digits(s, base):
    return all(c in DIGITS[:base] for c in s)


def split_point(num):
    """'12.375' -> ('12', '375'); '12' -> ('12', '')."""
    int_part, _, frac_part = num.partition(".")
    return int_part, frac_part


def parse_number(num, base):
    """Exact value of a normalized digit string (with optional point) as a Fraction."""
    int_part, frac_part = split_point(num)
    value = Fraction(int(int_part, base))
    if frac_part:
        value += Fraction(int(frac_part, base), base ** len(frac_part))
    return value


def digit_value(c):
    return DIGITS.index(c)


def digit_char(value):
    return DIGITS[value]


def to_base(n, base):
    """Format a non-negative int in `base`."""
    if n == 0:
        return "0"
    out = ""
    while n:
        n, r = divmod(n, base)
        out = DIGITS[r] + out
    return out


def to_binary(num, base):
    """Binary string of the digit string `num` written in `base`."""
    return format(int(num, base), "b")


def digit_bits(value, base):
    """Fixed-width binary for a single digit of a power-of-two base."""
    return format(value, "b").zfill(GROUP_SIZE[base])


def bits_to_digit(bits):
    """Single digit for a group of at most 4 bits."""
    return DIGITS[int(bits, 2)]


def group_bits(int_bits, frac_bits, size):
    """Split bits around the point into groups of `size`.

    Integer bits are grouped from the point leftwards (zero-padded on the
    left), fraction bits from the point rightwards (zero-padded on the right).
    Returns (int_groups, frac_groups, left_pad, right_pad).
    """
    left_pad = -len(int_bits) % size
    right_pad = -len(frac_bits) % size
    padded_int = "0" * left_pad + int_bits
    padded_frac = frac_bits + "0" * right_pad
    int_groups = [padded_int[i:i + size] for i in range(0, len(padded_int), size)]
    frac_groups = [padded_frac[i:i + size] for i in range(0, len(padded_frac), size)]
    return int_groups, frac_groups, left_pad, right_pad


def strip_number(int_digits, frac_digits):
    """Drop leading integer zeros and trailing fraction zeros: ('0011', '1000') -> ('11', '1')."""
    return int_digits.lstrip("0") or "0", frac_digits.rstrip("0")


class Expansion:
    """Digits of a non-negative Fraction in some base.

    frac_digits[repeat_start:] repeats forever when repeat_start is not None;
    `truncated` means the digits were cut off at the precision limit.
    `steps` holds (fraction, fraction * base, digit) for each multiplication.
    """

    def __init__(self, int_digits, frac_digits, repeat_start, truncated, steps):
        self.int_digits = int_digits
        self.frac_digits = frac_digits
        self.repeat_start = repeat_start
        self.truncated = truncated
        self.steps = steps

    @property
    def exact(self):
        return self.repeat_start is None and not self.truncated

    def plain(self):
        """Text form; the repeating block goes in parentheses: '0.0(0011)'."""
        return self._format(lambda block: f"({block})", "...")

    def tex(self):
        """LaTeX form with an overline over the repeating block."""
        return self._format(lambda block: rf"\overline{{{block}}}", r"\ldots")

    def _format(self, repeat, ellipsis):
        if not self.frac_digits:
            return self.int_digits
        if self.repeat_start is None:
            frac = self.frac_digits
        else:
            frac = self.frac_digits[:self.repeat_start] + repeat(self.frac_digits[self.repeat_start:])
        return f"{self.int_digits}.{frac}" + (ellipsis if self.truncated else "")


def expand(value, base, precision=DEFAULT_PRECISION):
    """Expand a non-negative Fraction in `base`.

    The integer part uses repeated division (to_base); the fraction part uses
    repeated multiplication by the base, stopping when the fraction becomes 0,
    when a fraction seen before comes back (the digits repeat from there), or
    after `precision` digits.
    """
    value = Fraction(value)
    if value < 0:
        raise ValueError("negative numbers are not supported")
    int_value = floor(value)
    frac = value - int_value

    digits, steps, seen = "", [], {}
    repeat_start = None
    while frac and len(digits) < precision:
        if frac in seen:
            repeat_start = seen[frac]
            break
        seen[frac] = len(digits)
        product = frac * base
        digit = floor(product)
        steps.append((frac, product, digit))
        digits += DIGITS[digit]
        frac = product - digit

    truncated = False
    if frac and repeat_start is None:
        if frac in seen:  # the cycle closes exactly at the precision limit
            repeat_start = seen[frac]
        else:
            truncated = True
    return Expansion(to_base(int_value, base), digits, repeat_start, truncated, steps)
