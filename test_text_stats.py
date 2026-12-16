"""Unit tests for the text_stats CLI."""

import io
import json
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
    def test_plain_text_format(self):
        self.assertEqual(
            text_stats.format_stats({"lines": 2, "words": 5}),
            "lines: 2\nwords: 5",
        )

    def test_json_format(self):
        report = text_stats.format_stats({"lines": 2, "words": 5}, as_json=True)
        self.assertEqual(json.loads(report), {"lines": 2, "words": 5})


class MainTests(unittest.TestCase):
    def run_main(self, argv, stdin_text):
        with mock.patch("sys.stdin", io.StringIO(stdin_text)):
            with mock.patch("sys.stdout", new_callable=io.StringIO) as out:
                exit_code = text_stats.main(argv)
        return exit_code, out.getvalue()

    def test_main_plain_text_output(self):
        exit_code, output = self.run_main([], "hello world\nbye\n")
        self.assertEqual(exit_code, 0)
        self.assertEqual(output, "lines: 2\nwords: 3\n")

    def test_main_json_output(self):
        exit_code, output = self.run_main(["--json"], "hello world\nbye\n")
        self.assertEqual(exit_code, 0)
        self.assertEqual(json.loads(output), {"lines": 2, "words": 3})


if __name__ == "__main__":
    unittest.main()
