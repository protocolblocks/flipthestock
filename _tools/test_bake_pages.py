#!/usr/bin/env python3
"""Checks that the homepage and list pages carry their content in the raw HTML.

Run from the repo root:
    python3 _tools/test_bake_pages.py
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bake_pages  # noqa: E402

ROOT = bake_pages.ROOT


def stacks() -> dict:
    code = (
        "global.window=global;require('fs');"
        "(0,eval)(require('fs').readFileSync('library.js','utf8'));"
        "process.stdout.write(JSON.stringify(global.STACKS))"
    )
    out = subprocess.run(["node", "-e", code], cwd=ROOT, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def render(now: str | None = None) -> dict:
    env = os.environ.copy()
    env["TZ"] = "America/Edmonton"
    if now:
        env["BAKE_NOW"] = now
    out = subprocess.run(
        ["node", str(bake_pages.RENDER)], cwd=ROOT, env=env, capture_output=True, text=True, check=True
    )
    return json.loads(out.stdout)


class BakedPages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stacks = stacks()
        cls.home = (ROOT / "index.html").read_text()

    def test_blocks_are_current(self):
        self.assertEqual(bake_pages.bake(check=True), [], "run build_articles.py to refresh the baked blocks")

    def test_every_root_has_content(self):
        for page, ids in bake_pages.all_pages().items():
            text = (ROOT / page).read_text()
            for element_id in ids:
                m = bake_pages.block_pattern(element_id).search(text)
                self.assertIsNotNone(m, "%s #%s has no baked block" % (page, element_id))
                self.assertGreater(len(m.group(0)), 80, "%s #%s is empty" % (page, element_id))

    def test_no_google_fonts(self):
        for page in list(bake_pages.all_pages()) + ["site.css"]:
            text = (ROOT / page).read_text()
            self.assertNotIn("fonts.googleapis", text, page)
            self.assertNotIn("fonts.gstatic", text, page)
        self.assertIn("@font-face", (ROOT / "site.css").read_text())
        self.assertIn("/assets/fonts/frank-ruhl-libre-500-latin.woff2", self.home)
        self.assertIn('rel="preload"', self.home)

    def test_homepage_h1(self):

        self.assertEqual(len(re.findall(r"<h1\b", self.home)), 1)
        self.assertIn('<h1 class="logo-h1"><a class="logo" href="./">Flip the Stock</a></h1>', self.home)

    def test_homepage_feature_uses_latest_article_image(self):
        newest = sorted(self.stacks["articles"], key=lambda a: a["date"], reverse=True)[0]
        feature = re.search(r'<div class="ft-feature[^"]*">.*?</div>', self.home, re.S).group(0)
        meme_row = re.search(r"<!-- baked:meme-row -->(.*?)<!-- /baked:meme-row -->", self.home, re.S).group(1)
        lead_meme = self.stacks["memes"][0]["src"]
        if newest.get("image"):
            self.assertIn("ft-feature-fill", feature)
            self.assertIn(newest["image"], feature)
            self.assertIn("articles/%s/" % newest["slug"], feature)
            self.assertIn('fetchpriority="high"', feature)
            self.assertIn('class="pic pic-fill"', feature)
            self.assertNotIn("ft-feature-panel", feature)
            self.assertNotIn(newest["title"], feature)
            self.assertNotIn("Featured meme", feature)
            self.assertIn(lead_meme, meme_row)
            self.assertIn("Featured meme", meme_row)
            self.assertNotIn('fetchpriority="high"', meme_row)
            self.assertIn('loading="lazy"', meme_row)
        else:
            self.assertIn("memes/", feature)
            self.assertIn("Featured meme", feature)
            self.assertNotIn("#m-", feature)
            self.assertNotIn(lead_meme, meme_row)

    def test_homepage_lead_story_is_newest_article(self):
        newest = sorted(self.stacks["articles"], key=lambda a: a["date"], reverse=True)[0]
        lead = re.search(r'<div class="ft-lead">.*?</h2>', self.home, re.S).group(0)
        self.assertIn("articles/%s/" % newest["slug"], lead)

    def test_no_relative_dates_are_baked(self):
        for page in bake_pages.all_pages():
            text = (ROOT / page).read_text()
            for block in re.findall(r"<!-- baked:.*?<!-- /baked:", text, re.S):
                self.assertNotRegex(block, r">(Today|Yesterday|\d days ago)<", page)

    def test_index_items_link_to_pages(self):
        home = self.home
        self.assertNotIn("videos/#v-", home)
        videos = (ROOT / "videos/index.html").read_text()
        memes = (ROOT / "memes/index.html").read_text()
        self.assertIn("<!-- baked:hash-redirect -->", videos)
        self.assertIn("<!-- baked:hash-redirect -->", memes)
        self.assertIn("location.replace", videos)
        self.assertIn("location.replace", memes)
        self.assertIn("the-truth-about-spx6900/", videos)
        import media_pages
        newest_video = media_pages.slugify(self.stacks["videos"][0]["title"])
        self.assertIn("videos/%s/" % newest_video, home)
        lead_src = self.stacks["memes"][0]["src"]
        lead_slug = lead_src.split("/")[-1].rsplit(".", 1)[0]
        self.assertIn(lead_slug + "/", memes)
        self.assertIn("memes/" + lead_slug + "/", home)

    def test_homepage_latest_skips_stories_already_on_the_page(self):
        articles = sorted(self.stacks["articles"], key=lambda a: a["date"], reverse=True)
        # Lead, two related headlines under it, three Top stories.
        featured = [a["slug"] for a in articles[:6]]
        next_five = [a["slug"] for a in articles[6:11]]
        block = re.search(
            r'<aside class="ft-most" id="most-read-slot".*?</aside>', self.home, re.S
        ).group(0)
        self.assertGreaterEqual(len(articles), 7)
        self.assertGreaterEqual(len(next_five), 1)
        for slug in featured:
            self.assertNotIn("articles/%s/" % slug, block, slug)
        for slug in next_five:
            self.assertIn("articles/%s/" % slug, block, slug)

    def test_featured_meme_and_video_use_site_added_date(self):
        meme = self.stacks["memes"][0]
        video = self.stacks["videos"][0]
        self.assertRegex(meme.get("date") or "", r"^\d{4}-\d{2}-\d{2}$")
        self.assertRegex(video.get("date") or "", r"^\d{4}-\d{2}-\d{2}$")
        import datetime
        y, mo, d = (int(x) for x in meme["date"].split("-"))
        meme_stamp = "%d %s %d" % (d, datetime.date(y, mo, d).strftime("%B"), y)
        meme_row = re.search(
            r"<!-- baked:meme-row -->(.*?)<!-- /baked:meme-row -->", self.home, re.S
        ).group(1)
        video_row = re.search(
            r"<!-- baked:video-row -->(.*?)<!-- /baked:video-row -->", self.home, re.S
        ).group(1)
        first_meme = meme_row.split("</article>", 1)[0]
        first_video = video_row.split("</article>", 1)[0]
        self.assertIn("Featured meme", first_meme)
        self.assertIn(meme_stamp, first_meme)
        self.assertIn("Featured video", first_video)
        vy, vmo, vd = (int(x) for x in video["date"].split("-"))
        video_stamp = "%d %s %d" % (vd, datetime.date(vy, vmo, vd).strftime("%B"), vy)
        self.assertIn(video_stamp, first_video)

    def test_default_share_image_is_a_small_jpeg(self):
        jpg = ROOT / "assets/og.jpg"
        png = ROOT / "assets/og.png"
        self.assertTrue(jpg.is_file())
        self.assertTrue(png.is_file(), "keep the PNG as the source file so old share URLs still work")
        self.assertLess(jpg.stat().st_size, 200 * 1024)
        from PIL import Image
        with Image.open(jpg) as im:
            self.assertEqual(im.size, (1200, 630))
            self.assertEqual(im.format, "JPEG")
        self.assertIn("/assets/og.jpg?v=3", self.home)
        self.assertIn('property="og:image:type" content="image/jpeg"', self.home)
        self.assertNotIn("/assets/og.png", self.home)

    def test_every_video_has_a_site_added_date(self):
        for video in self.stacks["videos"]:
            self.assertRegex(
                video.get("date") or "",
                r"^\d{4}-\d{2}-\d{2}$",
                video.get("title"),
            )

    def test_videos_are_listed_newest_first(self):
        videos = self.stacks["videos"]
        dates = [video["date"] for video in videos]
        self.assertEqual(dates, sorted(dates, reverse=True))
        newest = max(videos, key=lambda video: video["date"])
        self.assertEqual(videos[0]["date"], newest["date"])
        self.assertEqual(videos[0]["title"], newest["title"])

        def card_titles(html):
            return re.findall(r'class="ft-card-title">(.*?)</span>', html)

        def page_titles(html):
            return re.findall(r'<h2><a href="[^"]+">(.*?)</a></h2>', html)

        video_row = re.search(
            r"<!-- baked:video-row -->(.*?)<!-- /baked:video-row -->", self.home, re.S
        ).group(1)
        self.assertEqual(card_titles(video_row), [v["title"] for v in videos[:4]])
        first_card = video_row.split("</article>", 1)[0]
        self.assertIn("Featured video", first_card)
        self.assertIn(videos[0]["title"], first_card)

        videos_page = (ROOT / "videos/index.html").read_text()
        stack = re.search(
            r"<!-- baked:stack -->(.*?)<!-- /baked:stack -->", videos_page, re.S
        ).group(1)
        listed = page_titles(stack)
        self.assertGreaterEqual(len(listed), 1)
        self.assertEqual(listed, [v["title"] for v in videos[: len(listed)]])
        self.assertIn("video-lead", stack.split("</article>", 1)[0])

    def test_articles_list_shows_thumbnails_when_a_piece_has_an_image(self):
        html = (ROOT / "articles/index.html").read_text()
        stack = re.search(
            r"<!-- baked:stack -->(.*?)<!-- /baked:stack -->", html, re.S
        ).group(1)
        articles = sorted(self.stacks["articles"], key=lambda a: a["date"], reverse=True)
        # The lead story is the newest piece; the stream starts after it.
        stream = stack.split('<ol class="stream">', 1)[1]
        items = re.findall(r'<li class="stream-item.*?</li>', stream, re.S)
        self.assertGreaterEqual(len(items), 1)
        stream_articles = articles[1 : 1 + len(items)]
        self.assertEqual(len(items), len(stream_articles))
        imaged = 0
        text_only = 0
        for article, item in zip(stream_articles, items):
            self.assertIn('href="' + article["slug"] + '/"', item)
            if article.get("image"):
                imaged += 1
                self.assertIn("stream-item-has-thumb", item)
                self.assertIn('class="stream-thumb"', item)
                self.assertIn("/" + article["image"], item)
                img = re.search(r"<img\b[^>]+>", item).group(0)
                self.assertIn('loading="lazy"', img)
                self.assertRegex(img, r'width="\d+"')
                self.assertRegex(img, r'height="\d+"')
            else:
                text_only += 1
                self.assertNotIn("stream-item-has-thumb", item)
                self.assertNotIn("stream-thumb", item)
                self.assertNotIn("<img", item)
        self.assertGreaterEqual(imaged, 1)
        # A text-only row is only required when a piece on this page has no
        # image. Once every article has one, text_only may be zero; the
        # branch above still checks the markup if any such row appears.

        css = (ROOT / "site.css").read_text()
        self.assertIn(".stream-thumb .pic", css)
        self.assertIn("width: 167px", css)
        self.assertIn("height: 94px", css)
        self.assertIn("object-fit: cover", css)
        # Titles stay smaller than the masthead (64px desktop, 36px mobile).
        title_rule = re.search(r"^\.stream-title \{[^}]*\}", css, re.M)
        self.assertIsNotNone(title_rule)
        self.assertIn("font-size: 21px", title_rule.group(0))

    def test_articles_list_shows_each_date_once_on_desktop(self):
        html = (ROOT / "articles/index.html").read_text()
        stack = re.search(
            r"<!-- baked:stack -->(.*?)<!-- /baked:stack -->", html, re.S
        ).group(1)
        items = re.findall(r'<li class="stream-item.*?</li>', stack, re.S)
        self.assertGreaterEqual(len(items), 1)
        for item in items:
            self.assertIn('class="stream-date"', item)
            self.assertIn('class="ft-stamp"', item)
        css = (ROOT / "site.css").read_text()
        # Desktop: the date column is visible and the stamp under the summary is hidden.
        self.assertRegex(
            css,
            r"\.stream-body \.ft-stamp \{[^}]*display:\s*none",
        )
        mobile = re.search(r"@media \(max-width: 640px\) \{(.*)\n\}", css, re.S)
        self.assertIsNotNone(mobile)
        rules = mobile.group(1)
        self.assertIn(".stream-date { display: none; }", rules)
        self.assertIn(".stream-body .ft-stamp { display: block; }", rules)

    def test_lists_are_in_raw_html(self):
        videos = (ROOT / "videos/index.html").read_text()
        self.assertIn(self.stacks["videos"][0]["title"].split(",")[0][:20].replace("'", "’"), videos.replace("&#x27;", "’"))
        memes = (ROOT / "memes/index.html").read_text()
        self.assertIn(self.stacks["memes"][0]["src"], memes)
        events = (ROOT / "events/index.html").read_text()
        self.assertIn("Upcoming", events)
        self.assertIn("Regulars", events)


    def test_belief_is_the_asset_slug_and_old_path_redirects(self):
        new = ROOT / "articles/belief-is-the-asset/index.html"
        old = ROOT / "articles/belief-as-an-asset-class/index.html"
        self.assertTrue(new.is_file())
        self.assertTrue(old.is_file())
        new_html = new.read_text()
        self.assertIn("<!-- generated:article", new_html)
        self.assertIn("<h1>Belief Is the Asset</h1>", new_html)
        self.assertIn(
            'rel="canonical" href="https://www.flipthestock.com/articles/belief-is-the-asset/"',
            new_html,
        )
        self.assertIn(
            'property="og:url" content="https://www.flipthestock.com/articles/belief-is-the-asset/"',
            new_html,
        )
        old_html = old.read_text()
        self.assertNotIn("<!-- generated:article", old_html)
        self.assertIn('http-equiv="refresh"', old_html)
        self.assertIn(
            "url=https://www.flipthestock.com/articles/belief-is-the-asset/",
            old_html,
        )
        self.assertIn(
            'rel="canonical" href="https://www.flipthestock.com/articles/belief-is-the-asset/"',
            old_html,
        )
        self.assertIn("noindex", old_html)
        self.assertIn('location.replace("/articles/belief-is-the-asset/"', old_html)
        xml = (ROOT / "sitemap.xml").read_text()
        self.assertIn("https://www.flipthestock.com/articles/belief-is-the-asset/", xml)
        self.assertNotIn("belief-as-an-asset-class", xml)
        feed = (ROOT / "feed.xml").read_text()
        self.assertIn("https://www.flipthestock.com/articles/belief-is-the-asset/", feed)
        self.assertNotIn("belief-as-an-asset-class", feed)
        # The homepage now lists only the ten newest stories, so the listing
        # check uses the Explained topic page, which always lists this essay.
        home = (ROOT / "index.html").read_text()
        listing = (ROOT / "articles" / "topic" / "explained" / "index.html").read_text()
        self.assertIn("belief-is-the-asset/", listing)
        self.assertNotIn("belief-as-an-asset-class/", listing)
        self.assertNotIn("articles/belief-as-an-asset-class/", home)


    def test_homepage_next_gathering_shows_at_most_two(self):
        box = re.search(r'<aside class="ft-picks next-box".*?</aside>', self.home, re.S).group(0)
        self.assertLessEqual(box.count('class="event event-compact"'), 2, box)
        self.assertIn("All gatherings", box)

    def test_homepage_hero_photo_keeps_landscape_shape(self):
        css = (ROOT / "site.css").read_text()
        block = re.search(r"\n\.ft-feature-fill \{(.*?)\}", css, re.S).group(1)
        self.assertIn("align-self: start", block)
        self.assertNotIn("align-self: stretch", block)
        pic = re.search(r"\n\.ft-feature-fill \.ft-feature-pic \{(.*?)\}", css, re.S).group(1)
        # 4:3 on the homepage hero since 11 Dec 2026, so the photo matches
        # the height of the lead story and Next gathering at 1180px.
        self.assertIn("aspect-ratio: 4 / 3", pic)
        self.assertNotIn("aspect-ratio: 16 / 9", pic)
        self.assertIn("height: auto", pic)
        self.assertNotIn("height: 100%", pic)


    def test_homepage_hero_has_two_related_headlines_and_photo_alone(self):
        grid = re.search(r"<!-- baked:news-grid -->(.*?)<!-- /baked:news-grid -->", self.home, re.S).group(1)
        lead = re.search(r'<div class="ft-lead">.*?</ul></div>|<div class="ft-lead">.*?</div>', grid, re.S).group(0)
        feature = re.search(r'<div class="ft-feature[^"]*">.*?</ul></div>|<div class="ft-feature[^"]*">.*?</div>', grid, re.S).group(0)
        articles = sorted(self.stacks["articles"], key=lambda a: a["date"], reverse=True)
        if len(articles) >= 2:
            lead_list = re.search(r'<ul class="ft-related">(.*?)</ul>', lead, re.S)
            self.assertIsNotNone(lead_list, lead)
            self.assertEqual(lead_list.group(1).count("<li>"), min(2, len(articles) - 1))
            for a in articles[1:3]:
                self.assertIn("articles/%s/" % a["slug"], lead_list.group(1))
            self.assertNotIn("ft-stamp", lead_list.group(1))
            self.assertLess(lead.index("ft-stamp"), lead.index("ft-related"))
        self.assertNotIn("ft-related", feature)
        css = (ROOT / "site.css").read_text()
        self.assertNotIn(".ft-feature .ft-related", css)
        # Contained hero since 15 Dec 2026: photo and lead story left, 300px right column.
        wide = re.search(r"@media \(min-width: 981px\) \{\s*body\.home \.front \{ padding-top: 0; \}\s*body\.home \.ft-hero \{(.*?)\}", css, re.S)
        self.assertIsNotNone(wide)
        self.assertIn("grid-template-columns: minmax(0, 1fr) 300px", wide.group(1))
        self.assertIn("background: var(--wheat)", wide.group(1))
        # The homepage shares the site-wide container width: no homepage override.
        self.assertNotIn("1360px", css)
        self.assertIsNone(re.search(r"body\.home[^{]*\.wrap\s*\{", css))
        self.assertIsNone(re.search(r"\.home\s+\.wrap\s*\{", css))
        self.assertRegex(css, r"--wrap:\s*1180px;")
        self.assertRegex(css, r"\n\.wrap \{ width: min\(var\(--wrap\), calc\(100% - 40px\)\);")
        home_tag = re.search(r"<body[^>]*>", self.home).group(0)
        self.assertIn('class="home"', home_tag)

    def test_homepage_stories_do_not_repeat(self):
        grid = re.search(r"<!-- baked:news-grid -->(.*?)<!-- /baked:news-grid -->", self.home, re.S).group(1)
        hero = re.search(r'<section class="ft-hero".*?</section>', grid, re.S).group(0)
        rest = grid.replace(hero, "", 1)
        top = re.search(r'<section class="ft-slice".*?<aside class="ft-most"', rest, re.S)
        top_html = top.group(0) if top else ""
        latest = re.search(r'<aside class="ft-most" id="most-read-slot".*?</aside>', grid, re.S).group(0)
        def slugs(html):
            return re.findall(r'href="articles/([a-z0-9-]+)/"', html)
        groups = {"hero": slugs(hero), "top": slugs(top_html), "latest": slugs(latest)}
        seen = {}
        for name, items in groups.items():
            for slug in set(items):
                self.assertNotIn(slug, seen, "%s repeats in %s and %s" % (slug, seen.get(slug), name))
                seen[slug] = name
        articles = sorted(self.stacks["articles"], key=lambda a: a["date"], reverse=True)
        if len(articles) >= 2:
            self.assertEqual(set(groups["hero"]), {a["slug"] for a in articles[:3]})
        if len(articles) >= 6:
            self.assertEqual(set(groups["top"]), {a["slug"] for a in articles[3:6]})
        if len(articles) >= 11:
            self.assertEqual(set(groups["latest"]), {a["slug"] for a in articles[6:11]})

    def test_homepage_next_gathering_hides_time_zone_hint(self):
        css = (ROOT / "site.css").read_text()
        rule = re.search(r"\n\.next-box \.when-hint \{(.*?)\}", css, re.S)
        self.assertIsNotNone(rule)
        self.assertIn("display: none", rule.group(1))
        events = (ROOT / "events" / "index.html").read_text()
        # Since the Dec 15, 2026 redesign, /events/ shows each gathering's own local time and zone.
        self.assertIn('class="ev-next-time"', events)


class TopicPagesAndArticleFoot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stacks = stacks()
        cls.articles = cls.stacks["articles"]

    def test_each_kicker_has_a_topic_page_in_the_sitemap(self):
        xml = (ROOT / "sitemap.xml").read_text()
        slugs = set()
        per_topic = {}
        for article in self.articles:
            kicker = str(article.get("kicker") or "").strip()
            slug = re.sub(r"[^a-z0-9]+", "-", kicker.lower()).strip("-")
            self.assertTrue(slug, article.get("slug"))
            slugs.add(slug)
            page = ROOT / "articles" / "topic" / slug / "index.html"
            self.assertTrue(page.is_file(), "missing topic page for %s" % kicker)
            html = page.read_text()
            self.assertIn("<!-- generated:topic", html)
            self.assertIn("<h1>%s</h1>" % kicker, html)
            # The baked page holds the topic's first page (ARTICLE_PAGE_SIZE in
            # stacks.js); older pieces are reached through the pager.
            per_topic[slug] = per_topic.get(slug, 0) + 1
            if per_topic[slug] <= 10:
                self.assertIn(article["slug"] + "/", html)
            self.assertIn("https://www.flipthestock.com/articles/topic/%s/" % slug, xml)
            # Headings stay at the existing section size, below the masthead.
            self.assertIn('class="sec-head"', html)

    def test_article_tags_point_at_their_topic_page(self):
        for article in self.articles:
            slug = article["slug"]
            kicker = str(article.get("kicker") or "").strip()
            topic = re.sub(r"[^a-z0-9]+", "-", kicker.lower()).strip("-")
            html = (ROOT / "articles" / slug / "index.html").read_text()
            self.assertIn('href="../topic/%s/"' % topic, html)
            self.assertIn('class="ft-tag"', html)
            # The headline tag must not point only at the general Articles page.
            self.assertNotRegex(
                html,
                r'<p class="article-tag"><a class="ft-tag" href="../">',
            )

    def test_article_pages_carry_a_corrections_line(self):
        for article in self.articles:
            html = (ROOT / "articles" / article["slug"] / "index.html").read_text()
            self.assertIn("Spotted an error?", html)
            self.assertIn('href="../../contact/"', html)
            self.assertIn("Send a correction", html)
            self.assertIn("article-correction", html)

    def test_weekday_openings_include_a_date(self):
        weekdays = r"(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)"
        months = r"(January|February|March|April|May|June|July|August|September|October|November|December)"
        for article in self.articles:
            html = str(article.get("html") or "")
            m = re.search(r"<p>(.*?)</p>", html, re.S)
            if not m:
                continue
            first = re.sub(r"<[^>]+>", "", m.group(1))
            opening = first[:160]
            if re.search(r"^On %s\b" % weekdays, opening) or re.search(
                r"^((Early on )|At .* time on )?%s\b" % weekdays, opening
            ):
                self.assertRegex(
                    opening,
                    months,
                    "%s opens on a weekday without a month" % article["slug"],
                )


class EventExpiry(unittest.TestCase):

    def test_past_events_leave_upcoming(self):
        later = render("2030-01-01T00:00:00Z")["events/index.html"]["stack"]
        self.assertIn("Nothing dated is on the calendar just now", later)
        now = render("2026-11-26T12:00:00Z")["events/index.html"]["stack"]
        self.assertIn("Art Basel Miami", now)
        self.assertRegex(now, r'class="ev-(next-time|when)"')

    def test_austin_meetup_is_listed_and_cross_linked(self):
        events = render("2026-12-03T18:00:00Z")["events/index.html"]["stack"]
        home = render("2026-12-03T18:00:00Z")["index.html"]["news-grid"]
        self.assertIn("Crypto Curious Austin: Bitcoin, Memecoins", events)
        starts = [event.get("start") or "" for event in stacks()["events"]]
        self.assertIn("2026-12-05T22:00:00Z", starts)
        self.assertIn("/articles/austin-beginners-meetup/", events)
        self.assertIn("Read the story", events)
        self.assertNotIn("No dated next meeting was listed on Meetup as of 24 November", events)
        self.assertIn("listed under Upcoming", events)
        # On 3 Dec the homepage box held the next online gathering, Art Basel
        # Miami and Austin; it now shows at most two, so Austin (the third) is
        # reached from the Events page instead.
        box = re.search(r'<aside class="ft-picks next-box".*?</aside>', home, re.S).group(0)
        self.assertLessEqual(box.count('class="event event-compact"'), 2, box)
        self.assertIn("Art Basel Miami", box)


if __name__ == "__main__":
    unittest.main()
