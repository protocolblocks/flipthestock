#!/usr/bin/env python3
"""Checks the museum-gallery redesign (December 22, 2026): no header price ticker,
the masthead tagline "SPX6900 Art, Culture & Community", and the warm-white / stone
palette with no ft.com salmon, claret or teal left in the stylesheet or theme colour."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ["index.html", "aeons/index.html", "events/index.html", "explained/index.html",
         "contact/index.html", "thanks/index.html", "404.html"]


def pages():
    out = list(PAGES)
    for folder in ("memes", "videos"):
        out += [str(p.relative_to(ROOT)) for p in sorted((ROOT / folder).glob("*/index.html"))
                if 'class="mast"' in p.read_text(encoding="utf-8")]
    return out


class MuseumGalleryTests(unittest.TestCase):
    def test_no_header_price_ticker_anywhere(self):
        for page in pages():
            html = (ROOT / page).read_text(encoding="utf-8")
            self.assertNotIn('class="ticker', html, page)
            self.assertNotIn('class="markets', html, page)
            self.assertNotIn("ticker.js", html, page)
            self.assertNotIn("edition.js", html, page)
        self.assertFalse((ROOT / "ticker.js").exists())
        self.assertNotIn("ticker", (ROOT / "_tools/sync_chrome.py").read_text(encoding="utf-8"))

    def test_tagline(self):
        for page in pages():
            html = (ROOT / page).read_text(encoding="utf-8")
            self.assertIn('<p class="mast-tagline">SPX6900 Art, Culture &amp; Community</p>', html, page)

    def test_gallery_palette(self):
        css = (ROOT / "site.css").read_text(encoding="utf-8")
        self.assertRegex(css, r"--paper:\s*#faf8f5;")
        for old in ("#fff1e5", "#990f3d", "#0d7680", "#f2dfce"):
            self.assertNotIn(old, css.lower(), old)
        self.assertNotIn("fff1e5", (ROOT / "favicon.svg").read_text(encoding="utf-8"))

    def test_theme_colour_matches_gallery_white(self):
        for page in pages():
            html = (ROOT / page).read_text(encoding="utf-8")
            m = re.search(r'<meta name="theme-color" content="([^"]+)">', html)
            self.assertIsNotNone(m, page)
            self.assertEqual(m.group(1).lower(), "#faf8f5", page)


if __name__ == "__main__":
    unittest.main()
