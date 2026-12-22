#!/usr/bin/env python3
"""Checks the /voices/ search box, pagination markup, and anchors.

Run from the repo root:
    python3 _tools/test_voices_pagination.py
    node _tools/test_voices_pagination.js   # headless Chrome behaviour check
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "voices" / "index.html"
GEN = ROOT / "_tools" / "build_voices.py"


class VoicesPaginationMarkupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = PAGE.read_text()
        cls.gen = GEN.read_text()

    def test_search_input_present_and_labelled(self):
        self.assertRegex(self.page, r'<div class="voices-search" role="search" hidden>')
        # Search sits inside the Sort by toolbar row, to its right.
        bar = self.page.index('<div class="voices-bar">')
        self.assertLess(bar, self.page.index('class="voices-sort"'))
        self.assertLess(self.page.index('class="voices-sort"'), self.page.index('id="voices-search"'))
        self.assertLess(self.page.index('id="voices-search"'), self.page.index('</div>', self.page.index('id="voices-search"') + 200))
        # Status line sits below the toolbar and above the list.
        self.assertLess(self.page.index('<div class="voices-bar">'), self.page.index('class="voices-status"'))
        self.assertRegex(self.page, r'<input class="voices-search-input" id="voices-search" type="search"')
        self.assertIn('<label class="voices-search-label" for="voices-search">Search voices</label>', self.page)
        self.assertIn('placeholder="Search voices by handle or topic&#8230;"', self.page)
        self.assertRegex(self.page, r'<p class="voices-status" role="status" aria-live="polite" hidden>')
        # The search box sits above the directory list.
        self.assertLess(self.page.index('id="voices-search"'), self.page.index('<ol class="voices-list voices-grid">'))

    def test_pagination_container_below_list(self):
        self.assertIn('<nav class="voices-pager" aria-label="Voices pages" hidden></nav>', self.page)
        self.assertLess(self.page.index("</ol>", self.page.index('<ol class="voices-list voices-grid">')),
                        self.page.index('class="voices-pager"'))

    def test_all_entries_and_anchors_stay_in_html(self):
        entries = re.findall(r'<li class="voice-entry" id="([a-z0-9_]+)"([^>]*)>', self.page)
        self.assertGreater(len(entries), 0)
        for anchor, attrs in entries:
            self.assertNotIn("hidden", attrs, anchor)
            self.assertIn('data-search="', attrs, anchor)
        # Every article link to /voices/#handle lands on an entry that is in the page.
        ids = {a for a, _ in entries}
        linked = set()
        for folder in ("memes", "videos"):
            for path in (ROOT / folder).glob("*/index.html"):
                linked.update(re.findall(r'href="\.\./\.\./voices/#([a-z0-9_]+)"', path.read_text()))
        self.assertTrue(linked)
        self.assertEqual(linked - ids, set())

    def test_search_text_covers_handle_description_and_titles(self):
        m = re.search(r'<li class="voice-entry" id="([^"]+)"[^>]*data-search="([^"]*)"', self.page)
        self.assertIsNotNone(m)
        self.assertIn(m.group(1), m.group(2))
        block = re.search(r'<li class="voice-entry" id="%s".*?</li>' % re.escape(m.group(1)), self.page, re.S).group(0)
        for title in re.findall(r'<li><a href="\.\./(?:memes|videos)/[^"]+/">([^<]+)</a>', block):
            import html
            self.assertIn(html.unescape(title).lower(), html.unescape(m.group(2)))

    def test_script_paginates_twenty_and_handles_hash(self):
        self.assertIn("var PAGE_SIZE = 20;", self.page)
        self.assertIn('b.setAttribute("aria-current", "page")', self.page)
        self.assertIn('window.addEventListener("hashchange", revealHash);', self.page)
        self.assertIn('aria-current="page"', self.gen)

    def test_css_hides_paged_entries_and_styles_controls(self):
        css = (ROOT / "site.css").read_text()
        self.assertIn(".voices-grid .voice-entry[hidden] { display: none; }", css)
        for sel in (".voices-search-input", ".voices-status", ".voices-pager", ".voices-page[aria-current=\"page\"]"):
            self.assertIn(sel, css)

    def test_generated_page_is_current(self):
        import sys
        sys.path.insert(0, str(ROOT / "_tools"))
        import build_voices
        self.assertFalse(build_voices.build(check=True), "voices/index.html is out of date; run build_voices.py")


if __name__ == "__main__":
    unittest.main(verbosity=2)
