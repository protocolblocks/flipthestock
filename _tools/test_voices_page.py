#!/usr/bin/env python3
"""Checks the /voices/ page, the article links to it, and the footer link.

Run from the repo root:
    python3 _tools/test_voices_page.py
"""
from __future__ import annotations

import html
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_articles  # noqa: E402
import build_voices  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "voices" / "index.html"


def stacks() -> dict:
    code = (
        "global.window=global;"
        "(0,eval)(require('fs').readFileSync('library.js','utf8'));"
        "process.stdout.write(JSON.stringify(global.STACKS))"
    )
    out = subprocess.run(["node", "-e", code], cwd=ROOT, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def expected_handles(articles: list) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for a in sorted(articles, key=lambda a: str(a.get("date") or ""), reverse=True):
        for h in build_articles.article_voices(a):
            out.setdefault(h.lower(), []).append(a)
    return out


class VoicesPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.articles = stacks()["articles"]
        cls.page = PAGE.read_text()
        cls.expected = expected_handles(cls.articles)
        cls.entries = re.findall(
            r'<li class="voice-entry" id="([^"]+)"[^>]*>(.*?)(?=<li class="voice-entry"|</ol>)',
            cls.page,
            re.S,
        )

    def test_page_exists_and_is_current(self):
        self.assertTrue(PAGE.exists())
        self.assertIn("<!-- generated:voices -->", self.page)
        self.assertFalse(build_voices.build(check=True), "voices/index.html is out of date; run build_voices.py")

    def test_every_handle_listed_once(self):
        ids = [e[0] for e in self.entries]
        self.assertEqual(len(ids), len(set(ids)), "duplicate entries")
        want = set(self.expected) | {i["handle"].lower() for i in build_voices.media_items(stacks())}
        self.assertEqual(set(ids), want, "entries should be the handles quoted in articles plus credited meme/video creators")
        self.assertGreater(len(ids), 0)

    def test_entries_ordered_by_most_recent_appearance(self):
        newest = []
        for _id, body in self.entries:
            dates = re.findall(r'<time class="voice-date" datetime="([^"]+)"', body)
            newest.append(max(dates))
        self.assertEqual(newest, sorted(newest, reverse=True))

    def test_stories_newest_first_and_complete(self):
        for anchor, body in self.entries:
            links = re.findall(r'<li><a href="\.\./articles/([^/"]+)/">([^<]+)</a> <time class="voice-date" datetime="([^"]+)"', body)
            want = self.expected.get(anchor, [])
            if not want:
                self.assertEqual(links, [], anchor)
                continue
            self.assertEqual([l[0] for l in links], [a["slug"] for a in want], anchor)
            dates = [l[2] for l in links]
            self.assertEqual(dates, sorted(dates, reverse=True), anchor)
            for slug, title, _d in links:
                art = next(a for a in want if a["slug"] == slug)
                self.assertEqual(html.unescape(title), art["title"], anchor)
                self.assertTrue((ROOT / "articles" / slug / "index.html").exists(), slug)

    def test_each_entry_has_a_description(self):
        for anchor, body in self.entries:
            m = re.search(r'<p class="voice-desc">([^<]+)</p>', body)
            self.assertIsNotNone(m, anchor)
            self.assertTrue(m.group(1).strip(), anchor)

    def test_descriptions_come_from_data_or_fallback(self):
        desc = build_voices.load_descriptions()
        for anchor, body in self.entries:
            m = re.search(r'<p class="voice-desc">([^<]+)</p>', body)
            if anchor in desc:
                fallback = desc[anchor]
            else:
                rec = next(r for r in build_voices.collect(build_articles.valid_articles(self.articles)) if r["handle"].lower() == anchor)
                fallback = build_voices.fallback_description(rec)
            self.assertEqual(html.unescape(m.group(1)), fallback, anchor)

    def test_flipthestock_never_appears(self):
        ids = [e[0] for e in self.entries]
        self.assertNotIn("flipthestock", ids)
        self.assertNotRegex(self.page, r"(?i)@flipthestock\b")
        self.assertNotRegex(self.page, r"(?i)x\.com/flipthestock\b")

    def test_head_metadata(self):
        for needle in (
            "<title>Voices — Flip the Stock</title>",
            '<link rel="canonical" href="https://www.flipthestock.com/voices/">',
            '<meta property="og:title" content="Voices — Flip the Stock">',
            '<meta property="og:url" content="https://www.flipthestock.com/voices/">',
            '<meta name="description"',
            "<h1>Voices</h1>",
        ):
            self.assertIn(needle, self.page, needle)
        self.assertIn("community members quoted in Flip the Stock stories", self.page)
        self.assertNotRegex(self.page.lower(), r"fan site|fan page")

    def test_works_without_javascript_and_uses_shared_chrome(self):
        self.assertIn('class="voice-entry"', self.page)
        self.assertIn("<!-- chrome:header -->", self.page)
        self.assertIn("<!-- chrome:footer -->", self.page)
        self.assertIn('class="wrap"', self.page)

    def test_article_voices_link_to_entries(self):
        ids = {e[0] for e in self.entries}
        seen = 0
        for a in self.articles:
            voices = build_articles.article_voices(a)
            if not voices:
                continue
            page = (ROOT / "articles" / a["slug"] / "index.html").read_text()
            line = re.search(r'<p class="article-voices">(.*?)</p>', page, re.S).group(1)
            targets = re.findall(r'href="\.\./\.\./voices/#([^"]+)"', line)
            self.assertEqual(targets, [h.lower() for h in voices], a["slug"])
            for t in targets:
                self.assertIn(t, ids, a["slug"])
            xs = re.findall(r'class="voice-x" href="https://x\.com/([A-Za-z0-9_]+)"', line)
            self.assertEqual(xs, voices, a["slug"])
            seen += 1
        self.assertGreater(seen, 0)
        piece = (ROOT / "articles" / "piece.html").read_text()
        self.assertNotIn("../../voices/", piece)

    def test_footer_has_voices_everywhere(self):
        pages = [p for p in ROOT.rglob("index.html") if "_tools" not in p.parts and not any(x.startswith(".") for x in p.parts)]
        self.assertGreater(len(pages), 10)
        for p in pages:
            text = p.read_text()
            foot = re.search(r'<footer class="site-foot">.*?</footer>', text, re.S)
            if not foot:
                continue
            community = re.search(r"<h2>Community</h2>\s*<ul>(.*?)</ul>", foot.group(0), re.S)
            self.assertIsNotNone(community, str(p))
            self.assertRegex(community.group(1), r'href="(\.\./)*voices/">Voices</a>', str(p))

    def test_sitemap_lists_voices(self):
        self.assertIn("<loc>https://www.flipthestock.com/voices/</loc>", (ROOT / "sitemap.xml").read_text())

    def test_css_styles_voices_page(self):
        css = (ROOT / "site.css").read_text()
        self.assertIn(".voice-entry", css)
        self.assertIn(".voice-x", css)


if __name__ == "__main__":
    unittest.main(verbosity=2)
