#!/usr/bin/env python3
"""Checks the December 29, 2026 gallery overhaul: hidden quality scores and preview
clips, the homepage opening piece, the hung gallery and viewing room, and The Year
in Art (/wall/) with its footer link."""
import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


NODE_DUMP = r"""
const fs = require("fs"), vm = require("vm");
const w = {}; w.window = w;
const c = vm.createContext(Object.assign({ console, URL, URLSearchParams }, w));
vm.runInContext(fs.readFileSync("library.js", "utf8"), c);
vm.runInContext(fs.readFileSync("stacks.js", "utf8"), c);
const all = w.artPieces("");
const wall = { innerHTML: "", setAttribute(k, v) { this[k] = v; } };
w.renderArtWall(wall, "../");
const wallHome = { innerHTML: "", setAttribute() {} };
process.stdout.write(JSON.stringify({ all, wall: { html: wall.innerHTML, days: wall["data-days"], filled: wall["data-filled"] } }));
"""


class GalleryOverhaulTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run(["node", "-e", NODE_DUMP], cwd=ROOT, capture_output=True, text=True, check=True)
        cls.data = json.loads(out.stdout)

    def test_every_piece_has_hidden_quality_score(self):
        pieces = self.data["all"]
        self.assertGreater(len(pieces), 20)
        for p in pieces:
            self.assertIsInstance(p["quality"], (int, float), p["href"])
            self.assertTrue(1 <= p["quality"] <= 10, p["href"])
        html = read("index.html")
        gallery = html[html.index('id="art-gallery"'):html.index("<!-- /baked:art-gallery -->")]
        figures = re.findall(r"<figure class=\"arc-meme art-item.*?</figure>", gallery, re.S)
        self.assertEqual(len(figures), len([p for p in pieces if not p["gold"]]))
        for fig in figures:
            self.assertRegex(fig, r'data-quality="(?:10|[1-9])"')
        # The score is never shown to visitors.
        self.assertNotRegex(gallery, r">\s*Quality")

    def test_preview_clips_exist_and_youtube_falls_back(self):
        videos = [p for p in self.data["all"] if p["kind"] == "video"]
        clips = [p for p in videos if p["clip"]]
        self.assertTrue(clips)
        for p in clips:
            self.assertTrue((ROOT / p["clip"]).is_file(), p["clip"])
        for p in videos:
            self.assertTrue(p["clip"] or p["youtube"], p["href"])

    def test_homepage_opening_piece_markup(self):
        html = read("index.html")
        hero = re.search(r'<section class="art-hero" id="art-hero"[^>]*>', html)
        self.assertIsNotNone(hero)
        self.assertIn("hidden", hero.group(0))
        self.assertLess(html.index('id="art-hero"'), html.index('id="art-gallery"'))
        self.assertIn("gallery.js", html)
        self.assertIn('<header class="mast">', html)
        css = read("site.css")
        self.assertRegex(css, r"\.art-hero\s*\{\s*display:\s*none;\s*\}")

    def test_opening_piece_pool_and_video_behaviour(self):
        js = read("gallery.js")
        self.assertIn("Math.max(Math.ceil(sorted.length * 0.1), 12)", js)
        self.assertIn("b.quality - a.quality", js)
        self.assertIn("prefers-reduced-motion", js)
        self.assertRegex(js, r"muted loop playsinline autoplay")
        self.assertIn("youtube-nocookie.com/embed/", js)

    def test_viewing_room_controls(self):
        js = read("gallery.js")
        for needle in ['"Escape"', '"ArrowLeft"', '"ArrowRight"', '"Tab"', "aria-modal", "touchstart", "touchend", "opener.focus"]:
            self.assertIn(needle, js)
        css = read("site.css")
        self.assertIn(".art-gallery .arc-meme-frame", css)
        self.assertIn(".art-gallery.art-reveal .art-item.is-hung", css)

    def test_year_wall(self):
        wall = self.data["wall"]
        self.assertEqual(int(wall["days"]), 365)
        self.assertGreater(int(wall["filled"]), 0)
        self.assertIn("wall-empty", wall["html"])
        self.assertIn('href="../memes/', wall["html"])
        months = re.findall(r'class="wall-month-name"', wall["html"])
        self.assertGreaterEqual(len(months), 12)
        html = read("wall/index.html")
        self.assertIn('id="year-wall"', html)
        self.assertIn("<!-- baked:year-wall --><section", html)
        self.assertIn('data-zoom="year"', html)
        self.assertIn("wall.js", html)
        self.assertIn("https://www.flipthestock.com/wall/", read("sitemap.xml"))
        for page in ["index.html", "aeons/index.html", "events/index.html", "wall/index.html"]:
            foot = read(page)
            self.assertRegex(foot, r'<li><a href="(?:\.\./|\./)?events/">Events</a></li>\s*<li><a href="(?:\.\./|\./)?wall/">The Year in Art</a></li>', page)
        self.assertNotIn("FlipTheStock", html)


if __name__ == "__main__":
    unittest.main()
