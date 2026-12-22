#!/usr/bin/env python3
"""Checks the Weekly Cultural & Historical Archive (data/weeks.json, homepage, /archive/).

Run from the repo root:
    python3 _tools/test_weekly_archive.py
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bake_pages  # noqa: E402
import build_weeks  # noqa: E402

ROOT = bake_pages.ROOT


class WeeklyArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = build_weeks.load_weeks()
        cls.home = (ROOT / "index.html").read_text()
        cls.archive = (ROOT / "archive" / "index.html").read_text()
        cls.css = (ROOT / "site.css").read_text()

    def test_weeks_json_valid_and_synced(self):
        self.assertEqual(build_weeks.validate(self.data), [])
        self.assertFalse(build_weeks.sync(check=True), "library.js weeks is out of date")

    def test_no_excluded_hardship_or_forbidden_handles(self):
        blob = json.dumps(self.data).lower()
        self.assertNotIn("selling-to-survive", blob)
        self.assertNotIn("flipthestock", blob)

    def test_homepage_edition_bar_and_dispatch(self):
        self.assertIn('class="edition-bar"', self.home)
        self.assertIn('data-week-select', self.home)
        self.assertIn('data-week-switch=', self.home)
        self.assertIn('href="archive/"', self.home)
        # Dec 21 story is visible and not orphaned
        self.assertIn("articles/altcoin-daily-interview/", self.home)
        self.assertIn("background: #33251b;", self.css)

    def test_homepage_meme_and_video_of_the_week(self):
        self.assertIn("Meme of the Week", self.home)
        self.assertIn("Video of the Week", self.home)
        self.assertIn("@Cyph3rDruid", self.home)
        self.assertIn("@CountryBitcoin", self.home)

    def test_archive_page_grouped_by_year_and_week(self):
        self.assertIn("<!-- baked:archive-index -->", self.archive)
        self.assertIn('<h2 id="year-2026">2026</h2>', self.archive)
        for ed in self.data["editions"]:
            self.assertIn('id="%s"' % ed["id"], self.archive)
            self.assertIn('../?week=%s' % ed["id"], self.archive)
        # Weekly figures option A order on archive cards
        block = re.search(r'<dl class="aw-fig-list">(.*?)</dl>', self.archive, re.S).group(1)
        labels = re.findall(r"<dt>([^<]+)</dt>", block)
        self.assertEqual(labels, ["Unmoved 1 year+", "Total holders", "Market cap"])

    def test_sitemap_includes_archive(self):
        xml = (ROOT / "sitemap.xml").read_text()
        self.assertIn("<loc>https://www.flipthestock.com/archive/</loc>", xml)


if __name__ == "__main__":
    unittest.main(verbosity=2)
