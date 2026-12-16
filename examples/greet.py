#!/usr/bin/env python3
"""Greet someone by name from the command line."""

import argparse


def main() -> None:
    parser = argparse.ArgumentParser(description="Print a greeting for the given name.")
    parser.add_argument("name", help="name of the person to greet")
    parser.add_argument(
        "--shout", action="store_true", help="print the greeting in uppercase"
    )
    args = parser.parse_args()
    greeting = f"Hello, {args.name}!"
    if args.shout:
        greeting = greeting.upper()
    print(greeting)


if __name__ == "__main__":
    main()
