import argparse
import json
import os
import sys

# Pure Python, safe to import before manim.
from basemath import DEFAULT_BITS, DEFAULT_PRECISION, SIGNED_REPRESENTATIONS

CACHE_FILE = "scene_cache.json"


def load_cache():
    try:
        with open(CACHE_FILE) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_cache(cache):
    with open(CACHE_FILE, "w") as f:
        json.dump(cache, f, indent=4)


def cached_render(command, make_scene, **params):
    """Render the scene from make_scene() unless an identical render is cached.

    Returns the path of the produced video or image.
    """
    cache = load_cache()
    key = f"{command}_{json.dumps(params, sort_keys=True)}"
    path = cache.get(key)
    if path and os.path.exists(path):
        print(f"Using cached result: {path}")
        return path

    # Imported lazily so manimlib is only loaded (and sees a cleaned sys.argv) when rendering.
    from scenes.base import render

    path = render(make_scene())
    cache[key] = path
    save_cache(cache)
    return path


MAX_PRECISION = 32
CONVERT_METHODS = ("division", "powers")
# Past 16 bits the table of powers of 2 no longer fits on screen.
MAX_POWERS_BITS = 16


def convert(number, base, target_base, animate=True, show_table=True, precision=DEFAULT_PRECISION,
            signed=None, bits=None, method="division"):
    """Render a base conversion.

    `number` may have a fractional part ("12.375"); `precision` caps how many
    fractional digits are computed before cutting off.

    signed="sm" (sign-magnitude) or "c2" (two's complement) converts a signed
    integer between base 10 and a `bits`-wide binary pattern (default 8 bits;
    from base 2 the width is the pattern's length).

    method="powers" converts a base 10 integer to base 2 by subtracting the
    largest power of 2 that fits until 0 is left, instead of dividing by 2.
    """
    if method not in CONVERT_METHODS:
        raise ValueError(f"unknown method {method!r}: use 'division' or 'powers'")
    if method == "powers":
        if signed is not None or bits is not None:
            raise ValueError("the powers method does not support signed representations")
        return _convert_powers(number, base, target_base, animate)
    if signed is not None:
        return _convert_signed(number, base, target_base, signed, bits, animate)
    if bits is not None:
        raise ValueError("bits only applies to signed conversions (signed='sm' or 'c2')")
    if str(number).strip().startswith("-"):
        raise ValueError(
            "negative numbers need a signed representation: use signed='sm' (sign-magnitude) "
            "or signed='c2' (two's complement), between base 10 and base 2"
        )

    fractional = "." in str(number)
    if fractional and not 1 <= precision <= MAX_PRECISION:
        raise ValueError(f"precision must be between 1 and {MAX_PRECISION}")

    def make_scene():
        from basemath import POW2_BASES
        from scenes.base10 import FracTenToN, NToTen, TenToN
        from scenes.pow2 import FromBase2, InterBase2, Pow2Fraction, ToBase2

        opts = dict(animate=animate, show_table=show_table)
        if base == 10:
            if fractional:
                return FracTenToN(number, target_base, precision=precision, **opts)
            return TenToN(number, target_base, **opts)
        if target_base == 10:
            return NToTen(number, base, precision=precision, **opts)
        if base in POW2_BASES and target_base in POW2_BASES:
            if fractional:
                return Pow2Fraction(number, base, target_base, **opts)
            if base == 2:
                return FromBase2(number, target_base, **opts)
            if target_base == 2:
                return ToBase2(number, base, **opts)
            return InterBase2(number, base, target_base, **opts)
        raise ValueError(
            f"conversion from base {base} to base {target_base} is not supported: "
            "one base must be 10, or both must be powers of 2 (2, 4, 8, 16)."
        )

    params = dict(number=str(number), base=base, target_base=target_base,
                  animate=animate, show_table=show_table)
    if fractional:  # integer conversions keep their existing cache keys
        params["precision"] = precision
    return cached_render("convert", make_scene, **params)


def _convert_powers(number, base, target_base, animate):
    from basemath import normalize

    if (base, target_base) != (10, 2):
        raise ValueError("the powers method converts from base 10 to base 2")
    text = str(number).strip()
    if text.startswith("-"):
        raise ValueError("the powers method only converts non-negative integers")
    if "." in text:
        raise ValueError("the powers method only supports integers")
    n = int(normalize(text, 10))
    if n.bit_length() > MAX_POWERS_BITS:
        raise ValueError(
            f"{number} is too large: the powers method works on numbers below "
            f"2^{MAX_POWERS_BITS} = {2 ** MAX_POWERS_BITS}"
        )

    def make_scene():
        from scenes.powers import PowersOfTwo
        return PowersOfTwo(text, animate=animate)

    return cached_render("convert", make_scene, number=text, base=base, target_base=target_base,
                         method="powers", animate=animate)


def _convert_signed(number, base, target_base, representation, bits, animate):
    from basemath import check_fits, from_signed, parse_signed_int, validate_signed

    if representation not in SIGNED_REPRESENTATIONS:
        raise ValueError(f"unknown signed representation {representation!r}: use 'sm' or 'c2'")
    if (base, target_base) not in ((10, 2), (2, 10)):
        raise ValueError("signed representations convert between base 10 and base 2")
    if "." in str(number):
        raise ValueError("signed representations only support integers")

    # Validate up front so errors come back before manim starts.
    pattern = str(number).strip()
    if base == 10:
        bits = DEFAULT_BITS if bits is None else bits
        validate_signed(representation, bits)
        check_fits(parse_signed_int(number), representation, bits)
    else:
        from_signed(pattern, representation)
        if bits is not None and bits != len(pattern):
            raise ValueError(f"the pattern {pattern} has {len(pattern)} bits, not {bits}")

    def make_scene():
        from scenes.signed import BinaryToSigned, SignedToBinary
        if base == 10:
            return SignedToBinary(number, representation, bits, animate=animate)
        return BinaryToSigned(pattern, representation, animate=animate)

    return cached_render(
        "signed", make_scene,
        number=str(number), base=base, target_base=target_base,
        signed=representation, bits=bits if base == 10 else len(pattern), animate=animate,
    )


def logic_operation(a, b, base, operation, animate=True, show_table=True):
    def make_scene():
        from scenes.logic import LogicScene
        return LogicScene(a, b, base, operation, animate=animate, show_table=show_table)

    return cached_render(
        "logic", make_scene,
        a=str(a), b=str(b), base=base, operation=operation,
        animate=animate, show_table=show_table,
    )


ARITH_OPERATIONS = ("ADD", "MUL")
# Wider operands make the column layout unreadable.
MAX_ARITH_BITS = {"ADD": 32, "MUL": 16}


def arithmetic(a, b, base, operation, animate=True, show_table=True):
    """Render binary addition (ADD, with carries) or long multiplication (MUL).

    a and b are non-negative integers written in `base` (2-16); they are
    converted to binary, the operation is done in binary, and the result is
    converted back.
    """
    from basemath import normalize, to_binary

    if operation not in ARITH_OPERATIONS:
        raise ValueError(f"Unsupported operation {operation!r}. Use ADD or MUL.")
    for n in (a, b):
        bits = to_binary(normalize(n, base), base)
        if len(bits) > MAX_ARITH_BITS[operation]:
            raise ValueError(
                f"{n} is too large: {operation} works on numbers of at most "
                f"{MAX_ARITH_BITS[operation]} bits ({n} has {len(bits)})"
            )

    def make_scene():
        from scenes.arith import ArithScene
        return ArithScene(a, b, base, operation, animate=animate, show_table=show_table)

    return cached_render(
        "arith", make_scene,
        a=str(a), b=str(b), base=base, operation=operation,
        animate=animate, show_table=show_table,
    )


def build_parser():
    parser = argparse.ArgumentParser(description="Base Converter and Logic Operations CLI")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    convert_parser = subparsers.add_parser("convert", help="Convert numbers between bases")
    convert_parser.add_argument("number", help="The number to convert, optionally with a fractional part (12.375)")
    convert_parser.add_argument("base", type=int, help="Source base")
    convert_parser.add_argument("target_base", type=int, help="Target base")
    convert_parser.add_argument(
        "--precision", type=int, default=DEFAULT_PRECISION,
        help=f"Max fractional digits to compute before cutting off (1-{MAX_PRECISION}, default {DEFAULT_PRECISION})",
    )
    convert_parser.add_argument(
        "--signed", choices=SIGNED_REPRESENTATIONS,
        help="Signed integer between base 10 and 2: sm = sign-magnitude, c2 = two's complement",
    )
    convert_parser.add_argument(
        "--bits", type=int,
        help=f"Width for --signed from base 10 (default {DEFAULT_BITS}); from base 2 it is the pattern length",
    )
    convert_parser.add_argument(
        "--method", choices=CONVERT_METHODS, default="division",
        help="Base 10 to base 2 only: division = divide by 2 repeatedly (default), "
             "powers = subtract the largest power of 2 that fits",
    )

    logic_parser = subparsers.add_parser("logic", help="Perform logic operations")
    logic_parser.add_argument("a", help="First number")
    logic_parser.add_argument("b", help="Second number")
    logic_parser.add_argument("base", type=int, help="Base of the numbers")
    logic_parser.add_argument("operation", choices=["AND", "OR", "XOR"], help="Logic operation")

    arith_parser = subparsers.add_parser("arith", help="Binary addition or multiplication, step by step")
    arith_parser.add_argument("a", help="First number")
    arith_parser.add_argument("b", help="Second number")
    arith_parser.add_argument("base", type=int, help="Base of the numbers")
    arith_parser.add_argument("operation", choices=ARITH_OPERATIONS, help="ADD (with carries) or MUL (shift and add)")

    for sub in (convert_parser, logic_parser, arith_parser):
        sub.add_argument("--no-animate", action="store_false", dest="animate", help="Render a still image")
        sub.add_argument("--no-table", action="store_false", dest="show_table", help="Hide the lookup/truth table")
    return parser


if __name__ == "__main__":
    parser = build_parser()
    args = parser.parse_args()
    # ManimGL parses sys.argv itself, so hide our arguments from it.
    sys.argv = [sys.argv[0]]

    if args.command == "convert":
        convert(args.number, args.base, args.target_base, animate=args.animate,
                show_table=args.show_table, precision=args.precision, signed=args.signed, bits=args.bits,
                method=args.method)
    elif args.command == "logic":
        logic_operation(args.a, args.b, args.base, args.operation, animate=args.animate, show_table=args.show_table)
    elif args.command == "arith":
        arithmetic(args.a, args.b, args.base, args.operation, animate=args.animate, show_table=args.show_table)
    else:
        parser.print_help()
