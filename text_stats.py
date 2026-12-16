#!/usr/bin/env python3
"""Text statistics CLI: read text from stdin and report word and line counts."""

import argparse
import json
import sys


def text_stats(text):
    """Return a dict with the number of lines and words in ``text``.

    Lines are counted with ``str.splitlines`` so a trailing newline does not
    add an empty final line. Words are whitespace-separated tokens.
    """
    return {
        "lines": len(text.splitlines()),
        "words": len(text.split()),
    }


def format_stats(stats, as_json=False):
    """Format a stats dict as a human-readable or JSON report."""
    if as_json:
        return json.dumps(stats, sort_keys=True)
    return "lines: {lines}\nwords: {words}".format(**stats)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Read text from stdin and report word and line counts."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit the counts as a JSON object instead of plain text",
    )
    args = parser.parse_args(argv)

    stats = text_stats(sys.stdin.read())
    print(format_stats(stats, as_json=args.json))
    return 0


if __name__ == "__main__":
    sys.exit(main())
