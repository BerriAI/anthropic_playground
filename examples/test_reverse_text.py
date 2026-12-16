import unittest

from reverse_text import reverse_text


class TestReverseText(unittest.TestCase):
    def test_reverse_abc(self):
        self.assertEqual(reverse_text("abc"), "cba")


if __name__ == "__main__":
    unittest.main()
