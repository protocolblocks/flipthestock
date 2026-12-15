#!/usr/bin/env python3
"""Checks the "Voices in this story" line and the quoted handles in Share on X.

Run from the repo root:
    python3 _tools/test_voices.py
    node _tools/test_voices.js
"""
from __future__ import annotations

import html
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_articles  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
HANDLE_RE = re.compile(r"^[A-Za-z0-9_]{1,15}$")


def stacks() -> dict:
    code = (
        "global.window=global;"
        "(0,eval)(require('fs').readFileSync('library.js','utf8'));"
        "process.stdout.write(JSON.stringify(global.STACKS))"
    )
    out = subprocess.run(["node", "-e", code], cwd=ROOT, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def share_href(page: str) -> str:
    m = re.search(r'<p class="share">\s*<a href="([^"]+)"', page)
    assert m, "no Share on X link"
    return html.unescape(m.group(1))


def share_text(page: str) -> str:
    return parse_qs(urlsplit(share_href(page)).query)["text"][0]


class VoicesHelperTests(unittest.TestCase):
    def test_normalises_handles(self):
        got = build_articles.article_voices(
            {"voices": ["@Alice", " bob ", "ALICE", "", "bad handle", "way_too_long_handle_x", 7, None]}
        )
        self.assertEqual(got, ["Alice", "bob"])

    def test_missing_or_odd_voices_is_empty(self):
        self.assertEqual(build_articles.article_voices({}), [])
        self.assertEqual(build_articles.article_voices({"voices": None}), [])
        self.assertEqual(build_articles.article_voices({"voices": 3}), [])
        self.assertEqual(build_articles.article_voices({"voices": "@Solo"}), ["Solo"])

    def test_flipthestock_is_dropped(self):
        self.assertEqual(
            build_articles.article_voices({"voices": ["FlipTheStock", "@flipthestock", "FLIPTHESTOCK", "ok_one"]}),
            ["ok_one"],
        )

    def test_share_text_unchanged_without_voices(self):
        self.assertEqual(build_articles.share_text("A headline", []), "A headline")

    def test_share_text_appends_voices(self):
        self.assertEqual(
            build_articles.share_text("A headline", ["one", "two"]),
            "A headline — with @one @two",
        )

    def test_share_text_caps_many_handles(self):
        many = ["handle_%d" % i for i in range(9)]
        text = build_articles.share_text("Short title", many)
        self.assertEqual(text.count("@"), build_articles.MAX_SHARE_VOICES)

    def test_share_text_fits_x_limit(self):
        long_title = "x" * 240
        text = build_articles.share_text(long_title, ["someone", "another"])
        self.assertLessEqual(build_articles._x_len(text) + 1 + 23, 280)
        self.assertEqual(build_articles.share_text("y" * 250, ["someone"]), "y" * 250)


class VoicesPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.articles = stacks()["articles"]

    def page(self, slug: str) -> str:
        return (ROOT / "articles" / slug / "index.html").read_text()

    def test_library_voices_are_clean(self):
        for a in self.articles:
            if "voices" not in a:
                continue
            self.assertIsInstance(a["voices"], list, a["slug"])
            self.assertTrue(a["voices"], "%s has an empty voices list; omit it instead" % a["slug"])
            for h in a["voices"]:
                self.assertIsInstance(h, str, a["slug"])
                self.assertFalse(h.startswith("@"), a["slug"] + ": store " + h + " without the @")
                self.assertRegex(h, HANDLE_RE, a["slug"])
                self.assertNotEqual(h.lower(), "flipthestock", a["slug"])

    def test_known_stories(self):
        by_slug = {a["slug"]: a for a in self.articles}
        self.assertEqual(by_slug["rewards-in-spx6900"]["voices"], ["Beliveinspx6900", "SPXReigns", "aeonwassie"])
        for slug in ("barcelona-in-may", "crypto-needs-an-enemy", "murad-doubles-down"):
            self.assertTrue(by_slug[slug].get("voices"), slug)
        for slug in ("hidden-utility", "belief-is-the-asset", "origin-story", "two-sentences", "ethereum-is-home"):
            self.assertNotIn("voices", by_slug[slug], slug)

    def test_voices_line_rendered_when_present(self):
        seen = 0
        for a in self.articles:
            voices = build_articles.article_voices(a)
            page = self.page(a["slug"])
            if not voices:
                self.assertNotIn("article-voices", page, a["slug"])
                self.assertNotIn("Voices in this story", page, a["slug"])
                continue
            seen += 1
            m = re.search(r"</div>\s*(<p class=\"article-voices\">.*?</p>)\s*(<figure|<!--|<div class=\"article-body\")", page, re.S)
            self.assertIsNotNone(m, "%s: voices line should sit right under the byline" % a["slug"])
            line = m.group(1)
            self.assertIn("Voices in this story: ", line)
            byline_end = page.index('<div class="byline">')
            self.assertLess(byline_end, page.index("article-voices"), a["slug"])
            found = re.findall(
                r'<a href="\.\./\.\./voices/#([a-z0-9_]+)">@([A-Za-z0-9_]+)</a> '
                r'<a class="voice-x" href="https://x\.com/([A-Za-z0-9_]+)" target="_blank" rel="noopener noreferrer"',
                line,
            )
            self.assertEqual([f[0] for f in found], [v.lower() for v in voices], a["slug"])
            self.assertEqual([f[1] for f in found], voices, a["slug"])
            self.assertEqual([f[2] for f in found], voices, a["slug"])
        self.assertGreater(seen, 0)

    def test_share_on_x_includes_voices(self):
        for a in self.articles:
            voices = build_articles.article_voices(a)
            text = share_text(self.page(a["slug"]))
            if not voices:
                self.assertEqual(text, a["title"], a["slug"])
                continue
            self.assertTrue(text.startswith(a["title"] + " — with @"), "%s: %r" % (a["slug"], text))
            tagged = re.findall(r"@([A-Za-z0-9_]+)", text)
            self.assertEqual(tagged, voices[: len(tagged)], a["slug"])
            self.assertGreaterEqual(len(tagged), 1, a["slug"])
            self.assertLessEqual(len(tagged), build_articles.MAX_SHARE_VOICES, a["slug"])
            self.assertLessEqual(len(text) + 1 + 23, 280, a["slug"])
            self.assertEqual(parse_qs(urlsplit(share_href(self.page(a["slug"]))).query)["url"][0],
                                 "https://www.flipthestock.com/articles/%s/" % a["slug"])

    def test_flipthestock_never_credited(self):
        for path in sorted((ROOT / "articles").glob("*/index.html")):
            page = path.read_text()
            self.assertNotRegex(page, r"(?i)x\.com/flipthestock\b", str(path))
            self.assertNotRegex(page, r"(?i)@flipthestock\b", str(path))
            self.assertNotRegex(share_text(page) if 'class="share"' in page else "", r"(?i)flipthestock", str(path))
        for a in self.articles:
            for h in a.get("voices") or []:
                self.assertNotEqual(str(h).lstrip("@").lower(), "flipthestock")

    def test_css_styles_voices_line(self):
        css = (ROOT / "site.css").read_text()
        self.assertIn(".article-voices", css)


if __name__ == "__main__":
    unittest.main(verbosity=2)
