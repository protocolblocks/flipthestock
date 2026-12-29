#!/usr/bin/env python3
"""Checks the December 29, 2026 visual additions: the homepage scroll hint, the
Aeons artists' wall, the Events exhibition listing, and the two homepage pointers
to The Year in Art (day counter and closing strip)."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


class VisualPagesTests(unittest.TestCase):
    def test_scroll_hint_on_homepage(self):
        html = read("index.html")
        hero = html[html.index('id="art-hero"'):html.index("</section>", html.index('id="art-hero"'))]
        self.assertIn('class="art-scroll-hint" href="#art-gallery"', hero)
        self.assertIn(">Scroll to see the gallery<", hero)
        self.assertIn(">Swipe up<", hero)
        self.assertIn('class="art-scroll-arrow"', hero)
        css = read("site.css")
        self.assertIn(".art-scroll-hint.is-hidden", css)
        self.assertIn("color: #181817;", css)
        self.assertIn("@keyframes art-scroll-bob", css)
        self.assertRegex(css, r"prefers-reduced-motion: reduce\) \{\s*\.art-scroll-arrow \{ animation: none;")
        js = read("gallery.js")
        self.assertIn("setupScrollHint()", js)
        self.assertIn('hint.classList.toggle("is-hidden", y > 24)', js)

    def test_aeons_artists_wall(self):
        html = read("aeons/index.html")
        entries = re.findall(r'<li class="voice-entry" id="([^"]+)"', html)
        self.assertGreaterEqual(len(entries), 34)
        self.assertEqual(html.count('<div class="voice-hang">'), len(entries))
        self.assertEqual(html.count('class="voice-work '), len(entries))
        self.assertEqual(html.count('<p class="voice-label">'), len(entries))
        self.assertIn("gallery.js", html)
        self.assertIn("Each card links to their featured works, newest first.", html)
        for href in re.findall(r'class="voice-work [^"]+" href="([^"]+)"', html):
            self.assertTrue((ROOT / "aeons" / href).resolve().exists(), href)
        self.assertNotIn("FlipTheStock", html)

    def test_events_exhibition_listing(self):
        html = read("events/index.html")
        self.assertIn('class="ev-next ev-online"', html)
        self.assertRegex(html, r'<div class="ev-next-when"><div class="ev-date"')
        self.assertIn("ev-in-person", html)
        self.assertIn("calendar.ics", html)
        self.assertIn("gallery.js", html)
        css = read("site.css")
        self.assertIn('#stack .ev-online .kicker::before', css)
        self.assertIn('#stack .event-band[aria-label="Regulars"]', css)

    def test_year_pointers_on_homepage(self):
        html = read("index.html")
        count = re.search(r'id="art-day-count"><!-- baked:art-day-count -->(.*?)<!-- /baked', html, re.S).group(1)
        m = re.search(r'<a class="art-day-link" href="wall/">Day (\d+) of (\d+)', count)
        self.assertIsNotNone(m)
        self.assertEqual(m.group(2), "365")
        self.assertGreaterEqual(int(m.group(1)), 36)
        self.assertIn("See the year", count)
        self.assertLess(html.index('class="art-filters"'), html.index('id="art-day-count"'))
        strip = re.search(r'id="year-strip"[^>]*><!-- baked:year-strip -->(.*?)<!-- /baked', html, re.S).group(1)
        self.assertIn('<a class="year-strip-link" href="wall/"', strip)
        self.assertEqual(len(re.findall(r'class="year-strip-tile[ "]', strip)), 365)
        self.assertIn("The Year in Art</span>", strip)
        self.assertLess(html.index("<!-- /baked:art-gallery -->"), html.index('id="year-strip"'))
        css = read("site.css")
        self.assertRegex(css, r"\.year-strip-tiles \{[^}]*repeat\(37,")


if __name__ == "__main__":
    unittest.main()
