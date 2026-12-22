#!/usr/bin/env python3
"""Tests for the Flip the Stock SPX6900 Art & Culture Archive build and baked pages."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "_tools"))

import bake_pages  # noqa: E402
import build_site  # noqa: E402
import build_voices  # noqa: E402


class ArtCultureArchiveTests(unittest.TestCase):
    def test_baked_blocks_and_media_pages_are_current(self):
        self.assertEqual(
            bake_pages.bake(check=True),
            [],
            "run python3 _tools/build_site.py to refresh baked pages",
        )

    def test_voices_page_is_current(self):
        self.assertFalse(
            build_voices.build(check=True),
            "run python3 _tools/build_site.py to refresh voices/index.html",
        )

    def test_sitemap_is_current(self):
        self.assertFalse(
            build_site.build_sitemap(build_voices.load_stacks(), check=True),
            "run python3 _tools/build_site.py to refresh sitemap.xml",
        )

    def test_every_baked_container_has_content(self):
        for page, ids in bake_pages.PAGES.items():
            html = (ROOT / page).read_text(encoding="utf-8")
            for eid in ids:
                m = re.search(
                    r"<!-- baked:%s -->(.*?)<!-- /baked:%s -->" % (re.escape(eid), re.escape(eid)),
                    html,
                    re.S,
                )
                self.assertIsNotNone(m, "%s missing baked markers for #%s" % (page, eid))
                self.assertTrue(m.group(1).strip(), "%s has empty baked block #%s" % (page, eid))

    def test_masthead_tagline_and_five_link_nav(self):
        for page in ("index.html", "memes/index.html", "videos/index.html", "events/index.html", "voices/index.html", "explained/index.html"):
            html = (ROOT / page).read_text(encoding="utf-8")
            self.assertIn("The art &amp; culture archive of the SPX6900 community", html, page)
            nav_m = re.search(r'<nav class="nav-links"[^>]*>(.*?)</nav>', html, re.S)
            self.assertIsNotNone(nav_m, page)
            labels = re.findall(r">([^<]+)</a>", nav_m.group(1))
            self.assertEqual(labels, ["Memes", "Videos", "Events", "Voices", "Explained"], page)

    def test_removed_sections_are_gone_and_unlinked(self):
        for removed in ("articles", "archive", "market-data", "diamond-hands", "sources", "edition.js", "feed.xml"):
            self.assertFalse((ROOT / removed).exists(), "%s should be removed" % removed)
        bad_re = re.compile(r'href="(?:/|\.\./)*(?:articles|archive|market-data|diamond-hands|sources)(?:/|")')
        for page in ("index.html", "memes/index.html", "videos/index.html", "events/index.html", "voices/index.html", "explained/index.html", "contact/index.html", "404.html"):
            html = (ROOT / page).read_text(encoding="utf-8")
            self.assertIsNone(bad_re.search(html), "dead link found in %s" % page)

    def test_explained_preserves_approved_copy(self):
        html = (ROOT / "explained" / "index.html").read_text(encoding="utf-8")
        self.assertIn("Pure Belief Assets", html)
        self.assertIn("Our Bold Mission", html)
        self.assertIn(
            "A pure belief asset is defined by the missions it inspires its holders to pursue.",
            html,
        )

    def test_homepage_skips_gold_coin_memes(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        m = re.search(r"<!-- baked:home-memes -->(.*?)<!-- /baked:home-memes -->", html, re.S)
        self.assertIsNotNone(m)
        block = m.group(1)
        self.assertNotIn("2026-12-17-birthday-invitation.jpg", block)
        self.assertNotIn("2026-12-16-bitcoin-or-spx6900.jpg", block)
        self.assertNotIn("2026-12-03-believers-on-the-map.jpg", block)

    def test_no_google_fonts_or_forbidden_terms(self):
        for page in ("index.html", "memes/index.html", "videos/index.html", "events/index.html", "voices/index.html", "explained/index.html"):
            html = (ROOT / page).read_text(encoding="utf-8")
            self.assertNotIn("fonts.googleapis.com", html, page)
            self.assertNotIn("fonts.gstatic.com", html, page)
            self.assertIsNone(re.search(r"\bfan site\b|\bfan page\b", html, re.I), page)
            self.assertIsNone(re.search(r"\bcult\b", html, re.I), page)


if __name__ == "__main__":
    unittest.main()
