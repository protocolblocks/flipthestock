#!/usr/bin/env python3
"""Checks the December 22, 2026 polish batch: masthead alignment on the Art homepage,
the featured Aeon card and Previous / Next navigation on meme and video pages, no dead
"Latest" / /articles/ rail, the single centred footer column, and no visible
financial-advice disclaimer in the footer or on piece pages."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "_tools"))
import media_pages  # noqa: E402


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def piece_pages():
    out = []
    for folder, marker in (("memes", "generated:meme"), ("videos", "generated:video")):
        for p in sorted((ROOT / folder).glob("*/index.html")):
            if marker in p.read_text(encoding="utf-8"):
                out.append(p)
    return out


def all_pages():
    return [p for p in ROOT.rglob("*.html") if "_tools" not in p.parts and ".github" not in p.parts]


def gallery_order():
    html = read("index.html")
    g = html[html.index('id="art-gallery"'):]
    return re.findall(r'<figure class="arc-meme art-item[^"]*" data-kind="(\w+)"[^>]*><a[^>]*href="([^"]+)"', g)


class HeaderAlignmentTests(unittest.TestCase):
    def test_art_page_padding_is_scoped_to_main(self):
        css = read("site.css")
        self.assertIn("main.art-page { padding-top: 56px; }", css)
        self.assertIsNone(re.search(r"(?m)^\s*\.art-page\s*\{[^}]*padding-top", css))
        self.assertIsNone(re.search(r"(?m)^\s*body\.art-page[^{]*\{[^}]*padding-top", css))

    def test_homepage_body_carries_art_page_class(self):
        self.assertRegex(read("index.html"), r'<body[^>]*class="[^"]*\bart-page\b')


class FooterTests(unittest.TestCase):
    def test_single_centred_column(self):
        checked = 0
        for page in all_pages():
            html = page.read_text(encoding="utf-8")
            m = re.search(r'<nav class="foot-cols[^"]*"[^>]*>(.*?)</nav>', html, re.S)
            if not m:
                continue
            checked += 1
            self.assertNotIn("<h2>", m.group(1), str(page))
            self.assertNotIn("foot-col\"", m.group(1), str(page))
            links = re.findall(r">([^<]+)</a>", m.group(1))
            self.assertEqual(links, ["Art", "Aeons", "Events", "The Year in Art", "Explained", "Contact"], str(page))
            self.assertNotIn("coingecko", m.group(1).lower(), str(page))
            self.assertNotIn("spx6900.com", m.group(1), str(page))
        self.assertGreater(checked, 40)

    def test_footer_disclaimer_and_copyright_removed(self):
        for page in all_pages():
            html = page.read_text(encoding="utf-8")
            if '<footer class="site-foot">' not in html:
                continue
            foot = html[html.index('<footer class="site-foot">'):]
            self.assertNotIn("Nothing here is an offer", foot, str(page))
            self.assertNotIn("The token can go to zero", foot, str(page))
            self.assertNotIn("\u00a9", foot, str(page))
            self.assertNotIn("foot-print", foot, str(page))

    def test_footer_is_centred(self):
        css = read("site.css")
        self.assertNotRegex(css, r"\.foot-cols \{[^}]*justify-content: end;")
        self.assertRegex(css, r"\.site-foot \.foot-cols \{[^}]*justify-content: center;")


class PiecePageTests(unittest.TestCase):
    def test_no_dead_latest_or_articles_links(self):
        for page in all_pages():
            html = page.read_text(encoding="utf-8")
            self.assertNotRegex(html, r'href="(?:/|\.\./)*(?:\.\./)*articles/', str(page))
        stacks = read("stacks.js")
        rail = stacks[stacks.index("window.renderRail = function"):]
        rail = rail[:rail.index("};")]
        self.assertNotIn("Latest", rail)
        self.assertNotIn("articles/", rail)
        self.assertNotIn("renderMostRead(", rail)

    def test_piece_foot_keeps_only_back_link(self):
        for p in piece_pages():
            html = p.read_text(encoding="utf-8")
            self.assertNotIn("Nothing here is an offer", html, str(p))
            self.assertRegex(html, r'<p class="article-foot"><a class="back" href="\.\./\.\./#(?:memes|videos)">All (?:memes|videos)</a></p>', str(p))

    def test_aeon_card_sits_above_next_gathering(self):
        pages = piece_pages()
        self.assertGreater(len(pages), 40)
        with_card = without = 0
        for p in pages:
            html = p.read_text(encoding="utf-8")
            rail = re.search(r'<aside class="rail" id="media-rail"[^>]*>(.*?)</aside>', html, re.S).group(1)
            self.assertIn('<div id="media-rail-next"></div>', rail, str(p))
            self.assertIn('renderRail(document.getElementById("media-rail-next"), "../../");', html, str(p))
            kind = "meme" if "generated:meme" in html else "video"
            if 'class="rail-block rail-aeon"' in rail:
                with_card += 1
                self.assertLess(rail.index("rail-aeon"), rail.index('id="media-rail-next"'), str(p))
                self.assertRegex(rail, r'<h2 class="rail-head">(?:<a href="\.\./\.\./aeons/#[a-z0-9_]+">)?Aeon(?:</a>)?</h2>')
                self.assertNotIn("flipthestock", rail.lower().replace("../../", ""), str(p))
                m = re.search(r'rail-aeon-handle"><a href="([^"]+)">@([A-Za-z0-9_]+)</a>', rail)
                self.assertIsNotNone(m, str(p))
                # other works never link back to the current piece
                self.assertNotIn('href="../%s/"' % p.parent.name, rail[rail.find("rail-aeon-works"):] if "rail-aeon-works" in rail else "", str(p))
                self.assertLessEqual(rail.count("<li>"), 4, str(p))
            else:
                without += 1
                self.assertEqual(rail.strip(), '<div id="media-rail-next"></div>', str(p))
            del kind
        self.assertGreater(with_card, 30)
        self.assertGreaterEqual(without, 1)

    def test_uncredited_video_has_no_aeon_card(self):
        html = read("videos/the-truth-about-spx6900/index.html")
        self.assertNotIn("rail-aeon", html)

    def test_prev_next_follows_gallery_order(self):
        order = gallery_order()
        self.assertEqual(len(order), 57)
        pos = {href: i for i, (_, href) in enumerate(order)}
        titles = {}
        for kind, href in order:
            page = read(href + "index.html")
            titles[href] = re.search(r"<h1>(.*?)</h1>", page, re.S).group(1)
        checked = 0
        for p in piece_pages():
            html = p.read_text(encoding="utf-8")
            href = "%s/%s/" % (p.parent.parent.name, p.parent.name)
            nav = re.search(r'<nav class="art-pager".*?</nav>', html, re.S)
            if href not in pos:
                self.assertIsNone(nav, "gold-coin page outside the gallery should have no pager: %s" % href)
                continue
            checked += 1
            self.assertIsNotNone(nav, href)
            nav = nav.group(0)
            i = pos[href]
            for rel, j in (("prev", i - 1), ("next", i + 1)):
                m = re.search(r'<a class="art-pager-slot art-pager-%s" rel="%s" href="\.\./\.\./([^"]+)">.*?<span class="art-pager-title">(.*?)</span></a>' % (rel, rel), nav, re.S)
                if 0 <= j < len(order):
                    self.assertIsNotNone(m, "%s missing %s" % (href, rel))
                    self.assertEqual(m.group(1), order[j][1], "%s %s" % (href, rel))
                    self.assertEqual(m.group(2), titles[order[j][1]], "%s %s title" % (href, rel))
                else:
                    self.assertIsNone(m, "%s should omit %s" % (href, rel))
            self.assertLess(html.index('class="article-foot"'), html.index('class="art-pager"'), href)
        self.assertEqual(checked, 57)


if __name__ == "__main__":
    unittest.main()
