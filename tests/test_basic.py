import unittest

from passagen.generator import (
    entropy_bits,
    generate,
    passphrase,
    passphrase_entropy,
    pronounceable,
    strength_label,
)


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

    def test_strength_label(self):
        self.assertEqual(strength_label(10), "very weak")
        self.assertEqual(strength_label(50), "weak")
        self.assertEqual(strength_label(70), "fair")
        self.assertEqual(strength_label(100), "strong")
        self.assertEqual(strength_label(200), "very strong")

    def test_strength_label_monotonic(self):
        labels = [strength_label(b) for b in range(0, 256, 8)]
        ranks = {"very weak": 0, "weak": 1, "fair": 2, "strong": 3, "very strong": 4}
        self.assertEqual(labels, sorted(labels, key=ranks.get))

    def test_forbid(self):
        pw = generate(32, forbid="abc")
        self.assertFalse(set(pw) & set("abc"))

    def test_max_consecutive(self):
        pw = generate(40, max_consecutive=2)
        self.assertFalse(any(pw[i] == pw[i + 1] for i in range(len(pw) - 1)))


    def test_wordlist_unique(self):
        from passagen.generator import WORDLIST

        self.assertEqual(len(WORDLIST), len(set(WORDLIST)))

    def test_min_digits_unsatisfiable_raises(self):
        with self.assertRaises(ValueError):
            generate(20, digits=False, min_digits=1)

    def test_min_symbols_unsatisfiable_raises(self):
        with self.assertRaises(ValueError):
            generate(20, symbols=False, min_symbols=1)

    def test_min_sum_exceeds_length_raises(self):
        with self.assertRaises(ValueError):
            generate(8, min_digits=5, min_symbols=5)

    def test_max_consecutive_one_raises(self):
        with self.assertRaises(ValueError):
            generate(20, max_consecutive=1)

    def test_pronounceable_entropy(self):
        import math

        from passagen.generator import pronounceable_entropy

        self.assertAlmostEqual(
            pronounceable_entropy(12, digits=False, symbols=False),
            6 * math.log2(21 * 5),
            places=6,
        )
        self.assertGreater(pronounceable_entropy(14), pronounceable_entropy(12))
        self.assertGreater(
            pronounceable_entropy(12), pronounceable_entropy(12, digits=False)
        )
        self.assertGreater(
            pronounceable_entropy(12), pronounceable_entropy(12, symbols=False)
        )

    def test_generate_length_zero_raises(self):
        # regression: length=0 used to return an empty-string "password"
        with self.assertRaises(ValueError):
            generate(0)

    def test_generate_count_zero_raises(self):
        # regression: count=0 used to crash with IndexError
        with self.assertRaises(ValueError):
            generate(8, count=0)

    def test_passphrase_zero_words_raises(self):
        # regression: words=0 used to return an empty-string passphrase
        with self.assertRaises(ValueError):
            passphrase(0)

    def test_pronounceable_zero_length_raises(self):
        # regression: length=0 used to return just the digit/symbol tails
        with self.assertRaises(ValueError):
            pronounceable(0)

    def test_empty_pool_raises(self):
        with self.assertRaises(ValueError):
            generate(16, upper=False, lower=False, digits=False, symbols=False)

    def test_entropy_empty_pool_raises(self):
        with self.assertRaises(ValueError):
            entropy_bits(16, upper=False, lower=False, digits=False, symbols=False)

    def test_forbid_everything_raises_not_forbidden_output(self):
        # regression: an empty pool used to silently fall back to lowercase,
        # emitting exactly the characters the user had forbidden
        import string

        forbidden = (
            string.ascii_lowercase + string.ascii_uppercase
            + string.digits + "!@#$%^&*()-_=+[]{};:,.?"
        )
        with self.assertRaises(ValueError):
            generate(16, forbid=forbidden)

    def test_pool_is_deduplicated(self):
        # regression: overlapping custom characters used to bias sampling and
        # inflate the entropy estimate
        self.assertEqual(entropy_bits(16, custom_allowed="a"), entropy_bits(16))
        self.assertEqual(
            entropy_bits(16, custom_allowed="abc123"), entropy_bits(16)
        )

    def test_single_char_pool_max_consecutive_raises(self):
        # regression: this used to spin forever in the rejection sampler
        with self.assertRaises(ValueError):
            generate(
                5,
                upper=False,
                lower=False,
                digits=False,
                symbols=False,
                custom_allowed="a",
                max_consecutive=2,
            )

    def test_unsampleable_constraints_raise_promptly(self):
        # regression: min_digits == length used to hang the rejection sampler
        with self.assertRaises(ValueError):
            generate(16, min_digits=16)

    def test_tight_min_digits_still_succeeds(self):
        # the attempt cap must not reject constraints that sampling can meet
        pw = generate(16, min_digits=8)
        self.assertEqual(len(pw), 16)
        self.assertGreaterEqual(sum(c.isdigit() for c in pw), 8)

    def test_passphrase_entropy_counts_extras(self):
        import math

        base = passphrase_entropy(4)
        self.assertAlmostEqual(
            passphrase_entropy(4, include_number=True), base + math.log2(10), places=6
        )
        self.assertAlmostEqual(
            passphrase_entropy(4, append_symbol=True),
            base + math.log2(len("!@#$%^&*()-_=+[]{};:,.?")),
            places=6,
        )
        self.assertAlmostEqual(
            passphrase_entropy(4, include_number=True, append_symbol=True),
            base + math.log2(10) + math.log2(23),
            places=6,
        )

    def test_strength_label_boundaries(self):
        self.assertEqual(strength_label(44.9), "very weak")
        self.assertEqual(strength_label(45), "weak")
        self.assertEqual(strength_label(59.9), "weak")
        self.assertEqual(strength_label(60), "fair")
        self.assertEqual(strength_label(79.9), "fair")
        self.assertEqual(strength_label(80), "strong")
        self.assertEqual(strength_label(127.9), "strong")
        self.assertEqual(strength_label(128), "very strong")


if __name__ == "__main__":
    unittest.main()