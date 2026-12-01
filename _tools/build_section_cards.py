#!/usr/bin/env python3
"""Compose a distinct 1200x630 share card for each main section and stamp
its og:image / twitter:image tags (with a ?v= content hash).

Run from the repo root:
    python3 _tools/build_section_cards.py

Cards are written to assets/card-<section>.jpg. These section pages are
static HTML that no generator rewrites, so the tags stay put. Market Data
has its own builder (build_market_card.py). Individual articles, memes and
videos keep their per-item share images.
"""
from __future__ import annotations

import hashlib
import html
import io
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ORIGIN = "https://www.flipthestock.com"
W, H = 1200, 630
PAPER = (255, 241, 229)
WHEAT = (242, 223, 206)
INK = (51, 48, 46)
MUTED = (102, 96, 92)
LINE = (204, 193, 183)
CLARET = (153, 15, 61)
TEAL = (13, 118, 128)
GOLD = (201, 150, 40)
PAD = 56

G = Path("/usr/share/fonts/truetype/sand-box/google")
FRANK = G / "Frank Ruhl Libre/FrankRuhlLibre-VariableFont_wght.ttf"
NEWS = G / "Newsreader/Newsreader-VariableFont_opsz,wght.ttf"
SANS = G / "Public Sans/PublicSans-VariableFont_wght.ttf"


def font(path, size, weight, opsz=None):
    f = ImageFont.truetype(str(path), size=size)
    f.set_variation_by_axes([weight] if opsz is None else [weight, opsz])
    return f


def wrap(draw, text, f, width):
    lines, cur = [], ""
    for word in text.split():
        t = (cur + " " + word).strip()
        if draw.textlength(t, font=f) <= width:
            cur = t
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def cover(path, size):
    im = Image.open(path).convert("RGB")
    s = max(size[0] / im.width, size[1] / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    l, t = (im.width - size[0]) // 2, (im.height - size[1]) // 2
    return im.crop((l, t, l + size[0], t + size[1]))


def shadowed(card, im, xy, blur=14, off=8):
    sh = Image.new("RGBA", (im.width + 80, im.height + 80), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle((40, 40, 40 + im.width, 40 + im.height), fill=(51, 48, 46, 90))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    card.paste(sh, (xy[0] - 40 + off, xy[1] - 40 + off), sh)
    card.paste(im, xy)


# ---- right-hand art, each in a 460x470 area at x=684..1144, y=80..550 ----
AX, AY, AW, AH = 690, 100, 454, 430


def art_home(card, d):
    im = cover(ROOT / "assets/shrine.jpg", (AW, AH))
    shadowed(card, im, (AX, AY))
    d.rectangle((AX, AY, AX + AW, AY + AH), outline=CLARET, width=4)


def art_articles(card, d):
    d.rectangle((AX, AY, AX + AW, AY + AH), fill=(255, 251, 246), outline=LINE, width=2)
    hf = font(NEWS, 30, 600, 40)
    x = AX + 28
    d.rectangle((x, AY + 30, x + 90, AY + 36), fill=CLARET)
    for i, w in enumerate((380, 300)):
        d.rectangle((x, AY + 56 + i * 40, x + w, AY + 80 + i * 40), fill=INK)
    d.rectangle((x, AY + 150, x + 398, AY + 152), fill=LINE)
    for col in range(2):
        cx = x + col * 206
        for r in range(9):
            d.rectangle((cx, AY + 172 + r * 28, cx + (188 if r % 4 != 3 else 120), AY + 180 + r * 28), fill=LINE)
    d.rectangle((x + 206, AY + 172, x + 394, AY + 300), fill=TEAL)


def art_memes(card, d):
    st = Image.open(ROOT / "assets/sticker.jpg").convert("RGB").resize((330, 330), Image.LANCZOS)
    frame = Image.new("RGB", (366, 410), (255, 252, 247))
    frame.paste(st, (18, 18))
    fd = ImageDraw.Draw(frame)
    fd.text((183, 372), "MEME OF THE DAY", font=font(SANS, 20, 700), fill=CLARET, anchor="mm")
    rot = frame.convert("RGBA").rotate(6, expand=True, resample=Image.BICUBIC, fillcolor=(0, 0, 0, 0))
    sh = Image.new("RGBA", (rot.width + 80, rot.height + 80), (0, 0, 0, 0))
    sh.paste((51, 48, 46, 90), (40, 40), rot.split()[3])
    sh = sh.filter(ImageFilter.GaussianBlur(12))
    px, py = AX + (AW - rot.width) // 2, AY + (AH - rot.height) // 2
    card.paste(sh, (px - 32, py - 32), sh)
    card.paste(rot, (px, py), rot)
    # starburst
    import math
    cx, cy, pts = AX + 60, AY + 70, []
    for i in range(24):
        r = 62 if i % 2 == 0 else 40
        a = math.pi * i / 12
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.polygon(pts, fill=GOLD)
    d.text((cx, cy), "NEW", font=font(SANS, 26, 800), fill=INK, anchor="mm")


def art_videos(card, d):
    im = cover(ROOT / "assets/shrine.jpg", (AW, 255))
    im = Image.eval(im, lambda v: int(v * 0.8))
    y0 = AY + 70
    shadowed(card, im, (AX, y0))
    d.rectangle((AX, y0, AX + AW, y0 + 255), outline=INK, width=4)
    cx, cy = AX + AW // 2, y0 + 127
    d.ellipse((cx - 48, cy - 48, cx + 48, cy + 48), fill=PAPER)
    d.polygon([(cx - 14, cy - 26), (cx - 14, cy + 26), (cx + 28, cy)], fill=CLARET)
    d.rectangle((AX, y0 + 285, AX + AW, y0 + 291), fill=LINE)
    d.rectangle((AX, y0 + 285, AX + 190, y0 + 291), fill=CLARET)
    d.ellipse((AX + 182, y0 + 280, AX + 198, y0 + 296), fill=CLARET)


def art_events(card, d):
    d.rectangle((AX, AY, AX + AW, AY + AH), fill=(255, 251, 246), outline=LINE, width=2)
    d.rectangle((AX, AY, AX + AW, AY + 88), fill=TEAL)
    for rx in (AX + 90, AX + AW - 90):
        d.rounded_rectangle((rx - 7, AY - 18, rx + 7, AY + 30), 7, fill=INK)
    cw, ch = AW // 7, 48
    for r in range(5):
        for c in range(7):
            x, y = AX + c * cw + 8, AY + 112 + r * (ch + 12)
            hot = (r, c) == (2, 4)
            d.rounded_rectangle((x, y, x + cw - 14, y + ch), 6, fill=CLARET if hot else WHEAT)
    d.text((AX + AW // 2, AY + 44), "GATHERINGS", font=font(SANS, 28, 700), fill=PAPER, anchor="mm")


def art_explained(card, d):
    d.rectangle((AX, AY, AX + AW, AY + AH), fill=INK)
    cx, cy = AX + AW // 2, AY + AH // 2
    for i, r in enumerate((185, 150, 115, 80)):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=GOLD, width=4 if i else 6)
    d.ellipse((cx - 56, cy - 56, cx + 56, cy + 56), fill=GOLD)
    d.text((cx, cy), "?", font=font(NEWS, 88, 600, 60), fill=INK, anchor="mm")


def art_contact(card, d):
    x0, y0, x1, y1 = AX + 20, AY + 80, AX + AW - 20, AY + AH - 60
    d.rectangle((x0, y0, x1, y1), fill=(255, 251, 246), outline=INK, width=4)
    d.line((x0, y0, (x0 + x1) // 2, (y0 + y1) // 2 + 20, x1, y0), fill=INK, width=4)
    d.line((x0, y1, (x0 + x1) // 2 - 60, (y0 + y1) // 2 + 20), fill=LINE, width=3)
    d.line((x1, y1, (x0 + x1) // 2 + 60, (y0 + y1) // 2 + 20), fill=LINE, width=3)
    d.ellipse((x1 - 90, y1 - 70, x1 - 20, y1), fill=CLARET)


CARDS = [
    # slug, page, kicker, title, tagline, accent, art, alt
    ("home", "index.html", "SPX6900", "The latest on SPX6900",
     "News, memes, videos and gatherings from the community.", CLARET, art_home,
     "Flip the Stock: the latest on SPX6900, beside a small winged figure at a pink-lit desk."),
    ("articles", "articles/index.html", "ARTICLES", "Stories from the SPX6900 community",
     "Reporting and essays on the people and ideas behind it.", CLARET, art_articles,
     "Flip the Stock Articles, with a newspaper page of headline and columns."),
    ("memes", "memes/index.html", "MEMES", "The meme wall",
     "The community's best SPX6900 images, with a new pick every day.", GOLD, art_memes,
     "Flip the Stock Memes, with a tilted sticker of a small winged figure in green visor glasses."),
    ("videos", "videos/index.html", "VIDEOS", "Watch SPX6900",
     "One standout video a day, from X and YouTube.", INK, art_videos,
     "Flip the Stock Videos, with a video player showing a play button."),
    ("events", "events/index.html", "GATHERINGS", "Meet the community",
     "Upcoming SPX6900 meetups and events, in person and online.", TEAL, art_events,
     "Flip the Stock Gatherings, with a calendar page and one highlighted day."),
    ("explained", "explained/index.html", "EXPLAINED", "SPX6900, explained",
     "Belief as an asset class: the principles and a short history.", GOLD, art_explained,
     "Flip the Stock Explained, with concentric gold rings around a question mark."),
    ("contact", "contact/index.html", "CONTACT", "Get in touch",
     "Questions, tips and gatherings for the community site.", TEAL, art_contact,
     "Flip the Stock Contact, with an envelope."),
]


def compose(kicker, title, tagline, accent, art):
    card = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(card)
    d.rectangle((0, 0, W, 10), fill=accent)
    mast = font(FRANK, 58, 500)
    d.text((PAD, 44), "FLIP THE STOCK", font=mast, fill=INK)
    d.line((PAD, 124, 640, 124), fill=LINE, width=2)
    d.text((PAD, 160), kicker, font=font(SANS, 22, 700), fill=accent if accent != GOLD else CLARET)
    tf = font(NEWS, 50, 500, 54)
    y = 200
    for line in wrap(d, title, tf, 590):
        d.text((PAD, y), line, font=tf, fill=INK)
        y += 62
    y += 14
    sf = font(NEWS, 28, 400, 30)
    for line in wrap(d, tagline, sf, 570):
        d.text((PAD, y), line, font=sf, fill=MUTED)
        y += 38
    d.text((PAD, H - 62), "flipthestock.com", font=font(SANS, 22, 600), fill=MUTED)
    art(card, d)
    return card


def save(im, path, limit=200_000):
    q = 90
    while True:
        b = io.BytesIO()
        im.save(b, "JPEG", quality=q, optimize=True, subsampling=0 if q > 80 else 2)
        if len(b.getvalue()) <= limit or q <= 60:
            break
        q -= 4
    if len(b.getvalue()) > limit:
        raise SystemExit("card too large: %s" % path)
    path.write_bytes(b.getvalue())


def stamp(page, url, alt):
    t = page.read_text()
    a = html.escape(alt, quote=True)
    for pat, rep in (
        (r'(<meta property="og:image" content=")[^"]*(")', url),
        (r'(<meta name="twitter:image" content=")[^"]*(")', url),
        (r'(<meta property="og:image:alt" content=")[^"]*(")', a),
        (r'(<meta name="twitter:image:alt" content=")[^"]*(")', a),
    ):
        t, n = re.subn(pat, lambda m: m.group(1) + rep + m.group(2), t, count=1)
        if n != 1:
            raise SystemExit("could not stamp %s" % page)
    page.write_text(t)


def main():
    for slug, page, kicker, title, tagline, accent, art, alt in CARDS:
        out = ROOT / "assets" / ("card-%s.jpg" % slug)
        save(compose(kicker, title, tagline, accent, art), out)
        v = hashlib.sha1(out.read_bytes()).hexdigest()[:8]
        stamp(ROOT / page, "%s/assets/%s?v=%s" % (ORIGIN, out.name, v), alt)
        print("wrote", out.name, out.stat().st_size)


if __name__ == "__main__":
    main()
