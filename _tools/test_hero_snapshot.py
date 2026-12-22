#!/usr/bin/env python3
"""Checks for the contained homepage hero and its Market snapshot (15 Dec 2026)."""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bake_pages  # noqa: E402
import hero_snapshot  # noqa: E402

ROOT = bake_pages.ROOT


class ContainedHero(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = (ROOT / "index.html").read_text()
        cls.grid = re.search(r"<!-- baked:news-grid -->(.*?)<!-- /baked:news-grid -->", cls.home, re.S).group(1)
        cls.css = (ROOT / "site.css").read_text()
        cls.library = (ROOT / "library.js").read_text()

    def test_lead_dek_is_outside_the_headline_link(self):
        lead = re.search(r'<div class="ft-lead">(.*?)<p class="ft-stamp"', self.grid, re.S).group(1)
        self.assertRegex(lead, r'<a href="articles/[^"]+/"><p class="ft-tag">[^<]*</p><h2>.*?</h2></a><p class="ft-dek">')

    def test_market_snapshot_block_in_next_gathering_column(self):
        box = re.search(r'<aside class="ft-picks next-box".*?</aside>', self.grid, re.S).group(0)
        self.assertIn('<div class="hero-extra hero-market">', box)
        self.assertLess(box.index("All gatherings"), box.index("hero-market"))
        self.assertIn(">This Week’s Numbers</a>", box)
        rows = re.findall(r'<span class="hm-k">([^<]+)</span><span class="hm-v">([^<]+)</span>', box)
        self.assertEqual([k for k, _ in rows], ["Unmoved 1 year+", "Total holders", "Market cap"])
        self.assertIn('<a class="hm-row" href="diamond-hands/">', box)
        self.assertIn('<a class="more" href="market-data/">Market data</a>', box)
        self.assertIn('<a class="more" href="diamond-hands/">Diamond hands</a>', box)
        self.assertEqual(box.count('class="event event-compact"'), 2)

    def test_snapshot_figures_come_from_the_data_files(self):
        snap = hero_snapshot.snapshot()
        holding = json.loads((ROOT / "data" / "holding-periods.json").read_text())
        holders = json.loads((ROOT / "data" / "holders.json").read_text())
        self.assertAlmostEqual(snap["unmoved_1y_pct"], round(sum(b["pct"] for b in holding["bands"]), 1))
        self.assertEqual(snap["holders_total"], holders["total"])
        block = re.search(r"heroSnapshot: (\{.*?\}),\n  /\* /heroSnapshot \*/", self.library, re.S)
        self.assertIsNotNone(block, "library.js has no generated heroSnapshot")
        self.assertEqual(json.loads(block.group(1)), snap, "library.js heroSnapshot is out of date; run bake_pages.py")
        box = re.search(r'<div class="hero-extra hero-market">.*?</aside>', self.grid, re.S).group(0)
        self.assertIn('<span class="hm-v">%.1f%%</span>' % snap["unmoved_1y_pct"], box)
        self.assertIn('<span class="hm-v">{:,}</span>'.format(holders["total"]), box)
        self.assertNotIn("heroSnapshot", self.home)

    def test_contained_layout_css(self):
        self.assertNotIn("grid-template-columns: 355px minmax(0, 1fr) 213px", self.css)
        wide = re.search(r"@media \(min-width: 981px\) \{\s*body\.home \.front \{ padding-top: 0; \}\s*body\.home \.ft-hero \{(.*?)\}", self.css, re.S)
        self.assertIsNotNone(wide)
        self.assertIn("grid-template-columns: minmax(0, 1fr) 300px", wide.group(1))
        self.assertIn("background: var(--wheat)", wide.group(1))
        self.assertRegex(self.css, r"body\.home \.ft-feature-fill \.ft-feature-pic \{ aspect-ratio: 16 / 9; \}")
        self.assertRegex(self.css, r"body\.home \.voices-strip \.voices-strip-all \{ border-top: 0; padding-top: 0; \}")
        # Shared container width, unchanged.
        self.assertRegex(self.css, r"--wrap:\s*1180px;")
        # Lead headline stays below the masthead (64px desktop, 36px phone).
        self.assertIn("body.home .ft-lead h2 { font-size: 40px; margin-bottom: 0; }", self.css)
        self.assertIn("body.home .ft-lead h2 { font-size: 28px; }", self.css)


    def test_article_lead_image_is_16x9_within_article_column(self):
        css = (ROOT / "site.css").read_text()
        rule = re.search(r"\.article:not\(\.media-item\) \.article-pic img \{(.*?)\}", css, re.S)
        self.assertIsNotNone(rule, "article lead image 16:9 rule missing")
        self.assertIn("aspect-ratio: 16 / 9", rule.group(1))
        self.assertIn("object-fit: cover", rule.group(1))
        self.assertIn("object-position: center", rule.group(1))
        self.assertNotRegex(rule.group(1), r"(?<![-a-z])width:")
        page = (ROOT / "articles" / "back-to-holding" / "index.html").read_text()
        self.assertIn('<article class="article">', page)
        self.assertIn('<figure class="article-pic">', page)
        # Share image keeps the file's own size.
        self.assertRegex(page, r'og:image:width" content="\d+"')


if __name__ == "__main__":
    unittest.main()
