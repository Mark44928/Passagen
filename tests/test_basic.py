import unittest

from passagen.generator import entropy_bits, generate, passphrase, passphrase_entropy, pronounceable


class TestGenerator(unittest.TestCase):
    def test_length(self):
        self.assertEqual(len(generate(24)), 24)

    def test_passphrase(self):
        self.assertEqual(len(passphrase(4).split("-")), 4)

    def test_min_digits(self):
        pw = generate(20, min_digits=3)
        self.assertGreaterEqual(sum(c.isdigit() for c in pw), 3)

    def test_min_symbols(self):
        pw = generate(20, min_symbols=2)
        self.assertGreaterEqual(sum(c in "!@#$%^&*()-_=+[]{};:,.?" for c in pw), 2)

    def test_passphrase_capitalize(self):
        pw = passphrase(3, "-", capitalize=True)
        self.assertTrue(all(w[0].isupper() for w in pw.split("-")))

    def test_pronounceable(self):
        self.assertTrue(len(pronounceable(12)) >= 12)

    def test_entropy(self):
        self.assertGreater(entropy_bits(16), 0)
        self.assertGreater(passphrase_entropy(4), 0)

    def test_count(self):
        self.assertEqual(len(generate(8, count=3)), 3)

    def test_grouping(self):
        pw = generate(16, symbols=False, separator="-", group_size=4)
        self.assertEqual(pw.count("-"), 3)


if __name__ == "__main__":
    unittest.main()