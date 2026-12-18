#!/usr/bin/env python3
"""Checks the Voices link in the top navigation and the homepage "Community voices" strip.

Run from the repo root:
    python3 _tools/test_voices_home.py
"""
from __future__ import annotations

import html
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_articles  # noqa: E402
import build_voices  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def stacks() -> dict:
    code = (
        "global.window=global;"
        "(0,eval)(require('fs').readFileSync('library.js','utf8'));"
        "process.stdout.write(JSON.stringify(global.STACKS))"
    )
    out = subprocess.run(["node", "-e", code], cwd=ROOT, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def pages() -> list[Path]:
    return sorted(
        p for p in ROOT.rglob("*.html")
        if "_tools" not in p.parts and not any(part.startswith(".") for part in p.parts)
    )


def nav(page: str) -> str:
    m = re.search(r'<nav class="nav-links"[^>]*>(.*?)</nav>', page, re.S)
    return m.group(1) if m else ""


class NavTests(unittest.TestCase):
    def test_every_page_nav_links_to_voices(self):
        checked = 0
        for p in pages():
            n = nav(p.read_text())
            if not n:
                continue
            checked += 1
            self.assertEqual(len(re.findall(r">Voices</a>", n)), 1, str(p))
            self.assertRegex(n, r'href="/?(\.\./)*voices/"( aria-current="page")?>Voices</a>', str(p))
        self.assertGreater(checked, 10)

    def test_voices_is_active_only_on_voices_page(self):
        for p in pages():
            n = nav(p.read_text())
            active = 'aria-current="page">Voices</a>' in n
            self.assertEqual(active, p == ROOT / "voices" / "index.html", str(p))

    def test_nav_order_keeps_existing_sections(self):
        labels = re.findall(r">([^<]+)</a>", nav((ROOT / "index.html").read_text()))
        self.assertEqual(labels, ["Home", "Articles", "Voices", "Events", "Memes", "Videos", "Diamond Hands", "Market Data", "Explained"])


class HomeStripTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = (ROOT / "index.html").read_text()
        cls.data = stacks()
        m = re.search(r'<section class="ft-slice voices-strip" id="community-voices"[^>]*>(.*?)</section>', cls.home, re.S)
        assert m, "no community-voices section"
        cls.strip = m.group(1)
        cls.items = re.findall(
            r'<li class="voices-strip-item">(?:<img class="voice-avatar"[^>]*>|<span class="voice-avatar voice-monogram"[^>]*>[^<]*</span>)'
            r'<div class="voices-strip-text"><p class="voices-strip-handle"><a href="voices/#([^"]+)">@([^<]+)</a></p>'
            r'<p class="voices-strip-desc">(.*?)</p><p class="voices-strip-story"><a href="articles/([^/"]+)/">(.*?)</a></p></div></li>',
            cls.strip,
            re.S,
        )

    def test_strip_is_baked_below_latest_and_above_memes(self):
        self.assertIn("<!-- baked:community-voices -->", self.strip)
        latest_end = self.home.index("<!-- /baked:news-grid -->")
        strip_at = self.home.index('id="community-voices"')
        memes_at = self.home.index('id="memes"')
        self.assertLess(latest_end, strip_at)
        self.assertLess(strip_at, memes_at)
        self.assertIn('renderCommunityVoices(document.getElementById("community-voices"))', self.home)

    def test_six_voices_with_heading_and_all_link(self):
        self.assertEqual(len(self.items), 6)
        self.assertIn('<h2 class="ft-slice-head"><a href="voices/">Community voices</a></h2>', self.strip)
        self.assertIn('<a class="more" href="voices/">All voices</a>', self.strip)

    def test_no_duplicates_and_no_flipthestock(self):
        anchors = [i[0] for i in self.items]
        self.assertEqual(len(anchors), len(set(anchors)))
        self.assertNotIn("flipthestock", anchors)
        self.assertNotRegex(self.strip, r"(?i)flipthestock")

    def test_matches_voices_page_order_preferring_described(self):
        articles = build_articles.valid_articles(self.data["articles"])
        # The strip stays article-quoted voices in most-recently-quoted order; /voices/
        # now also sorts by featured memes and videos, so the two orders can differ.
        records = build_voices.quoted_records(articles)
        desc = build_voices.load_descriptions()
        described = [r for r in records if r["handle"].lower() in desc]
        want = (described if len(described) >= 6 else records)[:6]
        self.assertEqual([i[0] for i in self.items], [r["handle"].lower() for r in want])
        voices_page = (ROOT / "voices" / "index.html").read_text()
        page_ids = re.findall(r'<li class="voice-entry" id="([^"]+)"', voices_page)
        positions = [page_ids.index(i[0]) for i in self.items]
        self.assertEqual(len(positions), len(self.items), "every strip voice has a /voices/ card")

    def test_links_descriptions_and_latest_story(self):
        articles = build_articles.valid_articles(self.data["articles"])
        records = {r["handle"].lower(): r for r in build_voices.collect(articles)}
        desc = build_voices.load_descriptions()
        voices_page = (ROOT / "voices" / "index.html").read_text()
        for anchor, handle, description, slug, title in self.items:
            self.assertEqual(anchor, handle.lower())
            self.assertIn('<li class="voice-entry" id="%s"' % anchor, voices_page)
            self.assertEqual(html.unescape(description), desc.get(anchor, build_voices.FALLBACK), anchor)
            latest = records[anchor]["stories"][0]
            self.assertEqual(slug, latest["slug"], anchor)
            self.assertEqual(html.unescape(title), latest["title"], anchor)

    def test_descriptions_in_library_match_data_file(self):
        lib = {k.lower(): v for k, v in (self.data.get("voiceDescriptions") or {}).items()}
        self.assertEqual(lib, build_voices.load_descriptions())

    def test_hero_and_story_slots_unchanged(self):
        grid = re.search(r"<!-- baked:news-grid -->(.*?)<!-- /baked:news-grid -->", self.home, re.S).group(1)
        self.assertNotIn("voices-strip", grid)
        self.assertNotIn("voices/#", grid)
        articles = build_articles.valid_articles(self.data["articles"])
        lead = re.search(r'<div class="ft-lead">(.*?)</div>', grid, re.S).group(1)
        self.assertIn('href="articles/%s/"' % articles[0]["slug"], lead)
        related = re.search(r'<ul class="ft-related">(.*?)</ul>', lead, re.S).group(1)
        self.assertEqual(re.findall(r'href="articles/([^/"]+)/"', related), [a["slug"] for a in articles[1:3]])
        top = re.search(r'aria-label="Top stories".*?<aside class="ft-most"', grid, re.S).group(0)
        self.assertEqual(re.findall(r'<article class="ft-teaser"><a href="articles/([^/"]+)/"', top), [a["slug"] for a in articles[3:6]])
        latest = re.search(r'<ol class="ft-most-list">(.*?)</ol>', grid, re.S).group(1)
        self.assertEqual(re.findall(r'href="articles/([^/"]+)/"', latest), [a["slug"] for a in articles[6:11]])
        self.assertEqual(grid.count('class="event event-compact"'), 2)
        self.assertIn('class="ft-feature ft-feature-fill"', grid)

    def test_css_responsive_grid(self):
        css = (ROOT / "site.css").read_text()
        self.assertRegex(css, r"\.voices-strip-grid \{[^}]*repeat\(3,")
        self.assertRegex(css, r"@media \(max-width: 640px\) \{\s*\.voices-strip-grid \{ grid-template-columns: minmax\(0, 1fr\);")


if __name__ == "__main__":
    unittest.main(verbosity=2)
