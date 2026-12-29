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

    def test_no_local_video_clips_remain(self):
        self.assertFalse((ROOT / "assets" / "art-video").exists())
        for rel in ["library.js", "stacks.js", "gallery.js", "index.html", "wall/index.html"]:
            self.assertNotIn("assets/art-video", read(rel), rel)
            self.assertNotIn("data-clip", read(rel), rel)
        self.assertNotIn('"clip"', read("library.js"))
        videos = [p for p in self.data["all"] if p["kind"] == "video"]
        self.assertTrue(videos)
        for p in videos:
            self.assertNotIn("clip", p, p["href"])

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
        # The opening piece is memes only, shown as a still image with a slow zoom.
        self.assertIn('all.filter(function (p) { return p.kind === "meme"; })', js)
        hero = js[js.index("function heroMediaHtml"):js.index("function setupHero")]
        self.assertNotIn("<video", hero)
        self.assertNotIn("<iframe", hero)
        css = read("site.css")
        self.assertIn("@keyframes art-hero-zoom", css)
        # Ken Burns: the image zooms from 1 to 1.1 over 24s inside a still matted frame.
        self.assertRegex(css, r"art-hero-zoom\s*\{\s*from \{ transform: scale\(1\); \}\s*to \{ transform: scale\(1\.1\); \}")
        self.assertRegex(css, r"\.art-hero-zoom > img\.art-hero-media \{[^}]*animation: art-hero-zoom 24s ease-in-out")
        self.assertRegex(css, r"\.art-hero-zoom \{[^}]*overflow: hidden;")
        self.assertIn('class="art-hero-mat"', hero)
        self.assertIn('class="art-hero-zoom"', hero)
        self.assertIn(".art-hero-zoom > img.art-hero-media { animation: none; transform: none; }", css)
        # Hero wall label says "Featured art" + @handle with no date, and hero fills the first screen (no peek).
        setup = js[js.index("function setupHero"):js.index("function setupReveal")]
        self.assertIn('<span class="art-hero-kind">Featured art</span>', setup)
        self.assertNotIn("<time", setup)
        self.assertNotIn("peek", setup)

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
