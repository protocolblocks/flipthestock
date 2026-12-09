#!/usr/bin/env python3
"""Checks for /sources/ and for the data pages no longer carrying notes."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

import build_market_data as market
import build_sources as sources

ROOT = Path(__file__).resolve().parent.parent


class SourcesPageTests(unittest.TestCase):
    def setUp(self):
        self.page = (ROOT / "sources" / "index.html").read_text()

    def test_baked_page_is_current(self):
        self.assertEqual(sources.bake(self.page), self.page)

    def test_title_sitemap_footer(self):
        self.assertIn("<title>Sources and method — Flip the Stock</title>", self.page)
        self.assertIn("<h1>Sources and method</h1>", self.page)
        self.assertIn("https://www.flipthestock.com/sources/", (ROOT / "sitemap.xml").read_text())
        self.assertIn("../sources/", (ROOT / "contact" / "index.html").read_text())

    def test_every_block_has_an_anchor_and_heading(self):
        for anchor in ("market-data", "market-price", "market-holders", "market-holding",
                       "market-comparison", "diamond-hands", "dh-what-is-measured", "dh-bitcoin", "dh-ethereum"):
            self.assertIn('id="%s"' % anchor, self.page)
            self.assertIn('href="#%s"' % anchor, self.page)

    def test_wording_moved_here(self):
        for phrase in ("matches the market cap", "do not include dividends", "Ethplorer",
                       "HODL-waves", "first in, first out", "CryptoKeyhole"):
            self.assertIn(phrase, self.page, phrase)

    def test_data_pages_have_no_notes_and_one_link(self):
        for path, anchor in (("market-data/index.html", "market-data"), ("diamond-hands/index.html", "diamond-hands")):
            text = (ROOT / path).read_text()
            self.assertNotIn("md-note", text, path)
            self.assertNotIn("Sources and method</h3>", text, path)
            self.assertEqual(text.count('<p class="md-sources-link">'), 1, path)
            self.assertIn('<a href="../sources/#%s">Sources and method</a>' % anchor, text, path)
            self.assertIn("md-shows", text, path)  # "What this shows" stays

    def test_market_script_does_not_write_notes(self):
        js = (ROOT / "market-data" / "market-data.js").read_text()
        self.assertNotIn("Sources and method", js)
        self.assertNotIn("holders-method", js)
        self.assertNotIn("snapshot-method", js)

    def test_daily_refresh_leaves_no_notes(self):
        """update_holders calls build_market_data.build(); it must not bring notes back."""
        page = ROOT / "market-data" / "index.html"
        sources_page = ROOT / "sources" / "index.html"
        before, before_sources = page.read_text(), sources_page.read_text()
        try:
            market.build()
            after = page.read_text()
            self.assertEqual(after, before)
            self.assertNotIn("md-note", after)
            self.assertNotIn("Sources and method</h3>", after)
            self.assertEqual(sources_page.read_text(), before_sources)
        finally:
            page.write_text(before)
            sources_page.write_text(before_sources)

    def test_builders_have_no_note_markup(self):
        for name in ("build_market_data.py", "build_diamond_hands.py", "bake_pages.py"):
            text = (ROOT / "_tools" / name).read_text()
            self.assertNotIn('class="md-note"', text, name)


if __name__ == "__main__":
    unittest.main()
