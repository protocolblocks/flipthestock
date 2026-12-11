#!/usr/bin/env python3
"""Checks reader nominations for memes and videos.

- /memes/ and /videos/ invite readers to nominate, linking /contact/ and @BankerHQ.
- The optional library.js "nominated_by" field renders
  "Reader’s pick · nominated by @handle" beside the credit on the individual
  meme and video pages, only when set, and never credits FlipTheStock.
  The listing pages and homepage rows are checked by test_nominations.js.

Run from the repo root:
    python3 _tools/test_nominations.py
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import media_pages  # noqa: E402

ROOT = media_pages.ROOT
LABEL = "Reader’s pick · nominated by "


def nominator_span(handle: str) -> str:
    return (
        '<span class="nominator">%s<a href="https://x.com/%s" target="_blank" '
        'rel="noopener noreferrer">@%s</a></span>' % (LABEL, handle, handle)
    )


class NominationLines(unittest.TestCase):
    def test_listing_pages_invite_nominations(self):
        for page, word in (("memes/index.html", "print"), ("videos/index.html", "clip")):
            html = (ROOT / page).read_text()
            dek = html.index('<p class="dek">')
            line = re.search(r'<p class="nominate">(.*?)</p>', html, re.S)
            self.assertIsNotNone(line, page + ": nomination line present")
            self.assertGreater(line.start(), dek, page + ": nomination line follows the intro")
            self.assertLess(line.start(), html.index("</header>", dek), page + ": nomination line sits in the page header")
            body = line.group(1)
            self.assertIn("Seen a %s worth filing?" % word, body, page)
            self.assertIn('<a class="text-link" href="/contact/">Nominate it</a>', body, page + ": links to Contact")
            self.assertRegex(body, r'href="https://x\.com/BankerHQ"[^>]*>@BankerHQ</a>', page + ": links @BankerHQ")
            self.assertIn("Picks are credited to the creator.", body, page)

    def test_contact_mentions_memes_and_videos(self):
        html = (ROOT / "contact/index.html").read_text().lower()
        self.assertIn("meme", html)
        self.assertIn("video", html)
        self.assertIn("bankerhq", html)

    def test_style_is_understated(self):
        css = (ROOT / "site.css").read_text()
        self.assertIn(".sec-head .nominate", css)

    def test_library_documents_field(self):
        head = (ROOT / "library.js").read_text()[:4000]
        self.assertIn("nominated_by", head)


class NominatorField(unittest.TestCase):
    def test_python_reads_nominated_by(self):
        self.assertEqual(media_pages.nominator_html({"nominated_by": "reader_1"}), nominator_span("reader_1"))
        self.assertEqual(media_pages.nominator_html({"nominated_by": " @reader_1 "}), nominator_span("reader_1"))
        for bad in ({}, {"nominated_by": ""}, {"nominated_by": "bad handle"}, {"nominated_by": "waytoolonghandle123"},
                    {"nominated_by": "FlipTheStock"}, {"nominated_by": "@flipthestock"}, {"nominated_by": "FLIPTHESTOCK"}):
            self.assertEqual(media_pages.nominator_html(bad), "", repr(bad))
        # Older field name still works.
        self.assertEqual(media_pages.nominator_html({"nominator": "reader_1"}), nominator_span("reader_1"))

    def test_existing_entries_have_no_nominator(self):
        stacks = media_pages.load_stacks()
        for kind in ("memes", "videos"):
            for item in stacks.get(kind) or []:
                self.assertFalse(item.get("nominated_by") or item.get("nominator"), "no fabricated nominations")

    def test_static_pages_unchanged_without_nominations(self):
        for folder in ("memes", "videos"):
            for page in (ROOT / folder).glob("*/index.html"):
                self.assertNotIn('class="nominator"', page.read_text(), str(page))
        for page in ("memes/index.html", "videos/index.html", "index.html"):
            self.assertNotIn('class="nominator"', (ROOT / page).read_text(), page)

    def _detail(self, kind, item, slug, items, slugs):
        return media_pages.page_html(kind, item, slug, items, slugs, "/%ss/share/x.jpg" % kind, "alt", "")

    def test_detail_pages_show_reader_pick(self):
        stacks = media_pages.load_stacks()
        for kind, folder in (("meme", "memes"), ("video", "videos")):
            items = media_pages.valid_memes(stacks) if kind == "meme" else media_pages.valid_videos(stacks)
            slugs = media_pages.meme_slugs(items) if kind == "meme" else media_pages.video_slugs(items)
            key_fn = media_pages.meme_key if kind == "meme" else media_pages.video_key
            item = items[0]
            slug = slugs[key_fn(item)]
            base = self._detail(kind, item, slug, items, slugs)
            self.assertNotIn('class="nominator"', base)
            picked = dict(item, nominated_by="@reader_1")
            html = self._detail(kind, picked, slug, items, slugs)
            self.assertIn(nominator_span("reader_1"), html, kind + " page shows reader’s pick")
            i = html.index(nominator_span("reader_1"))
            self.assertIn('<p class="credit">', html[max(0, i - 400):i], kind + " page: beside the credit")
            self.assertEqual(html.replace(" " + nominator_span("reader_1"), ""), base, kind + " page: rest unchanged")
            for bad in ("FlipTheStock", "@flipthestock", "not a handle"):
                self.assertEqual(self._detail(kind, dict(item, nominated_by=bad), slug, items, slugs), base, bad)


if __name__ == "__main__":
    unittest.main(verbosity=2)
