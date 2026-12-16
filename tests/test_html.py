"""Parity gate for the HTML edition (js/passagen.js, js/app.js, index.html).

These tests are the static half of the Python <-> JavaScript parity story:
they parse the SOURCES (passagen/generator.py vs js/passagen.js) and assert
the constants, the sampler cap, the strength thresholds, the script wiring
and the docs content all line up. The runtime half lives in
tests/test_html_js.mjs (node), wired into `make check`.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GENERATOR_PY = (ROOT / "passagen" / "generator.py").read_text(encoding="utf-8")
PASSAGEN_JS = (ROOT / "js" / "passagen.js").read_text(encoding="utf-8")
APP_JS = (ROOT / "js" / "app.js").read_text(encoding="utf-8")
INDEX_HTML = (ROOT / "index.html").read_text(encoding="utf-8")


def _py_quoted(name):
    """Extract a simple `NAME = "..."` string constant from generator.py."""
    match = re.search(rf'^{name} = "([^"]*)"', GENERATOR_PY, re.MULTILINE)
    assert match, f"{name} not found in generator.py"
    return match[1]


def _py_wordlist():
    """Extract the WORDLIST tuple from generator.py (implicit concatenation)."""
    match = re.search(r"WORDLIST = \((.*?)\)\.split\(\)", GENERATOR_PY, re.DOTALL)
    assert match, "WORDLIST not found in generator.py"
    chunks = re.findall(r'"([^"]*)"', match.group(1))
    return "".join(chunks).split()


def _js_quoted(name):
    """Extract `var NAME = "...";` from passagen.js."""
    match = re.search(rf'var {name} = "([^"]*)";', PASSAGEN_JS)
    assert match, f"{name} not found in passagen.js"
    return match[1]


def _js_wordlist():
    """Extract the JS WORDLIST array literal from passagen.js."""
    match = re.search(r"var WORDLIST = \[(.*?)\];", PASSAGEN_JS, re.DOTALL)
    assert match, "WORDLIST array not found in passagen.js"
    return re.findall(r'"([^"]*)"', match.group(1))


class TestConstantsParity(unittest.TestCase):
    def test_wordlist_identical(self):
        py_words = _py_wordlist()
        js_words = _js_wordlist()
        self.assertEqual(py_words, js_words)
        self.assertEqual(len(py_words), 72)

    def test_string_constants_identical(self):
        for name in ("SYMBOLS", "AMBIGUOUS", "SIMILAR", "VOWELS", "CONSONANTS"):
            self.assertEqual(
                _py_quoted(name),
                _js_quoted(name),
                f"{name} differs between generator.py and passagen.js",
            )

    def test_sampler_cap_identical(self):
        match = re.search(r"_MAX_SAMPLE_ATTEMPTS = (\d[\d_]*)", GENERATOR_PY)
        self.assertIsNotNone(match, "sampler cap not found in generator.py")
        py_cap = int(match.group(1).replace("_", ""))
        js_match = re.search(r"var MAX_SAMPLE_ATTEMPTS = (\d+);", PASSAGEN_JS)
        self.assertIsNotNone(js_match, "sampler cap not found in passagen.js")
        self.assertEqual(py_cap, int(js_match.group(1)))
        self.assertEqual(py_cap, 50000)
        # the JS cap message must render the constant, not a re-typed number
        self.assertIn("MAX_SAMPLE_ATTEMPTS +", PASSAGEN_JS)

    def test_strength_thresholds_identical(self):
        py_pairs = re.findall(
            r'if bits < (\d+):\s*\n\s*return "([^"]+)"', GENERATOR_PY
        )
        js_pairs = re.findall(
            r'if \(bits < (\d+)\) return "([^"]+)";', PASSAGEN_JS
        )
        self.assertEqual(len(py_pairs), 4)
        self.assertEqual(py_pairs, js_pairs)
        # the fall-through label must match too
        self.assertIn('return "very strong"', GENERATOR_PY)
        self.assertIn('return "very strong"', PASSAGEN_JS)


class TestPassagenJsPurity(unittest.TestCase):
    def test_no_math_random(self):
        self.assertNotIn("Math.random", PASSAGEN_JS)
        self.assertNotIn("Math.random", APP_JS)

    def test_no_network_calls(self):
        for source, label in ((PASSAGEN_JS, "passagen.js"), (APP_JS, "app.js")):
            self.assertNotIn("fetch(", source, f"{label} contains fetch(")
            self.assertNotIn("XMLHttpRequest", source)
            self.assertNotIn("import(", source, f"{label} contains import(")
            self.assertNotIn("sendBeacon", source)
            self.assertNotIn("WebSocket", source)

    def test_passagen_js_is_dom_free(self):
        # js/passagen.js is a PURE port: no DOM access of any kind.
        self.assertNotIn("document", PASSAGEN_JS)
        self.assertNotIn("getElementById", PASSAGEN_JS)

    def test_csprng_rejection_sampling(self):
        # the exa-verified unbiased-integer pattern must be present
        self.assertIn("crypto.getRandomValues", PASSAGEN_JS)
        self.assertIn("Math.floor(2 ** 32 / max) * max", PASSAGEN_JS)

    def test_dual_export(self):
        self.assertIn("window.Passagen = Passagen;", PASSAGEN_JS)
        self.assertIn("module.exports = Passagen;", PASSAGEN_JS)


class TestIndexHtmlWiring(unittest.TestCase):
    def test_stylesheet_and_scripts_referenced_in_order(self):
        self.assertIn('href="css/styles.css"', INDEX_HTML)
        pos_passagen = INDEX_HTML.find('src="js/passagen.js"')
        pos_app = INDEX_HTML.find('src="js/app.js"')
        self.assertNotEqual(pos_passagen, -1, "js/passagen.js not referenced")
        self.assertNotEqual(pos_app, -1, "js/app.js not referenced")
        self.assertLess(pos_passagen, pos_app, "passagen.js must load before app.js")
        # classic scripts only: no type="module"
        self.assertNotIn('type="module"', INDEX_HTML)

    def test_docs_content_preserved(self):
        # spot-checks against the original landing page body
        self.assertIn("<h2>Quick start</h2>", INDEX_HTML)
        self.assertIn("python3 -m passagen", INDEX_HTML)
        self.assertIn("MIT · Termux + Linux", INDEX_HTML)
        self.assertIn("Dependency-free password generator", INDEX_HTML)
        self.assertIn("<h1", INDEX_HTML)
        self.assertIn("Passagen", INDEX_HTML)

    def test_meta_tags_preserved(self):
        self.assertIn('<meta property="og:title"', INDEX_HTML)
        self.assertIn('<meta property="og:description"', INDEX_HTML)
        self.assertIn('<meta name="twitter:card"', INDEX_HTML)
        self.assertIn('<meta name="twitter:description"', INDEX_HTML)
        self.assertIn('application/ld+json', INDEX_HTML)
        self.assertIn('rel="canonical"', INDEX_HTML)

    def test_security_note_present(self):
        self.assertIn(
            "Generated entirely in your browser with the Web Crypto CSPRNG "
            "— nothing is sent anywhere, nothing is stored.",
            INDEX_HTML,
        )

    def test_no_inline_styles_or_landing_style_block(self):
        # the landing styles moved to css/styles.css
        self.assertNotIn("<style>", INDEX_HTML)


class TestAgentDocs(unittest.TestCase):
    def test_agents_md_is_crush_md(self):
        agents = (ROOT / "AGENTS.md").read_bytes()
        crush = (ROOT / "CRUSH.md").read_bytes()
        self.assertGreater(len(agents), 0)
        self.assertEqual(agents, crush, "AGENTS.md and CRUSH.md must be byte-identical")


if __name__ == "__main__":
    unittest.main()