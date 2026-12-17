#!/usr/bin/env python3
"""Checks the optional "Join the discussion" box on article pages.

Run from the repo root:
    python3 _tools/test_discussion_box.py
"""
from __future__ import annotations

import html
import sys
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "_tools"))
import build_articles  # noqa: E402

TODAY = "the-index-that-never-closes"
QUESTION = "Which older token do you think has lasted best, and why?"
THREAD = "https://x.com/DEXToolsApp/status/2133205130044412187"
BOX = 'class="article-discussion"'


def page(slug: str) -> str:
    return (ROOT / "articles" / slug / "index.html").read_text()


class DiscussionBoxTests(unittest.TestCase):
    def test_today_article_has_box_above_more_from(self):
        text = page(TODAY)
        self.assertIn(BOX, text)
        self.assertIn(">Join the discussion</h2>", text)
        correction = text.index('class="article-correction"')
        box = text.index(BOX)
        article_end = text.index("</article>", box)
        more = text.index('aria-label="More from Flip the Stock"')
        self.assertLess(correction, box)
        self.assertLess(box, article_end)
        self.assertLess(article_end, more)
        self.assertIn(
            '<p class="article-discussion-question">%s</p>' % html.escape(QUESTION), text
        )
        self.assertIn(
            'href="%s" target="_blank" rel="noopener noreferrer">See the conversation on X' % THREAD,
            text,
        )
        start = text.index('<a class="btn article-discussion-reply" href="') + len(
            '<a class="btn article-discussion-reply" href="'
        )
        href = html.unescape(text[start:text.index('"', start)])
        parsed = urlparse(href)
        self.assertEqual(parsed.netloc, "x.com")
        self.assertEqual(parsed.path, "/intent/tweet")
        prefill = parse_qs(parsed.query)["text"][0]
        self.assertIn("@BankerHQ", prefill)
        self.assertIn("https://www.flipthestock.com/articles/%s/" % TODAY, prefill)
        self.assertNotIn("What readers said", text)
        self.assertNotIn("FlipTheStock", text[box:article_end])

    def test_older_articles_have_no_box(self):
        articles = build_articles.valid_articles(build_articles.load_articles())
        checked = 0
        for article in articles:
            if article.get("discussion_question") or article.get("discussion_url"):
                continue
            slug = article["slug"]
            path = ROOT / "articles" / slug / "index.html"
            if not path.exists():
                continue
            self.assertNotIn(BOX, path.read_text(), slug)
            self.assertNotIn("Join the discussion", path.read_text(), slug)
            checked += 1
        self.assertGreater(checked, 5)
        self.assertNotIn(BOX, page("selling-to-survive"))

    def test_helper_without_fields_renders_nothing(self):
        self.assertEqual(build_articles.discussion_html({"slug": "x"}), "")
        self.assertEqual(
            build_articles.discussion_html(
                {"slug": "x", "reader_replies": [{"handle": "a", "quote": "b"}]}
            ),
            "",
        )

    def test_helper_reader_replies(self):
        known = {"daponsy"}
        base = {"slug": "sample-story", "discussion_question": "What do you think?"}
        self.assertNotIn("What readers said", build_articles.discussion_html(base, known))
        self.assertNotIn(
            "What readers said",
            build_articles.discussion_html(dict(base, reader_replies=[]), known),
        )
        out = build_articles.discussion_html(
            dict(
                base,
                reader_replies=[
                    {"handle": "@DaPonsy", "quote": "Held since 2024", "url": "https://x.com/DaPonsy/status/1"},
                    {"handle": "NewReader", "quote": "\u201cStill here\u201d"},
                    {"handle": "FlipTheStock", "quote": "skip me"},
                ],
            ),
            known,
        )
        self.assertIn("<h3>What readers said</h3>", out)
        self.assertIn("\u201cHeld since 2024\u201d", out)
        self.assertIn('<a href="../../voices/#daponsy">@DaPonsy</a>', out)
        self.assertIn("\u201cStill here\u201d", out)
        self.assertNotIn("\u201c\u201c", out)
        self.assertIn('<a href="../../voices/">@NewReader</a>', out)
        self.assertNotIn("skip me", out)
        self.assertLess(out.index("article-discussion-actions"), out.index("What readers said"))

    def test_helper_url_only_and_escaping(self):
        out = build_articles.discussion_html(
            {"slug": "sample-story", "discussion_url": THREAD}
        )
        self.assertIn(BOX, out)
        self.assertNotIn("article-discussion-question", out)
        self.assertIn("See the conversation on X", out)
        bad = build_articles.discussion_html(
            {"slug": "sample-story", "discussion_question": "<b>Hi?</b>", "discussion_url": "javascript:alert(1)"}
        )
        self.assertIn("&lt;b&gt;Hi?&lt;/b&gt;", bad)
        self.assertNotIn("See the conversation on X", bad)


if __name__ == "__main__":
    unittest.main()
