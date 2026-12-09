#!/usr/bin/env python3
"""Checks for the Diamond Hands Report page and its data."""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

import build_diamond_hands as build
import update_diamond_hands as update

ROOT = Path(__file__).resolve().parent.parent


class PageTests(unittest.TestCase):
    def setUp(self):
        self.page = (ROOT / "diamond-hands" / "index.html").read_text()

    def test_baked_page_is_current(self):
        self.assertEqual(build.bake(self.page), self.page)

    def test_published_and_linked(self):
        self.assertNotIn("noindex", self.page)
        self.assertNotIn("Preview", self.page)
        self.assertIn("https://www.flipthestock.com/diamond-hands/", (ROOT / "sitemap.xml").read_text())
        self.assertIn('<link rel="canonical" href="https://www.flipthestock.com/diamond-hands/">', self.page)
        for other in ("index.html", "market-data/index.html", "articles/index.html", "404.html", "sources/index.html"):
            text = (ROOT / other).read_text()
            self.assertRegex(text, r'href="(\.\./|/)?(\.\./)?diamond-hands/"', other)
        self.assertRegex(self.page, r'<meta property="og:image" content="https://www.flipthestock.com/assets/diamond-hands-card.jpg\?v=[0-9a-f]{8}">')
        self.assertTrue((ROOT / "assets" / "diamond-hands-card.jpg").is_file())

    def test_carries_one_sources_link_and_no_notes(self):
        self.assertNotIn("md-note", self.page)
        self.assertNotIn("Sources and method</h3>", self.page)
        self.assertEqual(self.page.count('<p class="md-sources-link">'), 1)
        self.assertIn('href="../sources/#diamond-hands"', self.page)

    def test_method_wording_lives_in_sources(self):
        sources = (ROOT / "sources" / "index.html").read_text()
        for title, _ in build.method_sections():
            self.assertIn(">%s</h3>" % title, sources)

    def test_ranked_by_headline_measure(self):
        coins = build.load_coins()
        pcts = [c["pct"] for c in coins]
        self.assertEqual(pcts, sorted(pcts, reverse=True))

    def test_missing_figures_are_labelled_placeholders(self):
        self.assertIn("Data to come", self.page)
        for c in build.load_coins():
            if c["change"] is None:
                self.assertIn(build.cell_change(None), self.page)
        self.assertEqual(build.cell_pct(None).count("—"), 1)
        self.assertNotIn("None", self.page)

    def test_every_real_figure_has_source_and_date(self):
        for c in build.load_coins():
            self.assertTrue(c["source"].get("url"), c["id"])
            self.assertRegex(c["as_of"], r"^\d{4}-\d{2}-\d{2}$")

    def test_formatting(self):
        self.assertEqual(build.pct1(65.706), "65.7%")
        self.assertEqual(build.long_date("2026-12-08"), "8 December 2026")
        self.assertEqual(build.cell_change(7.1), '<td class="num">+7.1 pts</td>')
        self.assertIn("−", build.cell_change(-2.0))

    def test_no_gold_coin_or_scripts_library(self):
        self.assertNotRegex(self.page, r"(?i)coin\.(png|jpg|svg)|chart\.js|d3\.")

    def test_year_before(self):
        self.assertEqual(update.year_before("2026-12-08"), "2025-12-08")
        self.assertEqual(update.year_before("2028-02-29"), "2027-02-28")


if __name__ == "__main__":
    unittest.main()
