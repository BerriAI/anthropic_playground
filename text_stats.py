#!/usr/bin/env python3
"""Text statistics CLI: read text from stdin and report word and line counts."""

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


def format_stats(stats):
    """Format a stats dict as a human-readable report."""
    return "lines: {lines}\nwords: {words}".format(**stats)


def main():
    stats = text_stats(sys.stdin.read())
    print(format_stats(stats))
    return 0


if __name__ == "__main__":
    sys.exit(main())
