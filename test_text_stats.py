"""Unit tests for the text_stats CLI."""

import io
import unittest
from unittest import mock

import text_stats


class TextStatsTests(unittest.TestCase):
    def test_empty_input(self):
        self.assertEqual(text_stats.text_stats(""), {"lines": 0, "words": 0})

    def test_single_line(self):
        self.assertEqual(
            text_stats.text_stats("hello world"), {"lines": 1, "words": 2}
        )

    def test_multiple_lines(self):
        text = "one two three\nfour five\nsix\n"
        self.assertEqual(text_stats.text_stats(text), {"lines": 3, "words": 6})

    def test_trailing_newline_does_not_add_line(self):
        self.assertEqual(
            text_stats.text_stats("a\nb\n"), text_stats.text_stats("a\nb")
        )

    def test_blank_lines_counted_but_no_words(self):
        self.assertEqual(
            text_stats.text_stats("\n\n\n"), {"lines": 3, "words": 0}
        )

    def test_repeated_whitespace_between_words(self):
        self.assertEqual(
            text_stats.text_stats("a  b\t c "), {"lines": 1, "words": 3}
        )


class FormatStatsTests(unittest.TestCase):
    def test_format(self):
        self.assertEqual(
            text_stats.format_stats({"lines": 2, "words": 5}),
            "lines: 2\nwords: 5",
        )


class MainTests(unittest.TestCase):
    def test_main_reads_stdin_and_prints_report(self):
        with mock.patch("sys.stdin", io.StringIO("hello world\nbye\n")):
            with mock.patch("sys.stdout", new_callable=io.StringIO) as out:
                exit_code = text_stats.main()
        self.assertEqual(exit_code, 0)
        self.assertEqual(out.getvalue(), "lines: 2\nwords: 3\n")


if __name__ == "__main__":
    unittest.main()
