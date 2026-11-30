#!/usr/bin/env python3
"""Compose the Market Data share card and stamp its og:image tags.

Run from the repo root:
    python3 _tools/build_market_card.py

Reads data/comparison.json, writes assets/market-data-card.jpg (1200x630),
and points the Market Data page's og:image and twitter:image tags at that
file with a content-hash cache-buster. Called from update_holders.py after
the daily comparison refresh. Jekyll skips folders starting with "_".
"""
from __future__ import annotations

import hashlib
import html
import io
import json
import math
import re
import sys
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import build_market_data as market  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
COMPARISON = ROOT / "data" / "comparison.json"
OUT = ROOT / "assets" / "market-data-card.jpg"
PAGE = ROOT / "market-data" / "index.html"
ORIGIN = "https://www.flipthestock.com"

WIDTH, HEIGHT = 1200, 630
PAPER = (255, 241, 229)
WHEAT = (242, 223, 206)
INK = (51, 48, 46)
MUTED = (102, 96, 92)
LINE = (204, 193, 183)
CLARET = (153, 15, 61)
TEAL = (13, 118, 128)

FRANK = Path("/usr/share/fonts/truetype/sand-box/google/Frank Ruhl Libre/FrankRuhlLibre-VariableFont_wght.ttf")
NEWS = Path("/usr/share/fonts/truetype/sand-box/google/Newsreader/Newsreader-VariableFont_opsz,wght.ttf")
SANS = Path("/usr/share/fonts/truetype/sand-box/google/Public Sans/PublicSans-VariableFont_wght.ttf")

# Leave a comfortable margin so X's 1.91:1 crop does not clip type or the chart.
PAD_X = 56
PAD_Y = 40


class BuildError(Exception):
    pass


def load_font(path: Path, size: int, weight: float, opsz: float | None = None) -> ImageFont.FreeTypeFont:
    if not path.is_file():
        raise BuildError("font not found: %s" % path)
    font = ImageFont.truetype(str(path), size=size)
    if opsz is None:
        font.set_variation_by_axes([weight])
    else:
        font.set_variation_by_axes([weight, opsz])
    return font


def load_json(path: Path) -> dict:
    if not path.exists():
        raise BuildError("missing %s" % path)
    try:
        data = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as e:
        raise BuildError("could not read %s: %s" % (path, e)) from e
    if not isinstance(data, dict):
        raise BuildError("%s is not an object" % path)
    return data


def period_row(data: dict, period_id: str) -> dict | None:
    rows = data.get("periods")
    if not isinstance(rows, list):
        return None
    for row in rows:
        if isinstance(row, dict) and row.get("id") == period_id:
            return row
    return None


def chart_points(chart: dict, key: str) -> list[tuple[datetime, float]]:
    rows = chart.get(key) if isinstance(chart, dict) else None
    if not isinstance(rows, list):
        return []
    out = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        day = row.get("date")
        value = row.get("value")
        if not isinstance(day, str) or not isinstance(value, (int, float)) or isinstance(value, bool):
            continue
        if not math.isfinite(value):
            continue
        try:
            dt = datetime.strptime(day, "%Y-%m-%d")
        except ValueError:
            continue
        out.append((dt, float(value)))
    return out


def sources_line(data: dict) -> str:
    sources = data.get("sources") if isinstance(data.get("sources"), dict) else {}
    names = []
    spx = sources.get("spx6900")
    if isinstance(spx, list):
        for item in spx:
            if isinstance(item, dict) and item.get("name"):
                names.append(str(item["name"]))
    sp500 = sources.get("sp500")
    if isinstance(sp500, dict) and sp500.get("name"):
        names.append(str(sp500["name"]))
    preferred = [name for name in ("CoinGecko", "DefiLlama", "FRED") if name in names]
    for name in names:
        if name not in preferred:
            preferred.append(name)
    if not preferred:
        return ""
    if len(preferred) == 1:
        return "Sources: %s." % preferred[0]
    return "Sources: %s and %s." % (", ".join(preferred[:-1]), preferred[-1])


def share_alt(data: dict) -> str:
    as_of = market.format_as_of_date(data.get("as_of") or "")
    if as_of:
        clause = as_of[0].lower() + as_of[1:]
        if not clause.endswith("."):
            clause += "."
        return (
            "Chart of 12-month price returns for SPX6900 and the S&P 500, "
            "both rebased to 100, with one-year figures, %s" % clause
        )
    return (
        "Chart of 12-month price returns for SPX6900 and the S&P 500, "
        "both rebased to 100, with one-year figures."
    )


def return_colour(value) -> tuple[int, int, int]:
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or value == 0:
        return INK
    return TEAL if value > 0 else CLARET


def format_return_number(n) -> str:
    """The percentage only; arrows are drawn as shapes (the site fonts lack the glyphs)."""
    if not isinstance(n, (int, float)) or isinstance(n, bool) or not math.isfinite(n):
        return "—"
    return format(abs(n), ",.1f") + "%"


def draw_arrow(draw: ImageDraw.ImageDraw, x: int, mid_y: int, direction: str, colour: tuple[int, int, int], size: int = 18) -> int:
    """Draw a solid up, down or dash marker. Returns the width consumed."""
    if direction == "flat" or direction not in {"up", "down"}:
        w = size
        draw.rectangle((x, mid_y - 1, x + w, mid_y + 1), fill=colour)
        return w
    if direction == "up":
        pts = [(x + size / 2, mid_y - size / 2), (x, mid_y + size / 2), (x + size, mid_y + size / 2)]
    else:
        pts = [(x, mid_y - size / 2), (x + size, mid_y - size / 2), (x + size / 2, mid_y + size / 2)]
    draw.polygon(pts, fill=colour)
    return size


def text_size(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont) -> tuple[int, int, int, int]:
    box = draw.textbbox((0, 0), text, font=font)
    return box


def render_chart(chart: dict, width: int, height: int) -> Image.Image:
    left = chart_points(chart, "spx6900")
    right = chart_points(chart, "sp500")
    if len(left) < 2 or len(right) < 2:
        raise BuildError("comparison chart does not have two complete series")

    values = [v for _d, v in left + right]
    low, high = min(values), max(values)
    pad = (high - low) * 0.08 if high != low else 10.0
    low, high = low - pad, high + pad
    ticks = market.nice_ticks(low, high)
    if ticks:
        low = min(low, ticks[0])
        high = max(high, ticks[-1])

    dpi = 200
    fig_w, fig_h = width / dpi, height / dpi
    fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=dpi)
    fig.patch.set_facecolor("#fff1e5")
    ax.set_facecolor("#fff1e5")
    ax.plot(
        [d for d, _v in right],
        [v for _d, v in right],
        color="#0d7680",
        linewidth=2.6,
        solid_capstyle="round",
        solid_joinstyle="round",
        zorder=2,
    )
    ax.plot(
        [d for d, _v in left],
        [v for _d, v in left],
        color="#33302e",
        linewidth=2.6,
        solid_capstyle="round",
        solid_joinstyle="round",
        zorder=3,
    )
    ax.axhline(100, color="#66605c", linewidth=1.0, linestyle=(0, (4, 3)), zorder=1)
    ax.set_ylim(low, high)
    ax.set_xlim(min(left[0][0], right[0][0]), max(left[-1][0], right[-1][0]))
    ax.set_yticks(ticks)
    ax.set_xticks([left[0][0], left[-1][0]])
    ax.tick_params(axis="both", which="both", length=0, pad=8, colors="#66605c", labelsize=11)
    ax.grid(axis="y", color="#ccc1b7", linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color("#ccc1b7")
        ax.spines[spine].set_linewidth(0.8)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _p: format(v, ",.0f") if abs(v - round(v)) < 1e-6 else format(v, ",.1f")))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%-d %b %Y"))
    # Leave room for tick labels; they stay inside the figure so nothing is cropped.
    fig.subplots_adjust(left=0.08, right=0.995, top=0.98, bottom=0.22)
    fig.canvas.draw()
    labels = ax.get_xticklabels()
    if labels:
        labels[0].set_horizontalalignment("left")
        labels[-1].set_horizontalalignment("right")
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return Image.open(buf).convert("RGBA")


def compose(data: dict) -> Image.Image:
    chart = data.get("chart")
    if not isinstance(chart, dict):
        raise BuildError("comparison is missing a chart")
    year = period_row(data, "1y")

    card = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
    draw = ImageDraw.Draw(card)

    wordmark_font = load_font(FRANK, 40, 500)
    title_font = load_font(NEWS, 48, 500, opsz=54)
    label_font = load_font(SANS, 18, 600)
    figure_font = load_font(NEWS, 52, 500, opsz=56)
    name_font = load_font(SANS, 20, 600)
    foot_font = load_font(SANS, 22, 500)

    wordmark = "FLIP THE STOCK"
    title = "SPX6900 against the S&P 500"
    chart_label = chart.get("label") or "Past 12 months, rebased to 100"

    y = PAD_Y
    draw.text((PAD_X, y), wordmark, font=wordmark_font, fill=INK)
    word_box = text_size(draw, wordmark, wordmark_font)
    y = y + word_box[3] + 8
    rule_y = y
    draw.line((PAD_X, rule_y, WIDTH - PAD_X, rule_y), fill=LINE, width=2)
    y += 18

    draw.text((PAD_X, y), title, font=title_font, fill=INK)
    title_box = text_size(draw, title, title_font)

    # One-year figures sit on the right of the title, still inside the safe margin.
    if year:
        left_ret = year.get("spx6900")
        right_ret = year.get("sp500")
        left_text = format_return_number(left_ret)
        right_text = format_return_number(right_ret)
        arrow_size = 18
        arrow_gap = 10
        col_gap = 40
        left_w = arrow_size + arrow_gap + text_size(draw, left_text, figure_font)[2]
        right_w = arrow_size + arrow_gap + text_size(draw, right_text, figure_font)[2]
        name_h = text_size(draw, "SPX6900", name_font)[3]
        fig_box = text_size(draw, left_text, figure_font)
        fig_h = fig_box[3]
        block_w = max(text_size(draw, "SPX6900", name_font)[2], left_w) + col_gap + max(
            text_size(draw, "S&P 500", name_font)[2], right_w
        )
        block_x = WIDTH - PAD_X - block_w
        title_right = PAD_X + title_box[2]
        if block_x < title_right + 28:
            figures_y = y + title_box[3] + 10
        else:
            figures_y = y - 2
        sub = "1 YEAR"
        rx = block_x + max(text_size(draw, "SPX6900", name_font)[2], left_w) + col_gap
        draw.text((block_x, figures_y), "SPX6900", font=name_font, fill=MUTED)
        draw.text((rx, figures_y), "S&P 500", font=name_font, fill=MUTED)
        fy = figures_y + name_h + 2
        # Mid-line of the figure text, for vertically centred arrows.
        mid_y = fy + (fig_box[1] + fig_box[3]) / 2

        def direction(value):
            if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or value == 0:
                return "flat"
            return "up" if value > 0 else "down"

        draw_arrow(draw, block_x, mid_y, direction(left_ret), return_colour(left_ret), arrow_size)
        draw.text((block_x + arrow_size + arrow_gap, fy), left_text, font=figure_font, fill=return_colour(left_ret))
        draw_arrow(draw, rx, mid_y, direction(right_ret), return_colour(right_ret), arrow_size)
        draw.text((rx + arrow_size + arrow_gap, fy), right_text, font=figure_font, fill=return_colour(right_ret))
        ly = fy + fig_h + 2
        draw.text((block_x, ly), sub, font=label_font, fill=MUTED)
        draw.text((rx, ly), sub, font=label_font, fill=MUTED)
        header_bottom = max(y + title_box[3], ly + text_size(draw, sub, label_font)[3])
    else:
        header_bottom = y + title_box[3]

    # Chart label and legend.
    label_y = header_bottom + 16
    draw.text((PAD_X, label_y), chart_label.upper(), font=label_font, fill=MUTED)
    # Legend at the right of the same row.
    swatch_w, swatch_h = 26, 5
    legend = [("SPX6900", INK, False), ("S&P 500", TEAL, True)]
    legend_x = WIDTH - PAD_X
    # Measure from the right.
    items = []
    for name, colour, _dashed in legend:
        items.append((name, colour, text_size(draw, name, label_font)[2]))
    cursor = legend_x
    # We'll draw after measuring total width.
    total = 0
    for i, (name, _c, w) in enumerate(items):
        total += swatch_w + 8 + w
        if i:
            total += 22
    cursor = WIDTH - PAD_X - total
    legend_text_y = label_y
    for i, (name, colour, w) in enumerate(items):
        sy = legend_text_y + 8
        draw.rectangle((cursor, sy, cursor + swatch_w, sy + swatch_h), fill=colour)
        cursor += swatch_w + 8
        draw.text((cursor, legend_text_y), name, font=label_font, fill=MUTED)
        cursor += w + 22

    chart_top = label_y + text_size(draw, chart_label.upper(), label_font)[3] + 6
    as_of = market.format_as_of_date(data.get("as_of") or "")
    source = sources_line(data)
    footer = "  ".join(part for part in (as_of, source) if part)
    footer_h = text_size(draw, footer or "Ag", foot_font)[3]
    footer_y = HEIGHT - PAD_Y - footer_h + 4
    chart_bottom = footer_y - 16
    chart_h = max(180, chart_bottom - chart_top)
    chart_w = WIDTH - PAD_X * 2

    plot = render_chart(chart, chart_w, chart_h)
    # The matplotlib PNG is at `dpi` and sized to chart_w x chart_h in inches*dpi,
    # but rounding can be off by a pixel. Fit it into the reserved box.
    if plot.size != (chart_w, chart_h):
        plot = plot.resize((chart_w, chart_h), Image.Resampling.LANCZOS)
    card.paste(plot.convert("RGB"), (PAD_X, chart_top))

    if footer:
        draw = ImageDraw.Draw(card)
        draw.text((PAD_X, footer_y), footer, font=foot_font, fill=MUTED)

    return card


def save_jpeg(image: Image.Image, path: Path, limit: int = 200_000) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    quality = 90
    data = b""
    while quality >= 70:
        buf = io.BytesIO()
        image.save(buf, format="JPEG", quality=quality, optimize=True, subsampling=0)
        data = buf.getvalue()
        if len(data) <= limit:
            break
        quality -= 4
    if len(data) > limit:
        buf = io.BytesIO()
        image.save(buf, format="JPEG", quality=76, optimize=True, subsampling=2)
        data = buf.getvalue()
    if len(data) > limit:
        raise BuildError("share card is %s bytes, above the %s-byte cap" % (len(data), limit))
    path.write_bytes(data)


def file_version(path: Path) -> str:
    return hashlib.sha1(path.read_bytes()).hexdigest()[:8]


def stamp_share_tags(page: Path, image_url: str, alt: str) -> bool:
    if not page.exists():
        raise BuildError("missing %s" % page)
    html_text = page.read_text()
    alt_attr = html.escape(alt, quote=True)
    replacements = (
        (r'(<meta property="og:image" content=")[^"]*(")', r"\1%s\2" % image_url),
        (r'(<meta name="twitter:image" content=")[^"]*(")', r"\1%s\2" % image_url),
        (r'(<meta property="og:image:alt" content=")[^"]*(")', r"\1%s\2" % alt_attr),
        (r'(<meta name="twitter:image:alt" content=")[^"]*(")', r"\1%s\2" % alt_attr),
    )
    missing = []
    for pattern, repl in replacements:
        next_text, n = re.subn(pattern, repl, html_text, count=1)
        if n != 1:
            missing.append(pattern)
        html_text = next_text
    if missing:
        raise BuildError("could not stamp share tags on %s" % page.relative_to(ROOT))
    if html_text == page.read_text():
        return False
    page.write_text(html_text)
    return True


def build(comparison_path: Path | None = None, out_path: Path | None = None, page_path: Path | None = None) -> Path:
    comparison_path = comparison_path or COMPARISON
    out_path = out_path or OUT
    page_path = page_path or PAGE
    data = load_json(comparison_path)
    if not period_row(data, "1y") and not data.get("chart"):
        raise BuildError("comparison has no 1-year figures or chart to draw")
    card = compose(data)
    if card.size != (WIDTH, HEIGHT):
        raise BuildError("share card is %sx%s, not %sx%s" % (card.size[0], card.size[1], WIDTH, HEIGHT))
    save_jpeg(card, out_path)
    version = file_version(out_path)
    image_url = "%s/assets/%s?v=%s" % (ORIGIN, out_path.name, version)
    alt = share_alt(data)
    changed = stamp_share_tags(page_path, image_url, alt)
    print(
        "wrote %s (%s bytes)%s"
        % (
            out_path.relative_to(ROOT) if ROOT in out_path.parents or out_path.parent == ROOT else out_path,
            out_path.stat().st_size,
            ", stamped share tags" if changed else ", share tags already current",
        )
    )
    return out_path


def main() -> int:
    build()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except BuildError as e:
        raise SystemExit("build_market_card failed: %s" % e)
