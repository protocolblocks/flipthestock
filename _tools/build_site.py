#!/usr/bin/env python3
"""Unified build script for the Flip the Stock SPX6900 Art & Culture Archive.

Run from the repo root:
    python3 _tools/build_site.py          # build voices, bake pages, sync chrome, refresh sitemap
    python3 _tools/build_site.py --check  # exit 1 if anything is out of date
"""
from __future__ import annotations

import datetime as _dt
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import bake_pages
import build_voices
import media_pages
import redirect_pages
import sync_chrome

ROOT = Path(__file__).resolve().parent.parent
ORIGIN = "https://www.flipthestock.com"
SITEMAP = ROOT / "sitemap.xml"


def build_sitemap(stacks: dict, check: bool = False) -> bool:
    today = _dt.date.today().isoformat()
    memes = stacks.get("memes") or []
    videos = stacks.get("videos") or []
    meme_slugs = media_pages.meme_slugs(memes)
    video_slugs = media_pages.video_slugs(videos)

    newest_meme = max((str(m.get("date") or "") for m in memes), default=today) or today
    newest_video = max((str(v.get("date") or "") for v in videos), default=today) or today
    newest_any = max(newest_meme, newest_video, today)

    urls: list[tuple[str, str]] = [
        ("/", newest_any),
        ("/aeons/", newest_any),
        ("/events/", today),
        ("/explained/", today),
        ("/contact/", today),
        ("/wall/", newest_any),
    ]
    for meme in memes:
        slug = meme_slugs.get(media_pages.meme_key(meme))
        if slug:
            d = str(meme.get("date") or media_pages.entry_date(meme, "meme") or newest_meme)
            urls.append(("/memes/%s/" % slug, d))
    for video in videos:
        slug = video_slugs.get(media_pages.video_key(video))
        if slug:
            d = str(video.get("date") or media_pages.entry_date(video, "video") or newest_video)
            urls.append(("/videos/%s/" % slug, d))

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for path, lastmod in urls:
        lines.append("  <url>")
        lines.append("    <loc>%s%s</loc>" % (ORIGIN, path))
        lines.append("    <lastmod>%s</lastmod>" % lastmod)
        lines.append("  </url>")
    lines.append("</urlset>")
    xml = "\n".join(lines) + "\n"
    ET.fromstring(xml)  # validate well-formed XML

    old = SITEMAP.read_text(encoding="utf-8") if SITEMAP.exists() else ""
    if xml != old:
        if not check:
            SITEMAP.write_text(xml, encoding="utf-8")
        return True
    return False


def main(argv: list[str]) -> int:
    check = "--check" in argv
    if check:
        stale = []
        if build_voices.build(check=True):
            stale.append("aeons/index.html")
        if redirect_pages.publish(build_voices.load_stacks(), check=True):
            stale.append("redirect pages")
        if bake_pages.bake(check=True):
            stale.append("baked pages")
        if build_sitemap(build_voices.load_stacks(), check=True):
            stale.append("sitemap.xml")
        if stale:
            print("build_site: out of date:", ", ".join(stale))
            return 1
        print("build_site: everything is current")
        return 0

    sync_chrome.sync()
    build_voices.build(check=False)
    bake_pages.bake(check=False)
    for rel in redirect_pages.publish(build_voices.load_stacks(), check=False):
        print("updated", rel)
    if build_sitemap(build_voices.load_stacks(), check=False):
        print("updated sitemap.xml")
    else:
        print("sitemap.xml unchanged")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
