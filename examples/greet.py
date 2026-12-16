#!/usr/bin/env python3
"""Greet someone by name from the command line."""

import argparse


def main() -> None:
    parser = argparse.ArgumentParser(description="Print a greeting for the given name.")
    parser.add_argument("name", help="name of the person to greet")
    args = parser.parse_args()
    print(f"Hello, {args.name}!")


if __name__ == "__main__":
    main()
