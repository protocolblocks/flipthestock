#!/usr/bin/env python3
"""Checks that videos play with sound in the gallery viewing room (December 29, 2026).

X-hosted videos open X's own embedded post (full length, with sound) instead of the
silent preview clips, which have been removed from the site. Individual
video pages keep their X or YouTube player."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


class ViewingRoomSoundTests(unittest.TestCase):
    def test_every_x_video_in_gallery_carries_its_post_url(self):
        html = read("index.html")
        gallery = html[html.index('id="art-gallery"'):html.index("<!-- /baked:art-gallery -->")]
        figures = re.findall(r'<figure class="arc-meme art-item[^"]*" data-kind="video"[^>]*>', gallery)
        self.assertTrue(figures)
        x_figs = [f for f in figures if "data-youtube=" not in f]
        self.assertTrue(x_figs)
        for fig in x_figs:
            self.assertRegex(fig, r'data-x="https://x\.com/[A-Za-z0-9_]+/status/\d+"', fig)
        for fig in figures:
            if "data-youtube=" in fig:
                self.assertNotIn("data-x=", fig)

    def test_viewing_room_uses_x_embed_not_silent_clip(self):
        js = read("gallery.js")
        room = js[js.index("/* ---------- Viewing room ---------- */"):js.index("/* ---------- Scroll hint")]
        self.assertIn("twttr.widgets.createTweet", room)
        self.assertIn('theme: "dark"', room)
        self.assertIn('conversation: "none"', room)
        self.assertIn("dnt: true", room)
        self.assertIn("https://platform.twitter.com/widgets.js", room)
        self.assertIn('"Watch on X"', room)
        # show() sends X videos to the embed before it can reach the silent clip.
        show = room[room.index("function show(i)"):]
        self.assertIn("if (xPostId(p.x) && p.kind === \"video\") {\n        stage.innerHTML = xEmbedHtml(p);", show)
        self.assertNotIn("<video", show)
        # Closing clears the stage straight away so embedded audio stops.
        close = room[room.index("function close()"):]
        self.assertIn('stage.innerHTML = "";', close[:close.index("if (reduceMotion)")])
        # widgets.js is not loaded with the page.
        self.assertNotIn("platform.twitter.com", read("index.html"))

    def test_opening_piece_is_memes_only(self):
        js = read("gallery.js")
        hero = js[js.index("function heroMediaHtml"):js.index("function setupHero")]
        self.assertNotIn("<video", hero)
        self.assertIn('p.kind === "meme"', js)

    def test_video_pages_play_with_sound(self):
        pages = [p for p in (ROOT / "videos").glob("*/index.html") if "no longer available" not in p.read_text(encoding="utf-8")]
        self.assertTrue(pages)
        for page in pages:
            html = page.read_text(encoding="utf-8")
            self.assertNotIn("art-video/", html, page)
            self.assertNotIn("<video", html, page)
            self.assertTrue('class="twitter-tweet"' in html or "yt-play" in html or "youtube-nocookie.com/embed" in html, page)


if __name__ == "__main__":
    unittest.main()
