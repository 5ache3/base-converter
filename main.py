import argparse
import json
import os
import sys

from basemath import DEFAULT_PRECISION  # pure Python, safe to import before manim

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


def convert(number, base, target_base, animate=True, show_table=True, precision=DEFAULT_PRECISION):
    """Render a base conversion. `number` may have a fractional part ("12.375");
    `precision` caps how many fractional digits are computed before cutting off."""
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


def logic_operation(a, b, base, operation, animate=True, show_table=True):
    def make_scene():
        from scenes.logic import LogicScene
        return LogicScene(a, b, base, operation, animate=animate, show_table=show_table)

    return cached_render(
        "logic", make_scene,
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

    logic_parser = subparsers.add_parser("logic", help="Perform logic operations")
    logic_parser.add_argument("a", help="First number")
    logic_parser.add_argument("b", help="Second number")
    logic_parser.add_argument("base", type=int, help="Base of the numbers")
    logic_parser.add_argument("operation", choices=["AND", "OR", "XOR"], help="Logic operation")

    for sub in (convert_parser, logic_parser):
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
                show_table=args.show_table, precision=args.precision)
    elif args.command == "logic":
        logic_operation(args.a, args.b, args.base, args.operation, animate=args.animate, show_table=args.show_table)
    else:
        parser.print_help()
