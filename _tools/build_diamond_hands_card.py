#!/usr/bin/env python3
"""Compose the Diamond Hands Report share card and stamp its og:image tags.

Run from the repo root:
    python3 _tools/build_diamond_hands_card.py

Reads the same figures as the page (data/diamond-hands.json and
data/holding-periods.json via build_diamond_hands), writes
assets/diamond-hands-card.jpg (1200x630) and points the page's og:image and
twitter:image tags at it with a content-hash cache-buster. Called from
build_diamond_hands.py. No coin imagery. Jekyll skips folders starting with "_".
"""
from __future__ import annotations

import hashlib
import io
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import build_diamond_hands as report
import build_market_card as cardlib

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "diamond-hands-card.jpg"
PAGE = ROOT / "diamond-hands" / "index.html"
ORIGIN = "https://www.flipthestock.com"
W, H = 1200, 630
PAD_X, PAD_Y = 56, 40
PAPER, WHEAT, INK = cardlib.PAPER, cardlib.WHEAT, cardlib.INK
MUTED, LINE = cardlib.MUTED, cardlib.LINE


def share_alt(coins: list[dict]) -> str:
    parts = []
    for c in coins:
        parts.append("%s %s" % (c["name"], ("about %.0f%%" % c["pct"]) if c["approx"] else report.pct1(c["pct"])))
    return ("Bar chart of the share of supply unmoved for one year or more: %s. As of %s."
            % (", ".join(parts), report.long_date(max(c["as_of"] for c in coins))))


def compose(coins: list[dict]) -> Image.Image:
    load = cardlib.load_font
    wordmark_font = load(cardlib.FRANK, 40, 500)
    title_font = load(cardlib.NEWS, 48, 500, opsz=54)
    label_font = load(cardlib.SANS, 18, 600)
    name_font = load(cardlib.SANS, 30, 600)
    value_font = load(cardlib.NEWS, 44, 500, opsz=54)
    tick_font = load(cardlib.SANS, 17, 500)
    foot_font = load(cardlib.SANS, 22, 500)

    card = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(card)
    y = PAD_Y
    d.text((PAD_X, y), "FLIP THE STOCK", font=wordmark_font, fill=INK)
    y += d.textbbox((0, 0), "FLIP THE STOCK", font=wordmark_font)[3] + 8
    d.line((PAD_X, y, W - PAD_X, y), fill=LINE, width=2)
    y += 18
    d.text((PAD_X, y), "Diamond Hands Report", font=title_font, fill=INK)
    y += d.textbbox((0, 0), "Diamond Hands Report", font=title_font)[3] + 14
    d.text((PAD_X, y), "SHARE OF SUPPLY UNMOVED FOR 1 YEAR OR MORE", font=label_font, fill=MUTED)
    y += d.textbbox((0, 0), "X", font=label_font)[3] + 26

    label_w = 210
    value_w = 270
    track_x0 = PAD_X + label_w
    track_x1 = W - PAD_X - value_w
    bar_h, gap = 62, 34
    for c in coins:
        name = c["name"]
        d.text((PAD_X, y + bar_h / 2), name, font=name_font, fill=INK, anchor="lm")
        d.rectangle((track_x0, y, track_x1, y + bar_h), fill=WHEAT)
        if c["pct"] is not None:
            fill_x = track_x0 + (track_x1 - track_x0) * c["pct"] / 100.0
            d.rectangle((track_x0, y, fill_x, y + bar_h), fill=INK)
            text = ("About %.0f%%" % c["pct"]) if c["approx"] else report.pct1(c["pct"])
        else:
            text = "—"
        d.text((W - PAD_X, y + bar_h / 2), text, font=value_font, fill=INK, anchor="rm")
        y += bar_h + gap
    # Axis
    d.line((track_x0, y - gap + 12, track_x1, y - gap + 12), fill=MUTED, width=1)
    for v in (0, 25, 50, 75, 100):
        x = track_x0 + (track_x1 - track_x0) * v / 100.0
        anchor = "la" if v == 0 else ("ra" if v == 100 else "ma")
        d.text((x, y - gap + 18), "%d%s" % (v, "%" if v == 100 else ""), font=tick_font, fill=MUTED, anchor=anchor)

    sources = sorted({c["source"].get("name") for c in coins if c["source"].get("name")})
    footer = "As of %s.  Sources: %s." % (
        report.long_date(max(c["as_of"] for c in coins)),
        ", ".join(sources[:-1]) + " and " + sources[-1] if len(sources) > 1 else sources[0],
    )
    fh = d.textbbox((0, 0), footer, font=foot_font)[3]
    d.text((PAD_X, H - PAD_Y - fh + 4), footer, font=foot_font, fill=MUTED)
    return card


def build() -> Path:
    coins = report.load_coins()
    card = compose(coins)
    cardlib.save_jpeg(card, OUT)
    version = hashlib.sha1(OUT.read_bytes()).hexdigest()[:8]
    url = "%s/assets/%s?v=%s" % (ORIGIN, OUT.name, version)
    changed = cardlib.stamp_share_tags(PAGE, url, share_alt(coins))
    print("wrote %s (%s bytes)%s" % (OUT.relative_to(ROOT), OUT.stat().st_size,
                                      ", stamped share tags" if changed else ", share tags already current"))
    return OUT


if __name__ == "__main__":
    try:
        build()
    except cardlib.BuildError as e:
        sys.exit("build_diamond_hands_card failed: %s" % e)
