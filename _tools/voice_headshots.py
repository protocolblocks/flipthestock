#!/usr/bin/env python3
"""Headshots for the Voices page (/voices/) and the homepage Community voices strip.

Headshots are stored in the repo as assets/voices/<lowercase handle>.jpg
(160 x 160, square). A voice with no file there gets an initials monogram, so
new handles never break the build.

Run from the repo root:
    python3 _tools/voice_headshots.py --missing
        List quoted handles that have no headshot yet.
    python3 _tools/voice_headshots.py --from-dir DIR
        Add headshots from image files named <handle>.jpg/.png/.webp in DIR
        (for example saved X profile images, the _400x400 size). Each is
        centre-cropped to a square, resized to 160 px and saved as an
        optimised JPEG.
    python3 _tools/voice_headshots.py HANDLE=URL [HANDLE=URL ...]
        Download each image URL (an X profile_image_url, with _normal swapped
        for _400x400) and save it the same way.

Afterwards run the normal build (sync_chrome, build_articles, bake_pages) so
voices/index.html, library.js (STACKS.voiceHeadshots) and the homepage strip
pick up the new files.
"""
from __future__ import annotations

import io
import re
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_articles  # noqa: E402
import build_voices  # noqa: E402

SIZE = 160
EXTS = (".jpg", ".jpeg", ".png", ".webp")


def save_headshot(handle: str, data: bytes) -> Path:
    from PIL import Image

    key = handle.strip().lstrip("@").lower()
    if not re.fullmatch(r"[a-z0-9_]+", key):
        raise ValueError("bad handle: %s" % handle)
    im = Image.open(io.BytesIO(data)).convert("RGB")
    w, h = im.size
    side = min(w, h)
    im = im.crop(((w - side) // 2, (h - side) // 2, (w - side) // 2 + side, (h - side) // 2 + side))
    im = im.resize((SIZE, SIZE), Image.LANCZOS)
    build_voices.HEADSHOTS.mkdir(parents=True, exist_ok=True)
    out = build_voices.HEADSHOTS / ("%s.jpg" % key)
    im.save(out, "JPEG", quality=82, optimize=True, progressive=True)
    return out


def quoted_handles() -> list[str]:
    stacks = build_articles.load_stacks()
    articles = build_articles.valid_articles(build_articles.load_articles(stacks))
    return [r["handle"] for r in build_voices.collect(articles)]


def missing() -> list[str]:
    shots = set(build_voices.headshot_handles())
    return [h for h in quoted_handles() if h.lower() not in shots]


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--missing":
        todo = missing()
        print("\n".join(todo) if todo else "every quoted handle has a headshot")
        return 0
    pairs: list[tuple[str, bytes]] = []
    if argv[0] == "--from-dir":
        folder = Path(argv[1])
        for f in sorted(folder.iterdir()):
            if f.suffix.lower() in EXTS:
                pairs.append((f.stem, f.read_bytes()))
    else:
        for arg in argv:
            if "=" not in arg:
                print("expected HANDLE=URL, got %s" % arg)
                return 2
            handle, url = arg.split("=", 1)
            url = url.replace("_normal.", "_400x400.")
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            try:
                pairs.append((handle, urllib.request.urlopen(req, timeout=30).read()))
            except Exception as exc:  # noqa: BLE001
                print("could not download @%s: %s (monogram will be used)" % (handle, exc))
    for handle, data in pairs:
        try:
            print("saved", save_headshot(handle, data).relative_to(build_voices.ROOT))
        except Exception as exc:  # noqa: BLE001
            print("skipped %s: %s" % (handle, exc))
    todo = missing()
    if todo:
        print("still without a headshot (monogram used): %s" % ", ".join(todo))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
