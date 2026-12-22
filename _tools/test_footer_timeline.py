#!/usr/bin/env python3
"""Checks the December 22, 2026 batch: centred footer colophon without the copyright
line, the Art gallery laid out left to right / top to bottom newest first, and the
quiet date beside the creator under each gallery work."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def all_pages():
    return [p for p in ROOT.rglob("*.html") if "_tools" not in p.parts and ".github" not in p.parts]


def gallery_figures():
    html = read("index.html")
    g = html[html.index('id="art-gallery"'):html.index("<!-- /baked:art-gallery -->")]
    return re.findall(r'<figure class="arc-meme art-item.*?</figure>', g, re.S)


class CentredFooterTests(unittest.TestCase):
    def test_no_copyright_line_on_any_page(self):
        checked = 0
        for page in all_pages():
            html = page.read_text(encoding="utf-8")
            if '<footer class="site-foot">' not in html:
                continue
            checked += 1
            foot = html[html.index('<footer class="site-foot">'):]
            self.assertNotIn("\u00a9 2026", foot, str(page))
            self.assertNotIn("foot-print", foot, str(page))
            self.assertNotIn("A user community site for SPX6900", foot, str(page))
        self.assertGreater(checked, 40)

    def test_brand_sits_above_centred_columns(self):
        for page in all_pages():
            html = page.read_text(encoding="utf-8")
            if '<footer class="site-foot">' not in html:
                continue
            foot = html[html.index('<footer class="site-foot">'):html.index("<!-- /chrome:footer -->")]
            self.assertLess(foot.index('class="logo foot-logo"'), foot.index('class="foot-cols"'), str(page))
            heads = re.findall(r"<h2>(.*?)</h2>", foot)
            self.assertEqual(heads, ["Culture", "Community"], str(page))

    def test_footer_css_centres_brand_and_columns(self):
        css = read("site.css")
        self.assertRegex(css, r"\.site-foot \.foot-strip-inner \{[^}]*justify-content: center;")
        self.assertRegex(css, r"\.site-foot \.foot-cols \{[^}]*justify-content: center;[^}]*text-align: center;")
        self.assertRegex(css, r"\.site-foot \.foot-col \{ text-align: center; \}")
        self.assertNotIn("foot-print", read("_tools/sync_chrome.py"))


class GalleryOrderTests(unittest.TestCase):
    def test_gallery_has_42_works(self):
        figs = gallery_figures()
        self.assertEqual(len(figs), 42)
        kinds = [re.search(r'data-kind="(\w+)"', f).group(1) for f in figs]
        self.assertEqual(kinds.count("meme"), 18)
        self.assertEqual(kinds.count("video"), 24)

    def test_baked_markup_keeps_newest_first_dom_order(self):
        hrefs = [re.search(r'href="([^"]+)"', f).group(1) for f in gallery_figures()]
        self.assertEqual(hrefs[0], "memes/2026-12-18-stop-trading-angel/")
        self.assertEqual(hrefs[-1], "memes/binance/")

    def test_css_no_longer_uses_column_count_for_art_gallery(self):
        css = read("site.css")
        tail = css[css.index("Art gallery: left-to-right, top-to-bottom newest-first timeline"):]
        self.assertRegex(tail, r"\.arc-masonry \{[^}]*display: grid;[^}]*grid-template-columns: repeat\(3, minmax\(0, 1fr\)\);")
        self.assertRegex(tail, r"@media \(max-width: 960px\) \{\s*\.arc-masonry \{ grid-template-columns: repeat\(2,")
        self.assertRegex(tail, r"@media \(max-width: 600px\) \{\s*\.arc-masonry \{ grid-template-columns: minmax\(0, 1fr\);")
        self.assertRegex(tail, r"\.arc-masonry\.art-columns \{\s*display: flex;")

    def test_art_js_deals_round_robin_columns(self):
        js = read("art.js")
        self.assertIn("columns[slot % cols].appendChild(item)", js)
        self.assertIn("data-art-order", js)
        self.assertRegex(js, r"w <= 600 \? 1 : \(w <= 960 \? 2 : 3\)")
        self.assertIn('addEventListener("resize"', js)


class GalleryDateTests(unittest.TestCase):
    CLASSICS = {"memes/stop-trading/", "memes/no-chart/", "memes/nobody/", "memes/binance/"}

    def rows(self):
        out = []
        for f in gallery_figures():
            href = re.search(r'href="([^"]+)"', f).group(1)
            by = re.search(r'<span class="art-by">(.*?)</figcaption>', f, re.S).group(1)
            out.append((href, by))
        return out

    def test_every_dated_work_shows_quiet_date_beside_credit(self):
        for href, by in self.rows():
            if href in self.CLASSICS:
                continue
            m = re.search(r'<time class="art-date" datetime="(\d{4}-\d{2}-\d{2})">([A-Z][a-z]{2} \d{1,2}, \d{4})</time>', by)
            self.assertIsNotNone(m, href + " " + by)
            if "arc-credit" in by:
                self.assertRegex(by, '</a><span class="art-date-sep" aria-hidden="true">\u00b7</span><time class="art-date"', href)
            else:
                self.assertNotIn("art-date-sep", by, href)

    def test_undated_classics_show_no_date(self):
        seen = set()
        for href, by in self.rows():
            if href in self.CLASSICS:
                seen.add(href)
                self.assertNotIn("art-date", by, href)
                self.assertNotIn("\u00b7", by, href)
        self.assertEqual(seen, self.CLASSICS)

    def test_newest_work_date_text(self):
        href, by = self.rows()[0]
        self.assertIn("@Cyph3rDruid", by)
        self.assertIn('datetime="2026-12-18">Dec 18, 2026</time>', by)

    def test_older_memes_without_date_field_use_filename_date(self):
        rows = dict(self.rows())
        self.assertIn(">Nov 28, 2026</time>", rows["memes/2026-11-28-wall-street/"])
        self.assertIn(">Nov 23, 2026</time>", rows["memes/2026-11-23-painting-the-wall/"])

    def test_uncredited_video_shows_date_only(self):
        rows = dict(self.rows())
        by = rows["videos/the-truth-about-spx6900/"]
        self.assertNotIn("arc-credit", by)
        self.assertIn(">Nov 28, 2026</time>", by)

    def test_renderer_matches_baked_markup(self):
        js = read("stacks.js")
        self.assertIn('artByHtml("Meme", credit, artDateLabel(meme, "meme"))', js)
        self.assertIn('artByHtml("Video", vcredit, artDateLabel(video, "video"))', js)


if __name__ == "__main__":
    unittest.main()
