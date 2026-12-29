#!/usr/bin/env python3
"""The Year in Art never has an empty day (December 29, 2026).

Every calendar day from the earliest dated art piece through the latest dated
art piece must have at least one dated meme or video, so the wall (/wall/) and
the homepage year strip never show a gap."""
import json
import re
import subprocess
import unittest
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

NODE_DUMP = r"""
const fs = require("fs"), vm = require("vm");
const w = {}; w.window = w;
const c = vm.createContext(Object.assign({ console, URL, URLSearchParams }, w));
vm.runInContext(fs.readFileSync("library.js", "utf8"), c);
vm.runInContext(fs.readFileSync("stacks.js", "utf8"), c);
process.stdout.write(JSON.stringify(w.artPieces("../").filter(p => p.day).map(p => p.day)));
"""


def missing_days(days):
    days = sorted(set(days))
    if not days:
        return []
    start, end = date.fromisoformat(days[0]), date.fromisoformat(days[-1])
    have = set(days)
    out = []
    d = start
    while d <= end:
        if d.isoformat() not in have:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


class YearWallNoGapsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run(["node", "-e", NODE_DUMP], cwd=ROOT, capture_output=True, text=True, check=True)
        cls.days = sorted(set(json.loads(out.stdout)))

    def test_every_day_from_first_to_last_piece_has_art(self):
        self.assertTrue(self.days, "no dated art pieces found")
        gaps = missing_days(self.days)
        self.assertEqual(gaps, [], "days with no dated art piece: " + ", ".join(gaps))

    def test_baked_wall_has_a_filled_tile_for_every_day_in_the_span(self):
        baked = (ROOT / "wall" / "index.html").read_text(encoding="utf-8")
        filled = len(re.findall(r'<li class="wall-tile wall-filled">', baked))
        span = (date.fromisoformat(self.days[-1]) - date.fromisoformat(self.days[0])).days + 1
        self.assertEqual(filled, span, "the baked wall has %d filled tiles for a span of %d days" % (filled, span))


if __name__ == "__main__":
    unittest.main()
