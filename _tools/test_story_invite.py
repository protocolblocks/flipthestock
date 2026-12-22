#!/usr/bin/env python3
"""Checks the 'Share your SPX6900 story' invite and the footer newsletter signup.

Run from the repo root:
    python3 _tools/test_story_invite.py
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "_tools"))
import sync_chrome  # noqa: E402
DM = "https://x.com/BankerHQ"


def pages():
    for p in sorted(ROOT.rglob("*.html")):
        if ".github" in p.parts or p.name == "piece.html" and False:
            continue
        text = p.read_text()
        if "<!-- chrome:footer -->" in text:
            yield p.relative_to(ROOT).as_posix(), text


class StoryInviteTests(unittest.TestCase):
    def test_homepage_invite_removed(self):
        # John removed the homepage "Share your SPX6900 story" band on December 21, 2026.
        home = (ROOT / "index.html").read_text()
        self.assertNotIn("<!-- chrome:newsletter -->", home)
        self.assertNotIn("Share your SPX6900 story", home)
        self.assertNotIn("story-invite", home)

    def test_story_invite_gone_from_every_page(self):
        # John removed the "Share your story" invite site-wide on December 21, 2026.
        checked = 0
        for name, text in pages():
            with self.subTest(page=name):
                self.assertNotIn("story-invite", text)
                self.assertNotIn("Share your SPX6900 story", text)
                self.assertNotIn(">Share your story</a>", text)
            checked += 1
        self.assertGreater(checked, 50)

    def test_footer_signup_on_every_page_with_one_anchor(self):
        if not sync_chrome.NEWSLETTER_ENABLED:
            self.skipTest("newsletter paused; see test_no_subscribe_ui_while_paused")
        seen = 0
        for name, text in pages():
            with self.subTest(page=name):
                self.assertNotIn("A monthly letter</h2>", text)
                if name not in ("index.html",):
                    self.assertNotIn("<!-- chrome:newsletter -->", text)
                ids = len(re.findall(r'id="newsletter"', text))
                cta = re.search(r'class="brand-cta" href="([^"]+)"', text)
                self.assertIsNotNone(cta)
                if name in ("thanks/index.html", "404.html"):
                    self.assertEqual(ids, 0)
                    self.assertTrue(cta.group(1).endswith("#newsletter"))
                    self.assertNotEqual(cta.group(1), "#newsletter")
                    continue
                seen += 1
                self.assertEqual(ids, 1)
                self.assertEqual(cta.group(1), "#newsletter")
                foot = text[text.index("<!-- chrome:footer -->"):]
                self.assertIn('<div class="foot-signup" id="newsletter">', foot)
                self.assertIn("embed-subscribe/flipthestock", foot)
        self.assertGreater(seen, 50)


if __name__ == "__main__":
    unittest.main()
