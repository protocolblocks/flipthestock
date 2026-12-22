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

    def test_homepage_issue_header_without_dispatch_or_arrows(self):
        self.assertIn('class="edition-bar"', self.home)
        self.assertIn('data-week-select', self.home)
        self.assertNotIn("edition-archive-link", self.home)
        self.assertIn('<span class="edition-kicker">Edition</span>', self.home)
        self.assertIn('<span class="edition-title">Week 51 · Dec 14–20, 2026</span>', self.home)
        self.assertIn("Published every Sunday evening", self.home)
        self.assertNotIn("edition-btn", self.home)
        self.assertNotIn("← Older", self.home)
        self.assertNotIn("Newer →", self.home)
        self.assertNotIn("dispatch-strip", self.home)
        self.assertNotIn("New in Week 52", self.home)
        self.assertIn("background: #33251b;", self.css)

    def test_in_progress_weeks_are_not_public(self):
        pending = [e for e in self.data["editions"] if e.get("status") == "in_progress"]
        for ed in pending:
            self.assertNotIn('<option value="%s"' % ed["id"], self.home)
            self.assertNotIn('id="%s"' % ed["id"], self.archive)
            self.assertNotIn("week=%s" % ed["id"], self.home)
        # The in-progress week's story stays live at its own URL.
        for ed in pending:
            if ed.get("leadStory"):
                self.assertTrue((ROOT / "articles" / ed["leadStory"] / "index.html").is_file())

    def test_week_brief_baked_for_default_edition(self):
        ed = next(e for e in self.data["editions"] if e["id"] == self.data["defaultEdition"])
        self.assertTrue(ed.get("brief"))
        self.assertIn("This Week in Brief", self.home)
        self.assertIn(ed["brief"], self.home)
        for e in self.data["editions"]:
            if e.get("status") != "in_progress":
                self.assertTrue(e.get("brief"), e["id"])
                self.assertNotIn("—", e["brief"], e["id"])

    def test_issue_scoped_headings_and_masthead_tagline(self):
        for label in ("Also This Week", "Meme of the Week", "Video of the Week", "Voices of the Week", "This Week’s Numbers"):
            self.assertIn(label, self.home, label)
        self.assertIn('<p class="mast-tagline">The weekly archive of the SPX6900 community</p>', self.home)
        nav = re.search(r'<nav class="nav-links"[^>]*>(.*?)</nav>', self.home, re.S).group(1)
        self.assertEqual(re.findall(r">([^<]+)</a>", nav), ["This Week", "Archive", "Voices", "Explained"])
        foot = self.home[self.home.index("<!-- chrome:footer -->"):]
        for href in ("articles/", "memes/", "videos/", "events/", "market-data/"):
            self.assertIn('href="%s"' % href, foot, href)

    def test_homepage_meme_and_video_of_the_week(self):
        self.assertIn("Meme of the Week", self.home)
        self.assertIn("Video of the Week", self.home)
        self.assertIn("@Cyph3rDruid", self.home)
        self.assertIn("@CountryBitcoin", self.home)

    def test_archive_page_grouped_by_year_and_week(self):
        self.assertIn("<!-- baked:archive-index -->", self.archive)
        self.assertIn('<h2 id="year-2026">2026</h2>', self.archive)
        for ed in self.data["editions"]:
            if ed.get("status") == "in_progress":
                continue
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
