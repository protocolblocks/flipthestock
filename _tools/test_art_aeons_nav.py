#!/usr/bin/env python3
"""Checks the Art · Aeons · Events navigation, the homepage Art gallery and filter markup,
the /aeons/ page, and the /memes/, /videos/, /voices/ redirect pages."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "_tools"))

import build_voices  # noqa: E402
import redirect_pages  # noqa: E402

NAV_PAGES = ("index.html", "aeons/index.html", "events/index.html",
             "explained/index.html", "contact/index.html", "404.html")


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def nav(html):
    m = re.search(r'<nav class="nav-links"[^>]*>(.*?)</nav>', html, re.S)
    return re.findall(r'<a href="([^"]+)"[^>]*>([^<]+)</a>', m.group(1)) if m else None


class ThreeItemNavTests(unittest.TestCase):
    def test_nav_is_art_aeons_events_in_order(self):
        for page in NAV_PAGES:
            links = nav(read(page))
            self.assertIsNotNone(links, page)
            self.assertEqual([label for _, label in links], ["Art", "Aeons", "Events"], page)
            self.assertEqual([href.split("/")[-2] for href, _ in links][1:], ["aeons", "events"], page)
            art_href = links[0][0]
            self.assertIn(art_href, ("./", "../", "../../", "/"), "%s: Art links to the homepage, got %s" % (page, art_href))

    def test_art_is_current_on_homepage_and_piece_pages(self):
        pages = ["index.html"] + [str(p.relative_to(ROOT)) for folder in ("memes", "videos")
                                  for p in sorted((ROOT / folder).glob("*/index.html"))
                                  if 'nav class="nav-links"' in p.read_text(encoding="utf-8")]
        for page in pages:
            self.assertRegex(read(page), r'<a href="(?:\./|(?:\.\./)+|/)" aria-current="page">Art</a>', page)

    def test_footer_has_no_separate_home_link(self):
        for page in NAV_PAGES:
            foot = re.search(r'<footer class="site-foot">(.*?)</footer>', read(page), re.S).group(1)
            self.assertNotIn(">Home</a>", foot, page)
            self.assertRegex(foot, r'<a href="(?:\./|\.\./|/)">Art</a>', page)

    def test_detail_pages_use_three_item_nav(self):
        for folder in ("memes", "videos"):
            for path in (ROOT / folder).glob("*/index.html"):
                links = nav(path.read_text(encoding="utf-8"))
                if links is None:
                    continue  # retired pages that only redirect
                self.assertEqual([label for _, label in links], ["Art", "Aeons", "Events"], str(path))

    def test_explained_is_a_footer_link_only(self):
        for page in NAV_PAGES:
            html = read(page)
            self.assertNotIn("Explained", " ".join(label for _, label in nav(html)), page)
            foot = re.search(r'<footer class="site-foot">(.*?)</footer>', html, re.S).group(1)
            self.assertRegex(foot, r'href="(?:/|\.\./)*explained/">Explained</a>', page)
        self.assertTrue((ROOT / "explained/index.html").is_file())

    def test_no_shop_in_nav(self):
        for page in NAV_PAGES:
            self.assertNotIn("Shop", [label for _, label in nav(read(page))], page)


class ArtPageTests(unittest.TestCase):
    def setUp(self):
        self.html = read("index.html")
        self.block = re.search(r"<!-- baked:art-gallery -->(.*?)<!-- /baked:art-gallery -->", self.html, re.S).group(1)

    def test_gallery_holds_memes_and_videos(self):
        self.assertGreater(self.block.count('data-kind="meme"'), 0)
        self.assertGreater(self.block.count('data-kind="video"'), 0)
        self.assertIn('href="memes/', self.block)
        self.assertIn('href="videos/', self.block)

    def test_gallery_skips_gold_coin_memes(self):
        for name in ("birthday-invitation", "bitcoin-or-spx6900", "believers-on-the-map", "peaceful-life",
                     "crystal-hands", "protect-tiny", "spiritual-gold"):
            self.assertNotIn(name + ".jpg", self.block, name)

    def test_filter_bar_links(self):
        bar = re.search(r'<nav class="art-filters"[^>]*>(.*?)</nav>', self.html, re.S).group(1)
        self.assertEqual(re.findall(r'data-filter="([a-z]+)"[^>]*>([^<]+)</a>', bar),
                         [("all", "All"), ("memes", "Memes"), ("videos", "Videos")])
        self.assertIn('href="/#memes"', bar)
        self.assertIn('href="/#videos"', bar)
        self.assertIn('src="art.js', self.html)
        for gone in ("home-hero", "home-memes", "home-videos", "home-voices", "arc-home"):
            self.assertNotIn(gone, self.html, "homepage overview section %s should be gone" % gone)
        self.assertEqual(self.block.count('data-kind="meme"') + self.block.count('data-kind="video"'), 42)

    def test_filter_script_reads_query_and_hash(self):
        js = read("art.js")
        self.assertIn('.get("type")', js)
        self.assertIn("location.hash", js)
        self.assertIn("hashchange", js)


class AeonsPageTests(unittest.TestCase):
    def test_aeons_page_title_and_subtitle(self):
        html = read("aeons/index.html")
        self.assertIn("<h1>Aeons</h1>", html)
        self.assertIn("Aeons are the artists, builders, and believers shaping SPX6900", html)
        self.assertIn('<link rel="canonical" href="https://www.flipthestock.com/aeons/">', html)
        self.assertNotRegex(html, r"\bcult\b")
        self.assertNotIn("FlipTheStock", html)

    def test_creator_links_point_to_aeons(self):
        bad = re.compile(r'href="(?:/|\.\./)*voices/(?:#[^"]*)?"')
        for path in ROOT.rglob("*.html"):
            if "_tools" in path.parts or ".git" in path.parts:
                continue
            self.assertIsNone(bad.search(path.read_text(encoding="utf-8")), str(path.relative_to(ROOT)))


class RedirectTests(unittest.TestCase):
    CASES = {
        "memes/index.html": ("/#memes", "https://www.flipthestock.com/"),
        "videos/index.html": ("/#videos", "https://www.flipthestock.com/"),
        "art/index.html": ("/", "https://www.flipthestock.com/"),
        "voices/index.html": ("/aeons/", "https://www.flipthestock.com/aeons/"),
    }

    def test_redirect_pages(self):
        for page, (target, canon) in self.CASES.items():
            html = read(page)
            self.assertIn('<meta http-equiv="refresh" content="0; url=https://www.flipthestock.com%s">' % target, html, page)
            self.assertIn('<link rel="canonical" href="%s">' % canon, html, page)
            self.assertIn("location.replace(", html, page)
            self.assertIn('<a href="%s">' % target, html, page)

    def test_art_redirect_keeps_query_and_hash(self):
        self.assertIn('location.replace("/"+(location.search||"")+(location.hash||""))', read("art/index.html"))

    def test_piece_pages_link_back_to_homepage_filters(self):
        for folder, want in (("memes", "../../#memes"), ("videos", "../../#videos")):
            for path in (ROOT / folder).glob("*/index.html"):
                html = path.read_text(encoding="utf-8")
                if "generated:" not in html:
                    continue
                self.assertIn('class="back" href="%s"' % want, html, str(path))

    def test_voices_redirect_keeps_handle_hash(self):
        self.assertIn('location.replace("/aeons/"+(location.hash||""))', read("voices/index.html"))

    def test_old_item_hashes_still_reach_item_pages(self):
        stacks = build_voices.load_stacks()
        videos = redirect_pages.media_pages.valid_videos(stacks)
        memes = redirect_pages.media_pages.valid_memes(stacks)
        tables = redirect_pages.media_pages.hash_redirects(
            videos, memes, redirect_pages.media_pages.video_slugs(videos), redirect_pages.media_pages.meme_slugs(memes))
        for key in tables["memes/index.html"]:
            self.assertIn('"%s":"./' % key, read("memes/index.html"), key)
        for key in tables["videos/index.html"]:
            self.assertIn('"%s":"./' % key, read("videos/index.html"), key)

    def test_redirect_pages_are_current(self):
        self.assertEqual(redirect_pages.publish(build_voices.load_stacks(), check=True), [])

    def test_sitemap_lists_new_sections_not_redirects(self):
        xml = read("sitemap.xml")
        for path in ("/", "/aeons/", "/events/", "/explained/"):
            self.assertIn("<loc>https://www.flipthestock.com%s</loc>" % path, xml)
        for path in ("/art/", "/memes/", "/videos/", "/voices/"):
            self.assertNotIn("<loc>https://www.flipthestock.com%s</loc>" % path, xml)


if __name__ == "__main__":
    unittest.main(verbosity=2)
