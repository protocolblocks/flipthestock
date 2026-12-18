#!/usr/bin/env python3
"""Checks that meme and video creators appear on /voices/ (Dec 18, 2026).

Run from the repo root:
    python3 _tools/test_voices_creators.py

Covers: credited meme/video creators are on Voices with links to their
/memes/<slug>/ and /videos/<slug>/ pages; creator cards carry their meme
captions and video titles in data-search; media-only creators get a
role-accurate fallback bio; /memes/, /videos/ and their detail pages link
creator @handles to /voices/#handle with no nested <a> tags; @FlipTheStock
never appears.
"""
from __future__ import annotations

import html
import re
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_articles  # noqa: E402
import build_voices  # noqa: E402
import media_pages  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
VOICES = ROOT / "voices" / "index.html"


def cards(page: str) -> dict[str, str]:
    out = {}
    parts = re.split(r'(?=<li class="voice-entry")', page)
    for part in parts:
        m = re.match(r'<li class="voice-entry" id="([^"]+)"', part)
        if m:
            out[m.group(1)] = part.split("</ol>")[0]
    return out


class NestedAnchorCheck(HTMLParser):
    def __init__(self):
        super().__init__()
        self.depth = 0
        self.nested = 0

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            if self.depth:
                self.nested += 1
            self.depth += 1

    def handle_endtag(self, tag):
        if tag == "a" and self.depth:
            self.depth -= 1


def nested_anchors(text: str) -> int:
    p = NestedAnchorCheck()
    p.feed(text)
    return p.nested


class CreatorVoicesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stacks = media_pages.load_stacks()
        cls.media = build_voices.media_items(cls.stacks)
        cls.page = VOICES.read_text()
        cls.cards = cards(cls.page)
        cls.desc = build_voices.load_descriptions()

    def test_media_items_found(self):
        self.assertGreater(len(self.media), 0)
        self.assertNotIn("flipthestock", {i["handle"].lower() for i in self.media})

    def test_directory_holds_every_voice_for_search_and_paging(self):
        # All entries stay in the HTML (not hidden server-side), so search and
        # 20-per-page pagination in the browser cover every voice.
        self.assertEqual(len(self.cards), 65)
        self.assertNotRegex(self.page, r'<li class="voice-entry"[^>]*\shidden')
        self.assertIn("var PAGE_SIZE = 20;", self.page)

    def test_every_creator_has_a_card(self):
        for item in self.media:
            self.assertIn(item["handle"].lower(), self.cards, item["handle"])

    def test_cards_link_to_their_memes_and_videos(self):
        for item in self.media:
            body = self.cards[item["handle"].lower()]
            folder = "memes" if item["kind"] == "meme" else "videos"
            href = '../%s/%s/' % (folder, item["slug"])
            self.assertIn('href="%s"' % href, body, "%s %s" % (item["handle"], item["slug"]))
            self.assertTrue((ROOT / folder / item["slug"] / "index.html").is_file(), href)

    def test_all_voice_media_links_resolve(self):
        links = re.findall(r'href="\.\./(memes|videos)/([^/"]+)/"', self.page)
        self.assertGreater(len(links), 0)
        for folder, slug in links:
            self.assertTrue((ROOT / folder / slug / "index.html").is_file(), "%s/%s" % (folder, slug))

    def test_search_covers_meme_captions_and_video_titles(self):
        for item in self.media:
            anchor = item["handle"].lower()
            m = re.search(r'<li class="voice-entry" id="%s"[^>]*data-search="([^"]*)"' % re.escape(anchor), self.page)
            self.assertIsNotNone(m, anchor)
            hay = html.unescape(m.group(1)).lower()
            title = re.sub(r"\s+", " ", html.unescape(item["title"])).strip().lower()
            self.assertIn(title, hay, "%s: %s" % (anchor, title))

    def test_media_only_creators_get_role_fallback(self):
        articles = build_articles.valid_articles(build_articles.load_articles(self.stacks))
        checked = 0
        for rec in build_voices.collect(articles):
            anchor = rec["handle"].lower()
            if rec["stories"] or anchor in self.desc:
                continue
            body = self.cards[anchor]
            want = {
                (True, True): build_voices.FALLBACK_MEME_VIDEO,
                (False, True): build_voices.FALLBACK_VIDEO,
                (True, False): build_voices.FALLBACK_MEME,
            }[(bool(rec["memes"]), bool(rec["videos"]))]
            self.assertIn('<p class="voice-desc">%s</p>' % html.escape(want, quote=False), body.replace("&#x27;", "'"), anchor)
            checked += 1
        self.assertGreater(checked, 0)

    def test_custom_descriptions_untouched(self):
        for anchor, text in self.desc.items():
            if anchor in self.cards:
                m = re.search(r'<p class="voice-desc">([^<]+)</p>', self.cards[anchor])
                self.assertEqual(html.unescape(m.group(1)), text, anchor)

    def test_every_voice_has_a_headshot(self):
        shots = set(build_voices.headshot_handles())
        missing = [h for h in self.cards if h not in shots]
        self.assertEqual(missing, [], "voices without a headshot: %s" % ", ".join(missing))

    def _check_credit_links(self, text: str, prefix: str, label: str):
        self.assertEqual(nested_anchors(text), 0, "%s has nested <a> tags" % label)
        targets = re.findall(r'<a class="(?:credit )?credit-voice" href="%svoices/#([^"]+)">' % re.escape(prefix), text)
        for t in targets:
            self.assertEqual(t, t.lower(), label)
            self.assertNotEqual(t, "flipthestock", label)
            self.assertIn(t, self.cards, "%s links to missing voice #%s" % (label, t))
        return targets

    def test_index_pages_link_creators_to_voices(self):
        for folder in ("memes", "videos"):
            text = (ROOT / folder / "index.html").read_text()
            targets = self._check_credit_links(text, "../", "/%s/" % folder)
            self.assertGreater(len(targets), 0, folder)
            # The visible credit text is unchanged: "Post on X · @handle".
            self.assertNotRegex(text, r'class="credit"[^>]*>[^<]*@', folder)

    def test_detail_pages_link_creators_to_voices(self):
        seen = 0
        for folder in ("memes", "videos"):
            for page in sorted((ROOT / folder).glob("*/index.html")):
                if page.parent.name in ("share", "wall", "posters"):
                    continue
                text = page.read_text()
                targets = self._check_credit_links(text, "../../", str(page.relative_to(ROOT)))
                seen += len(targets)
        self.assertGreater(seen, 0)

    def test_client_renderer_matches_baked_credits(self):
        js = (ROOT / "stacks.js").read_text()
        self.assertIn("function creditWithVoice(", js)
        self.assertIn('credit-voice" href="../voices/#', js)

    def test_flipthestock_never_credited(self):
        self.assertNotIn("flipthestock", self.cards)
        for folder in ("memes", "videos"):
            for page in [ROOT / folder / "index.html"] + list((ROOT / folder).glob("*/index.html")):
                self.assertNotRegex(page.read_text(), r'(?i)voices/#flipthestock', str(page))


if __name__ == "__main__":
    unittest.main(verbosity=2)
