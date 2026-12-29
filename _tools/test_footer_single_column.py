#!/usr/bin/env python3
"""Checks the December 22, 2026 clean-up batch:
- no "Seen a meme or video worth filing? Nominate it..." line on the Art gallery (/)
- every page footer: Flip the Stock centred above ONE centred link list
  (Art, Aeons, Events, Explained, Contact), no Culture / Community column
  headings, no Gatherings calendar link, no copyright line
- the Contact page no longer says "Flip the Stock is a community site for SPX6900."

Run from the repo root:
    python3 _tools/test_footer_single_column.py
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORDER = ["Art", "Aeons", "Events", "The Year in Art", "Explained", "Contact"]
TARGETS = {"Art": "", "Aeons": "aeons/", "Events": "events/", "The Year in Art": "wall/", "Explained": "explained/", "Contact": "contact/"}


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def all_pages():
    return sorted(p for p in ROOT.rglob("*.html") if "_tools" not in p.parts and ".github" not in p.parts)


def footer_of(html):
    if '<footer class="site-foot">' not in html:
        return None
    start = html.index('<footer class="site-foot">')
    return html[start:html.index("</footer>", start)]


def expected_prefix(page):
    rel = page.relative_to(ROOT)
    if rel.as_posix() == "404.html":
        return "/"
    depth = len(rel.parts) - 1
    return "../" * depth


class NominationLineTests(unittest.TestCase):
    def test_no_nomination_line_on_art_gallery(self):
        html = read("index.html")
        self.assertNotIn("worth filing", html)
        self.assertNotIn("Nominate it", html)
        self.assertNotIn("art-nominate", html)
        self.assertNotRegex(html, r'class="nominate')
        self.assertNotIn("Picks are credited to the creator", html)

    def test_contact_page_still_explains_submissions(self):
        html = read("contact/index.html")
        self.assertIn("@BankerHQ", html)
        self.assertIn("meme or video", html)


class SingleColumnFooterTests(unittest.TestCase):
    def test_every_footer_is_brand_above_single_list(self):
        checked = 0
        for page in all_pages():
            foot = footer_of(page.read_text(encoding="utf-8"))
            if foot is None:
                continue
            checked += 1
            self.assertIn('<a class="logo foot-logo"', foot, str(page))
            self.assertIn("Flip the Stock</a>", foot, str(page))
            navs = re.findall(r'<nav class="foot-cols[^"]*"[^>]*>(.*?)</nav>', foot, re.S)
            self.assertEqual(len(navs), 1, str(page))
            nav = navs[0]
            self.assertLess(foot.index("foot-logo"), foot.index("<nav"), str(page))
            self.assertEqual(nav.count("<ul"), 1, str(page) + ": one list")
            self.assertNotIn("<h2", foot, str(page) + ": no column headings")
            self.assertNotIn("Culture", nav, str(page))
            self.assertNotIn("Community", nav, str(page))
            self.assertNotIn('class="foot-col"', nav, str(page) + ": no column wrappers")
            links = re.findall(r'<a href="([^"]*)"[^>]*>([^<]+)</a>', nav)
            self.assertEqual([t for _, t in links], ORDER, str(page))
            prefix = expected_prefix(page)
            for href, text in links:
                want = prefix if (TARGETS[text] == "" and prefix) else (prefix + TARGETS[text] or "./")
                self.assertEqual(href, want, "%s: %s" % (page, text))
            self.assertNotIn("Gatherings calendar", foot, str(page))
            self.assertNotIn("calendar.ics", foot, str(page))
            self.assertNotIn("\u00a9", foot, str(page))
            self.assertNotIn("foot-print", foot, str(page))
        self.assertGreater(checked, 40)

    def test_footer_css_single_centred_column(self):
        css = read("site.css")
        block = css[css.index("Footer: single centred column under Flip the Stock"):]
        self.assertRegex(block, r"\.site-foot \.foot-cols\.foot-single \{[^}]*flex-direction: column;[^}]*align-items: center;")
        self.assertRegex(block, r"\.site-foot \.foot-list \{[^}]*flex-direction: column;[^}]*align-items: center;")
        self.assertRegex(css, r"\.site-foot \.foot-strip-inner \{[^}]*justify-content: center;")

    def test_sync_chrome_writes_single_column(self):
        src = read("_tools/sync_chrome.py")
        self.assertNotIn('col("Culture"', src)
        self.assertNotIn('col("Community"', src)
        self.assertNotIn("Gatherings calendar", src)


class ContactPageTests(unittest.TestCase):
    def test_contact_has_no_community_site_line(self):
        html = read("contact/index.html")
        self.assertNotIn("Flip the Stock is a community site for SPX6900.", html)
        self.assertIn("DM us on X", html)
        self.assertIn("<h1>Contact</h1>", html)


if __name__ == "__main__":
    unittest.main()
