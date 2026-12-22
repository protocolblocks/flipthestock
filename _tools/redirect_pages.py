#!/usr/bin/env python3
"""Old section URLs kept as clean redirect pages.

    /art/     -> /           (keeps #memes, #videos, ?type=memes, ?type=videos)
    /memes/   -> /#memes   (old /memes/#m-<name> links still go to the meme page)
    /videos/  -> /#videos  (old /videos/#v-<id> links still go to the video page)
    /voices/  -> /aeons/       (any #handle is carried over)

Each page uses a meta refresh, a JS redirect, and a fallback link.
"""
from __future__ import annotations

import json
from pathlib import Path

import media_pages

ROOT = Path(__file__).resolve().parent.parent
ORIGIN = "https://www.flipthestock.com"


def _page(title: str, target: str, label: str, script: str) -> str:
    canon = ORIGIN + target.split("#")[0]
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} — Flip the Stock</title>
  <meta http-equiv="refresh" content="0; url={ORIGIN}{target}">
  <link rel="canonical" href="{canon}">
  <meta name="robots" content="noindex, follow">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  {script}
</head>
<body>
  <p>This page has moved to <a href="{target}">{label}</a>.</p>
</body>
</html>
"""


def _item_script(mapping: dict[str, str], target: str) -> str:
    payload = json.dumps(mapping, ensure_ascii=True, separators=(",", ":"))
    return (
        '<script>(function(){var h=String(location.hash||"").replace(/^#/,"");'
        "var m=%s;if(h&&m[h]){location.replace(m[h]);return;}"
        "location.replace(%s);})();</script>" % (payload, json.dumps(target))
    )


def pages(stacks: dict) -> dict[str, str]:
    videos = media_pages.valid_videos(stacks)
    memes = media_pages.valid_memes(stacks)
    tables = media_pages.hash_redirects(videos, memes, media_pages.video_slugs(videos), media_pages.meme_slugs(memes))
    return {
        "memes/index.html": _page("Memes", "/#memes", "Art: Memes",
                                  _item_script(tables["memes/index.html"], "/#memes")),
        "videos/index.html": _page("Videos", "/#videos", "Art: Videos",
                                   _item_script(tables["videos/index.html"], "/#videos")),
        "art/index.html": _page("Art", "/", "Art",
                                '<script>location.replace("/"+(location.search||"")+(location.hash||""));</script>'),
        "voices/index.html": _page("Voices", "/aeons/", "Aeons",
                                   '<script>location.replace("/aeons/"+(location.hash||""));</script>'),
    }


def publish(stacks: dict, check: bool = False) -> list[str]:
    changed = []
    for rel, html in pages(stacks).items():
        path = ROOT / rel
        old = path.read_text(encoding="utf-8") if path.exists() else ""
        if old != html:
            changed.append(rel)
            if not check:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(html, encoding="utf-8")
    return changed
