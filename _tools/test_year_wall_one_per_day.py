#!/usr/bin/env python3
"""The Year in Art shows exactly one piece per calendar day (December 29, 2026).

When several dated pieces share a day, the wall (/wall/) and the homepage year
strip keep only the one with the highest quality score. The main gallery keeps
every piece."""
import json
import re
import subprocess
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

NODE_DUMP = r"""
const fs = require("fs"), vm = require("vm");
const w = {}; w.window = w;
const c = vm.createContext(Object.assign({ console, URL, URLSearchParams }, w));
vm.runInContext(fs.readFileSync("library.js", "utf8"), c);
vm.runInContext(fs.readFileSync("stacks.js", "utf8"), c);
const all = w.artPieces("../");
const wall = { innerHTML: "", setAttribute(k, v) { this[k] = v; } };
w.renderArtWall(wall, "../");
const strip = { innerHTML: "" };
w.renderArtYearStrip(strip, "");
const count = { innerHTML: "" };
w.renderArtDayCount(count, "");
process.stdout.write(JSON.stringify({ all, wall: wall.innerHTML, strip: strip.innerHTML, count: count.innerHTML }));
"""


def label_day(iso):
    return "%s %d, %s" % (MONTHS[int(iso[5:7]) - 1], int(iso[8:10]), iso[:4])


class YearWallOnePerDayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run(["node", "-e", NODE_DUMP], cwd=ROOT, capture_output=True, text=True, check=True)
        cls.data = json.loads(out.stdout)
        cls.dated_days = {p["day"] for p in cls.data["all"] if p["day"]}

    def filled_labels(self, wall):
        return re.findall(r'<li class="wall-tile wall-filled">.*?aria-label="([^"]*)"', wall, re.S)

    def test_no_day_has_more_than_one_wall_tile(self):
        baked = (ROOT / "wall" / "index.html").read_text(encoding="utf-8")
        for wall in (self.data["wall"], baked):
            days = [re.sub(r"^.*?, (?=[A-Z][a-z]{2} \d)", "", label) for label in self.filled_labels(wall)]
            self.assertTrue(days)
            self.assertEqual(len(days), len(set(days)), "a day has more than one wall tile")
            self.assertEqual(set(days), {label_day(d) for d in self.dated_days})

    def test_each_day_keeps_its_highest_quality_piece(self):
        best = {}
        for p in self.data["all"]:
            if p["day"] and (p["day"] not in best or p["quality"] > best[p["day"]]):
                best[p["day"]] = p["quality"]
        by_href = {p["href"]: p for p in self.data["all"]}
        hrefs = re.findall(r'<li class="wall-tile wall-filled">\s*<a class="wall-link" href="([^"]+)"', self.data["wall"])
        self.assertEqual(len(hrefs), len(best))
        for href in hrefs:
            p = by_href[href]
            self.assertEqual(p["quality"], best[p["day"]], href)
        strip_imgs = re.findall(r'year-strip-tile is-filled"><img src="([^"]+)"', self.data["strip"])
        self.assertEqual(len(strip_imgs), len(best))
        by_img = {}
        for p in self.data["all"]:
            by_img.setdefault(p["image"].replace("../", "", 1), p)
        for src in strip_imgs:
            p = by_img[src]
            self.assertEqual(p["quality"], best[p["day"]], src)

    def test_main_gallery_keeps_every_piece(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        gallery = html[html.index('id="art-gallery"'):html.index("<!-- /baked:art-gallery -->")]
        figures = re.findall(r'<figure class="arc-meme art-item', gallery)
        self.assertEqual(len(figures), len([p for p in self.data["all"] if not p["gold"]]))

    def test_day_counter_matches_calendar_span(self):
        days = sorted(self.dated_days)
        span = (date.fromisoformat(days[-1]) - date.fromisoformat(days[0])).days + 1
        self.assertIn("Day %d of 365" % span, self.data["count"])
        self.assertIn("Day %d of 365" % span, (ROOT / "index.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
