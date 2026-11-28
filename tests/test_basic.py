import json
import os
import tempfile
import unittest

from passagen.generator import entropy_bits, generate, passphrase, pronounceable
from passagen.html_export import export_html
from passagen.vault import Vault, decrypt, encrypt


class TestCrypto(unittest.TestCase):
    def test_roundtrip(self):
        blob = encrypt("pw", "hello world")
        self.assertEqual(decrypt("pw", blob), "hello world")

    def test_wrong_password(self):
        blob = encrypt("pw", "secret")
        with self.assertRaises(ValueError):
            decrypt("wrong", blob)


class TestVault(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, "v.json")
        self.v = Vault(self.path)
        self.v.create("master")
        self.v.add({"title": "GitHub", "username": "mark", "password": "s3cret", "url": "github.com", "notes": ""})

    def test_add_and_find(self):
        self.assertEqual(self.v.find("github"), 0)
        self.assertIsNone(self.v.find("nope"))

    def test_persists(self):
        v2 = Vault(self.path)
        v2.unlock("master")
        self.assertEqual(v2.entries[0]["password"], "s3cret")

    def test_delete(self):
        self.v.delete(0)
        self.assertEqual(len(self.v.entries), 0)


class TestGenerator(unittest.TestCase):
    def test_length(self):
        self.assertEqual(len(generate(24)), 24)

    def test_passphrase(self):
        self.assertEqual(len(passphrase(4).split("-")), 4)

    def test_min_digits(self):
        pw = generate(20, min_digits=3)
        self.assertGreaterEqual(sum(c.isdigit() for c in pw), 3)

    def test_passphrase_capitalize(self):
        pw = passphrase(3, "-", capitalize=True)
        self.assertTrue(all(w[0].isupper() for w in pw.split("-")))

    def test_pronounceable(self):
        self.assertTrue(len(pronounceable(12)) >= 12)

    def test_entropy(self):
        self.assertGreater(entropy_bits(16), 0)


class TestHtml(unittest.TestCase):
    def test_exact(self):
        entries = [{"title": "A", "username": "u", "password": "p@ss", "url": "x.com", "notes": "n"}]
        out = export_html(entries)
        self.assertIn("<td>A</td>", out)
        self.assertIn("<td>p@ss</td>", out)
        self.assertIn("1 entries", out)


if __name__ == "__main__":
    unittest.main()