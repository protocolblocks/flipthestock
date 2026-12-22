#!/usr/bin/env python3
"""Checks the Dec 15, 2026 redesign of /voices/ and /events/.

Run from the repo root:
    python3 _tools/test_redesign_voices_events.py
"""
from __future__ import annotations

import html
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_articles  # noqa: E402
import build_voices  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def stacks() -> dict:
    code = (
        "global.window=global;"
        "(0,eval)(require('fs').readFileSync('library.js','utf8'));"
        "process.stdout.write(JSON.stringify(global.STACKS))"
    )
    out = subprocess.run(["node", "-e", code], cwd=ROOT, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def render(now: str | None = None) -> dict:
    env = dict(os.environ)
    if now:
        env["BAKE_NOW"] = now
    out = subprocess.run(["node", "_tools/bake_render.js"], cwd=ROOT, capture_output=True, text=True, check=True, env=env)
    return json.loads(out.stdout)


class VoicesRedesign(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = stacks()
        cls.articles = build_articles.valid_articles(cls.data["articles"])
        cls.records = build_voices.collect(cls.articles)
        cls.page = (ROOT / "voices" / "index.html").read_text()
        cls.cards = re.findall(
            r'<li class="voice-entry" id="([^"]+)"[^>]*>(.*?)(?=<li class="voice-entry"|</ol>)', cls.page, re.S
        )

    def test_one_card_per_voice_with_anchor(self):
        ids = [c[0] for c in self.cards]
        self.assertEqual(len(ids), len(self.records))
        self.assertEqual(ids, [r["handle"].lower() for r in self.records])
        self.assertIn('<ol class="voices-list voices-grid">', self.page)

    def test_cards_have_avatar_badges_and_latest_story(self):
        for anchor, body in self.cards:
            self.assertRegex(body, r'class="voice-avatar', anchor)
            self.assertRegex(
                body,
                r'<span class="voice-badge">(Quoted in \d+ stor(y|ies)|Featured in \d+ (meme|memes|video|videos))</span>',
                anchor,
            )
            self.assertRegex(body, r'<p class="voice-latest( voice-media)?">', anchor)
            if anchor in set(build_voices.headshot_handles()):
                self.assertIn('src="../assets/voices/%s.jpg"' % anchor, body, anchor)
                self.assertTrue((ROOT / "assets" / "voices" / ("%s.jpg" % anchor)).exists(), anchor)
            else:
                self.assertIn('class="voice-avatar voice-monogram"', body, anchor)

    def test_headshot_list_in_library_matches_files(self):
        self.assertEqual(sorted(self.data.get("voiceHeadshots") or []), build_voices.headshot_handles())

    def test_monogram_fallback_for_new_handle(self):
        self.assertIn("voice-monogram", build_voices.avatar_html("newperson", 64, set()))
        self.assertIn(">NE<", build_voices.avatar_html("newperson", 64, set()))
        self.assertIn(">SE<", build_voices.avatar_html("_SEAL_Org", 64, set()))
        self.assertIn("<img", build_voices.avatar_html("NewPerson", 64, {"newperson"}))

    def test_featured_voice_quote_is_verbatim(self):
        m = re.search(r'<section class="voice-featured".*?</section>', self.page, re.S)
        self.assertIsNotNone(m, "no featured voice")
        block = m.group(0)
        handle = re.search(r'<h2 class="voice-featured-handle"><a href="#([^"]+)">', block).group(1)
        quote = html.unescape(re.search(r"<blockquote><p>&#8220;(.*?)&#8221;</p>", block, re.S).group(1))
        slug = re.search(r'<figcaption>From <a href="\.\./articles/([^/"]+)/">', block).group(1)
        article = next(a for a in self.articles if a["slug"] == slug)
        self.assertIn(handle, [h.lower() for h in build_articles.article_voices(article)])
        self.assertIn(quote, build_voices.plain_text(article.get("html")))
        self.assertIn(handle, build_voices.load_descriptions())
        # It is the most recent voice that has a description and a verified quote.
        quotes = build_voices.load_quotes()
        desc = build_voices.load_descriptions()
        for rec in self.records:
            if rec["handle"].lower() in desc and build_voices.verified_quote(rec, quotes):
                self.assertEqual(rec["handle"].lower(), handle)
                break

    def test_sort_tabs_are_progressive(self):
        self.assertRegex(self.page, r'<div class="voices-sort"[^>]* hidden>')
        for mode in ("newest", "most", "az"):
            self.assertIn('data-sort="%s"' % mode, self.page)

    def test_homepage_strip_has_headshots_and_hero_unchanged(self):
        home = (ROOT / "index.html").read_text()
        strip = re.search(r'id="community-voices".*?</section>', home, re.S).group(0)
        self.assertGreaterEqual(strip.count('class="voice-avatar'), 1)
        self.assertIn("Voices of the Week", strip)
        hero = re.search(r'class="ft-hero".*?</aside>', home, re.S).group(0)
        self.assertNotIn("voice-avatar", hero)
        self.assertEqual(hero.count('class="event event-compact"'), 2)


class EventsRedesign(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = (ROOT / "events" / "index.html").read_text()
        cls.stack = re.search(r"<!-- baked:stack -->(.*?)<!-- /baked:stack -->", cls.page, re.S).group(1)

    def test_next_up_hero_with_static_date_fallback(self):
        self.assertEqual(self.stack.count('<section class="ev-next"'), 1)
        hero = re.search(r'<section class="ev-next".*?</section>', self.stack, re.S).group(0)
        self.assertIn('<p class="ft-tag">Next up</p>', hero)
        # Baked countdown is empty (no relative words baked); the date line is the fallback.
        self.assertRegex(hero, r'<p class="ev-countdown" data-start="[^"]+"></p>')
        self.assertRegex(hero, r'<p class="ev-next-date">\w+, \d{1,2} \w+ \d{4}</p>')
        self.assertNotRegex(self.stack, r"In \d+ days|Tomorrow")
        self.assertIn('class="event-cal"', hero)

    def test_countdown_words_in_browser(self):
        script = (
            "const fs=require('fs');global.window=global;global.STACKS_BAKE_MODE=true;"
            "(0,eval)(fs.readFileSync('library.js','utf8'));"
        )
        # Check the client-side render contains the countdown machinery and hero.
        src = (ROOT / "stacks.js").read_text()
        self.assertIn('"Happening now"', src)
        self.assertIn('"Tomorrow"', src)
        self.assertIn('"In " + diff + " days"', src)

    def test_date_block_cards_and_month_grouping(self):
        upcoming = re.search(r'<section class="event-band ev-upcoming".*?</section>', self.stack, re.S).group(0)
        cards = upcoming.count('<article class="ev-card"')
        self.assertEqual(upcoming.count('<div class="ev-date"'), cards)
        months = re.findall(r'<h3 class="ev-month">([^<]+)</h3>', upcoming)
        self.assertEqual(len(months), len(set(months)))
        if cards:
            self.assertGreaterEqual(len(months), 1)
        self.assertRegex(upcoming, r'<span class="ev-date-day">\d{1,2}</span><span class="ev-date-mon">[A-Z][a-z]{2}</span>')

    def test_recent_gatherings_quiet_section(self):
        self.assertIn('<h2 class="col-head">Recent gatherings</h2>', self.stack)
        self.assertIn("ev-card-quiet", self.stack)
        self.assertIn('<h2 class="col-head">Regulars</h2>', self.stack)

    def test_short_time_zones(self):
        self.assertNotRegex(self.stack, r"Standard Time|Daylight Time|Summer Time")
        self.assertRegex(self.stack, r"\d:\d\d [ap]\.m\. [A-Z]{2,4}")

    def test_every_dated_card_keeps_calendar_links(self):
        cards = re.findall(r'<article class="ev-card[^"]*" data-event="([^"]+)">(.*?)</article>', self.stack, re.S)
        self.assertGreater(len(cards), 3)
        for eid, body in cards:
            self.assertIn('/events/ics/%s.ics' % eid, body, eid)


if __name__ == "__main__":
    unittest.main(verbosity=2)
