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


# --- signed integers: sign-magnitude and two's complement ---

SIGN_MAGNITUDE, TWOS_COMPLEMENT = "sm", "c2"
SIGNED_REPRESENTATIONS = (SIGN_MAGNITUDE, TWOS_COMPLEMENT)
DEFAULT_BITS = 8
MIN_BITS, MAX_BITS = 2, 32


def validate_signed(representation, bits):
    if representation not in SIGNED_REPRESENTATIONS:
        raise ValueError(f"unknown signed representation {representation!r}: use 'sm' or 'c2'")
    if not isinstance(bits, int) or not MIN_BITS <= bits <= MAX_BITS:
        raise ValueError(f"bits must be between {MIN_BITS} and {MAX_BITS}")


def signed_range(representation, bits):
    """Smallest and largest integer representable on `bits` bits."""
    validate_signed(representation, bits)
    top = 2 ** (bits - 1)
    low = -(top - 1) if representation == SIGN_MAGNITUDE else -top
    return low, top - 1


def check_fits(n, representation, bits):
    low, high = signed_range(representation, bits)
    if not low <= n <= high:
        name = "sign-magnitude" if representation == SIGN_MAGNITUDE else "two's complement"
        raise ValueError(f"{n} does not fit in {bits} bits ({name} range is {low} to {high})")


def invert_bits(bits):
    """One's complement: flip every bit."""
    return bits.translate(str.maketrans("01", "10"))


def add_one(bits):
    """Binary +1 on a fixed width (overflow dropped).

    Returns (result, carries) where carries[i] is the carry coming into
    column i from the right (carries[-1] is the +1 itself).
    """
    result, carries, carry = [], [0] * len(bits), 1
    for i in reversed(range(len(bits))):
        carries[i] = carry
        total = int(bits[i]) + carry
        result.append(str(total % 2))
        carry = total // 2
    return "".join(reversed(result)), carries


def to_signed(n, representation, bits):
    """Bit pattern of the integer `n`."""
    check_fits(n, representation, bits)
    if representation == SIGN_MAGNITUDE:
        return ("1" if n < 0 else "0") + format(abs(n), "b").zfill(bits - 1)
    return format(n % 2 ** bits, "b").zfill(bits)


def from_signed(pattern, representation):
    """Integer value of a bit pattern (its length is the width)."""
    validate_signed(representation, max(len(pattern), MIN_BITS))
    if len(pattern) < MIN_BITS or any(b not in "01" for b in pattern):
        raise ValueError(f"{pattern} is not a valid bit pattern of at least {MIN_BITS} bits")
    if representation == SIGN_MAGNITUDE:
        magnitude = int(pattern[1:], 2)
        return -magnitude if pattern[0] == "1" else magnitude
    return int(pattern, 2) - (2 ** len(pattern) if pattern[0] == "1" else 0)


def parse_signed_int(number):
    """'-6', '+6', 6 -> int; anything else (fractions, other digits) is rejected."""
    s = str(number).strip()
    body = s[1:] if s[:1] in "+-" else s
    if not body.isdigit():
        raise ValueError(f"{number} is not a valid base 10 integer")
    return int(s)


# --- binary arithmetic: column addition and long multiplication ---

def add_rows(rows):
    """Add binary strings column by column, as on paper.

    Rows are right-aligned. Returns (result, carries) where both are lists
    indexed by column from the right: result[i] is the bit written in
    column i and carries[i] is the carry coming into column i (it can be
    more than 1 when many rows are added). The result has no leading zeros
    beyond the operands' width, except that a final carry adds columns.
    """
    width = max(len(r) for r in rows)
    padded = [r.zfill(width) for r in rows]
    result, carries, carry, col = [], [], 0, 0
    while col < width or carry:
        column_total = carry + sum(int(r[width - 1 - col]) for r in padded if col < width)
        carries.append(carry)
        result.append(column_total % 2)
        carry = column_total // 2
        col += 1
    return result, carries


def column_bits_to_str(column_bits):
    """[0, 1, 1] (from the right) -> '110'."""
    return "".join(str(b) for b in reversed(column_bits))


def partial_products(multiplicand, multiplier):
    """Rows of the long multiplication, one per multiplier bit from the right.

    Each row is (bit, digits, shift): the multiplicand when the bit is 1,
    zeros otherwise, shifted left by `shift` columns.
    """
    return [
        (bit, multiplicand if bit == "1" else "0" * len(multiplicand), shift)
        for shift, bit in enumerate(reversed(multiplier))
    ]


# --- base 10 -> base 2 by subtracting powers of 2 ---

def power_of_two_steps(n):
    """Write the non-negative int `n` as a sum of distinct powers of 2.

    At each step the largest power of 2 that fits in what is left is
    subtracted, until 0 is reached. Returns [(left, exponent, left - 2**exponent), ...];
    the exponents are the positions of the 1 bits of n, highest first.
    """
    if not isinstance(n, int) or n < 0:
        raise ValueError("only non-negative integers can be split into powers of 2")
    steps = []
    while n:
        exponent = n.bit_length() - 1
        steps.append((n, exponent, n - 2 ** exponent))
        n -= 2 ** exponent
    return steps
