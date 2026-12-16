#!/usr/bin/env python3
"""Greet someone by name from the command line."""

import argparse


def repeat_count(value: str) -> int:
    try:
        count = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            "--repeat must be an integer from 1 to 5"
        ) from exc
    if not 1 <= count <= 5:
        raise argparse.ArgumentTypeError("--repeat must be an integer from 1 to 5")
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description="Print a greeting for the given name.")
    parser.add_argument("name", help="name of the person to greet")
    parser.add_argument(
        "--shout", action="store_true", help="print the greeting in uppercase"
    )
    parser.add_argument(
        "--upper", action="store_true", help="print the greeting in uppercase"
    )
    parser.add_argument(
        "--repeat",
        type=repeat_count,
        default=1,
        help="number of times to print the greeting, from 1 to 5",
    )
    args = parser.parse_args()
    greeting = f"Hello, {args.name}!"
    if args.shout or args.upper:
        greeting = greeting.upper()
    for _ in range(args.repeat):
        print(greeting)


if __name__ == "__main__":
    main()
