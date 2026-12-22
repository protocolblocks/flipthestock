#!/usr/bin/env python3
"""Bake the rendered HTML of every dynamic list into its static HTML page.

Run from the repo root:
    python3 _tools/bake_pages.py          # rewrite the baked blocks in place
    python3 _tools/bake_pages.py --check  # exit 1 if any page is out of date

The pages still load library.js and stacks.js so interactive features (video
embeds, meme lightbox, live local event times) work as before; baking gives
search engines and no-JS readers the full rendered HTML immediately.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import calendar_feed
import media_pages

ROOT = Path(__file__).resolve().parent.parent
RENDERER = Path(__file__).resolve().parent / "bake_render.js"

PAGES = {
    "index.html": ["home-hero", "home-memes", "home-videos", "home-voices"],
    "memes/index.html": ["stack"],
    "videos/index.html": ["stack"],
    "events/index.html": ["stack"],
}


class BakeError(Exception):
    pass


def render_all() -> dict[str, dict[str, str]]:
    proc = subprocess.run(
        ["node", str(RENDERER)],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise BakeError("bake_render.js failed: %s" % (proc.stderr.strip() or proc.stdout.strip()))
    try:
        data = json.loads(proc.stdout)
    except ValueError as err:
        raise BakeError("bake_render.js returned invalid JSON: %s" % err)
    if not isinstance(data, dict):
        raise BakeError("bake_render.js returned %s, expected object" % type(data).__name__)
    return data


def bake_block(html: str, element_id: str, inner: str, page: str) -> str:
    marked = re.compile(
        r"(<!-- baked:%s -->).*?(<!-- /baked:%s -->)" % (re.escape(element_id), re.escape(element_id)),
        re.S,
    )
    if marked.search(html):
        return marked.sub(lambda m: m.group(1) + inner + m.group(2), html, count=1)

    empty = re.compile(
        r'(<[a-z][a-z0-9]*\b[^>]*\bid="%s"[^>]*>)\s*(</[a-z][a-z0-9]*>)' % re.escape(element_id),
        re.S,
    )
    if empty.search(html):
        return empty.sub(
            lambda m: "%s<!-- baked:%s -->%s<!-- /baked:%s -->%s"
            % (m.group(1), element_id, inner, element_id, m.group(2)),
            html,
            count=1,
        )
    raise BakeError("%s: no #%s container or baked markers found" % (page, element_id))


def load_stacks() -> dict:
    script = (
        'const fs = require("fs"), vm = require("vm");'
        'const ctx = { window: {} }; ctx.window = ctx;'
        'vm.runInNewContext(fs.readFileSync(process.argv[1], "utf8"), ctx);'
        'process.stdout.write(JSON.stringify(ctx.STACKS || {}));'
    )
    proc = subprocess.run(
        ["node", "-e", script, str(ROOT / "library.js")],
        capture_output=True, text=True, check=True,
    )
    return json.loads(proc.stdout)


def bake(check: bool = False) -> list[str]:
    rendered = render_all()
    stacks = load_stacks()
    videos = stacks.get("videos") or []
    memes = stacks.get("memes") or []
    redirects = media_pages.hash_redirects(
        videos, memes, media_pages.video_slugs(videos), media_pages.meme_slugs(memes)
    )
    changed = []
    for page, ids in PAGES.items():
        path = ROOT / page
        if not path.exists():
            raise BakeError("missing %s" % page)
        old = path.read_text(encoding="utf-8")
        new = old
        for element_id in ids:
            inner = (rendered.get(page) or {}).get(element_id)
            if inner is None:
                raise BakeError("%s: renderer returned nothing for #%s" % (page, element_id))
            if "<!--" in inner:
                raise BakeError("%s: rendered #%s contains a comment" % (page, element_id))
            new = bake_block(new, element_id, inner, page)
        if page in redirects:
            new = media_pages.inject_hash_redirect(new, redirects[page])
        if new != old:
            changed.append(page)
            if not check:
                path.write_text(new, encoding="utf-8")
    changed.extend(media_pages.publish(stacks=stacks, check=check))
    changed.extend(calendar_feed.publish(stacks=stacks, check=check))
    return changed


def main(argv: list[str]) -> int:
    check = "--check" in argv
    changed = bake(check=check)
    if check:
        if changed:
            print("baked blocks out of date: %s" % ", ".join(changed))
            return 1
        print("baked blocks are current")
        return 0
    for page in PAGES:
        print("%s %s" % ("baked" if page in changed else "unchanged", page))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv[1:]))
    except BakeError as err:
        sys.stderr.write("bake_pages: %s\n" % err)
        raise SystemExit(1)
