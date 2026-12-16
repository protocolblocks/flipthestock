#!/usr/bin/env python3
"""Checks the 'Share your SPX6900 story' invite and the footer newsletter signup.

Run from the repo root:
    python3 _tools/test_story_invite.py
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DM = "https://x.com/BankerHQ"


def pages():
    for p in sorted(ROOT.rglob("*.html")):
        if ".github" in p.parts or p.name == "piece.html" and False:
            continue
        text = p.read_text()
        if "<!-- chrome:footer -->" in text:
            yield p.relative_to(ROOT).as_posix(), text


class StoryInviteTests(unittest.TestCase):
    def test_homepage_invite_replaces_monthly_letter(self):
        home = (ROOT / "index.html").read_text()
        m = re.search(r"<!-- chrome:newsletter -->(.*?)<!-- /chrome:newsletter -->", home, re.S)
        self.assertIsNotNone(m)
        block = m.group(1)
        self.assertIn("Share your SPX6900 story", block)
        self.assertIn('class="promo story-invite"', block)
        self.assertIn(">Share your story</a>", block)
        self.assertIn("SPX6900 grows through what believers give back: the memes, art, meetups and stories they share.", block)
        self.assertIn("send your story by DM to", block)
        self.assertIn('<p class="ft-tag">Community</p>', block)
        self.assertNotIn("Tell us your SPX6900 story", block)
        self.assertNotIn(">Send your story</a>", block)
        self.assertIn('href="%s"' % DM, block)
        self.assertIn('href="voices/">Read community voices</a>', block)
        self.assertNotIn("embed-subscribe", block)
        self.assertNotIn("monthly letter", home.lower().split("<footer")[0])
        self.assertLess(home.index("</main>"), m.start())

    def test_voices_page_has_invite_under_featured(self):
        page = (ROOT / "voices" / "index.html").read_text()
        self.assertIn('<h2 id="story-invite-heading">Share your SPX6900 story</h2>', page)
        self.assertIn(">Share your story</a>", page)
        self.assertNotIn("Tell us your SPX6900 story", page)
        self.assertIn("story-invite-panel", page)
        self.assertIn('href="../voices/">Read community voices</a>', page)
        self.assertLess(page.index('class="voice-featured"'), page.index("story-invite-panel"))
        self.assertLess(page.index("story-invite-panel"), page.index('class="voices-bar"'))

    def test_footer_signup_on_every_page_with_one_anchor(self):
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

    def test_voices_features_ridewithlimi(self):
        page = (ROOT / "voices" / "index.html").read_text()
        featured = page[page.index('class="voice-featured"'):]
        self.assertIn('href="#ridewithlimi"', featured[:600])


if __name__ == "__main__":
    unittest.main()
