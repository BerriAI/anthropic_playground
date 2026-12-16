"""Tests for the examples/greet.py CLI."""

import subprocess
import sys
import unittest
from pathlib import Path

GREET = str(Path(__file__).resolve().parent.parent / "examples" / "greet.py")


def run_greet(*args):
    return subprocess.run(
        [sys.executable, GREET, *args],
        capture_output=True,
        text=True,
    )


class TestGreetCLI(unittest.TestCase):
    def test_default_greeting(self):
        result = run_greet("World")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "Hello, World!\n")

    def test_upper_flag(self):
        result = run_greet("--upper", "World")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "HELLO, WORLD!\n")

    def test_shout_flag(self):
        result = run_greet("--shout", "World")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "HELLO, WORLD!\n")

    def test_upper_with_repeat(self):
        result = run_greet("--upper", "--repeat", "2", "World")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "HELLO, WORLD!\nHELLO, WORLD!\n")

    def test_repeat_out_of_range(self):
        result = run_greet("--repeat", "6", "World")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--repeat must be an integer from 1 to 5", result.stderr)


if __name__ == "__main__":
    unittest.main()
