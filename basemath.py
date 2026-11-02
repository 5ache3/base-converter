"""Pure number-base helpers. No manim dependency, so they can be unit tested."""

DIGITS = "0123456789ABCDEF"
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


def normalize(number, base):
    """Return `number` as an upper-case digit string valid in `base`.

    Accepts ints or strings, and strips a Python-style 0b/0o/0x prefix.
    """
    validate_base(base)
    num = str(number).upper()
    prefix = PREFIXES.get(base)
    if prefix and num.startswith(prefix):
        num = num[len(prefix):]
    if not num or any(c not in DIGITS[:base] for c in num):
        raise ValueError(f"{number} is not a valid base {base} number")
    return num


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
