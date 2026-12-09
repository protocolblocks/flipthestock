#!/usr/bin/env python3
"""Bake holder, market and comparison figures into market-data/index.html.

Run from the repo root:
    python3 _tools/build_market_data.py

Reads data/holders.json, data/market.json and data/comparison.json and
replaces the <!-- generated:... --> blocks on the Market Data page.
Called from update_holders.py after a daily refresh. Jekyll skips
folders starting with "_", so this file is not published.
"""
from __future__ import annotations

import html
import json
import math
import re
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "market-data" / "index.html"
HOLDERS = ROOT / "data" / "holders.json"
MARKET = ROOT / "data" / "market.json"
COMPARISON = ROOT / "data" / "comparison.json"
HOLDING = ROOT / "data" / "holding-periods.json"
TZ = ZoneInfo("America/Edmonton")

# Fully diluted value is only shown when it differs from market cap by
# more than this fraction. CoinGecko's FDV often matches market cap
# when circulating supply equals total supply.
FDV_GAP = 0.015


class BuildError(Exception):
    pass


def load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as e:
        raise BuildError("could not read %s: %s" % (path, e)) from e
    return data if isinstance(data, dict) else {}


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def parse_time(value) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=TZ)
    return dt.astimezone(TZ)


def format_as_of(dt: datetime | None, live: bool = False) -> str:
    if not dt:
        return ""
    prefix = "Updated " if live else "As of "
    # Linux %-d / %-I: day and hour without a leading zero, as in holders.js.
    stamp = dt.strftime("%-d %B %Y %-I:%M %p").replace("AM", "am").replace("PM", "pm")
    return prefix + stamp + " MT"


def format_short_date(iso_date: str) -> str:
    try:
        d = datetime.strptime(iso_date, "%Y-%m-%d")
    except (TypeError, ValueError):
        return ""
    return d.strftime("%-d %b %Y")


def format_count(n) -> str:
    if not isinstance(n, (int, float)) or isinstance(n, bool) or not math.isfinite(n) or n < 0:
        return "—"
    return format(int(round(n)), ",")


def format_share(n, total) -> str:
    if (
        not isinstance(n, (int, float))
        or not isinstance(total, (int, float))
        or not math.isfinite(n)
        or not math.isfinite(total)
        or total <= 0
    ):
        return "—"
    return "%.1f%%" % (n / total * 100)


def format_pct(n, digits: int = 1) -> str:
    if not isinstance(n, (int, float)) or isinstance(n, bool) or not math.isfinite(n) or n < 0:
        return "—"
    return ("%." + str(digits) + "f%%") % n


def share_width(n, total) -> float:
    if (
        not isinstance(n, (int, float))
        or not isinstance(total, (int, float))
        or total <= 0
    ):
        return 0.0
    pct = n / total * 100
    if not math.isfinite(pct) or pct < 0:
        return 0.0
    return min(100.0, pct)


def format_price(n) -> str:
    """Match ticker.js: Number(n).toPrecision(4), with a $ prefix."""
    if not isinstance(n, (int, float)) or isinstance(n, bool) or not math.isfinite(n) or n < 0:
        return "—"
    text = format(float(n), ".4g")
    if "e" in text.lower():
        exp = math.floor(math.log10(abs(n))) if n else 0
        decimals = max(0, 3 - exp)
        text = f"{n:.{decimals}f}"
    return "$" + text


def format_change(n) -> str:
    if not isinstance(n, (int, float)) or isinstance(n, bool) or not math.isfinite(n):
        return "—"
    if n > 0:
        arrow = "▲"
    elif n < 0:
        arrow = "▼"
    else:
        arrow = "–"
    return "%s %.1f%%" % (arrow, abs(n))


def format_return(n) -> str:
    """Period returns, with thousands separators for large moves."""
    if not isinstance(n, (int, float)) or isinstance(n, bool) or not math.isfinite(n):
        return "—"
    if n > 0:
        arrow = "▲"
    elif n < 0:
        arrow = "▼"
    else:
        arrow = "–"
    return "%s %s%%" % (arrow, format(abs(n), ",.1f"))


def change_class(n) -> str:
    if not isinstance(n, (int, float)) or isinstance(n, bool) or not math.isfinite(n) or n == 0:
        return "num md-change"
    return "num md-change is-up" if n > 0 else "num md-change is-down"


def _trim(value: float, decimals: int) -> str:
    text = f"{value:.{decimals}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def format_usd_compact(n) -> str:
    if not isinstance(n, (int, float)) or isinstance(n, bool) or not math.isfinite(n) or n < 0:
        return "—"
    if n >= 1_000_000_000:
        return "$" + _trim(n / 1_000_000_000, 2) + "bn"
    if n >= 1_000_000:
        decimals = 1 if n >= 100_000_000 else 2
        return "$" + _trim(n / 1_000_000, decimals) + "m"
    if n >= 1_000:
        return "$" + _trim(n / 1_000, 1) + "k"
    return "$" + _trim(n, 2)


def format_usd_full(n) -> str:
    if not isinstance(n, (int, float)) or isinstance(n, bool) or not math.isfinite(n) or n < 0:
        return ""
    if abs(n - round(n)) < 1e-6:
        return "$" + format(int(round(n)), ",")
    return "$" + format(n, ",.6f").rstrip("0").rstrip(".")


def format_supply(n) -> str:
    if not isinstance(n, (int, float)) or isinstance(n, bool) or not math.isfinite(n) or n <= 0:
        return "—"
    if n >= 1_000_000_000:
        return _trim(n / 1_000_000_000, 2) + "bn"
    if n >= 1_000_000:
        decimals = 0 if n >= 100_000_000 else 1
        return _trim(n / 1_000_000, decimals) + "m"
    return format_count(n)


def format_supply_full(n) -> str:
    if not isinstance(n, (int, float)) or isinstance(n, bool) or not math.isfinite(n) or n <= 0:
        return ""
    return format(int(round(n)), ",")


def fdv_is_meaningful(market_cap, fdv) -> bool:
    if (
        not isinstance(market_cap, (int, float))
        or not isinstance(fdv, (int, float))
        or not math.isfinite(market_cap)
        or not math.isfinite(fdv)
        or market_cap <= 0
        or fdv <= 0
    ):
        return False
    return abs(fdv - market_cap) / market_cap > FDV_GAP


def replace_block(page: str, name: str, inner: str) -> str:
    pattern = re.compile(
        r"([ \t]*)<!-- generated:%s -->.*?<!-- /generated:%s -->" % (re.escape(name), re.escape(name)),
        re.S,
    )
    match = pattern.search(page)
    if not match:
        raise BuildError("missing generated:%s markers in %s" % (name, PAGE.relative_to(ROOT)))
    open_indent = match.group(1)
    close = re.search(r"([ \t]*)<!-- /generated:%s -->" % re.escape(name), match.group(0))
    close_indent = close.group(1) if close else open_indent
    block = "%s<!-- generated:%s -->\n%s\n%s<!-- /generated:%s -->" % (
        open_indent,
        name,
        inner.rstrip(),
        close_indent,
        name,
    )
    return pattern.sub(lambda _m: block, page, count=1)


def render_history(history) -> str:
    points = []
    if isinstance(history, list):
        for row in history:
            if not isinstance(row, dict):
                continue
            date = row.get("date")
            total = row.get("total")
            if isinstance(date, str) and isinstance(total, (int, float)) and not isinstance(total, bool) and math.isfinite(total):
                points.append({"date": date, "total": total})
    if len(points) < 2:
        start = format_short_date(points[0]["date"]) if points else ""
        label = "History starts %s" % start if start else "History will appear as daily counts are recorded."
        return (
            '          <p class="figure-label">Total holders</p>\n'
            '          <div class="md-history-blank" role="img" aria-label="%s">\n'
            '            <span class="md-history-rule"></span>\n'
            '            <span class="md-history-dot"></span>\n'
            "          </div>\n"
            '          <p class="figure-note">%s</p>'
            % (esc(label), esc(label))
        )

    w, h = 360, 130
    pad_l, pad_r, pad_t, pad_b = 4, 10, 14, 28
    totals = [p["total"] for p in points]
    low, high = min(totals), max(totals)
    span = high - low
    if span == 0:
        span = 1 if high == 0 else high * 0.02
    inner_w = w - pad_l - pad_r
    inner_h = h - pad_t - pad_b
    coords = []
    for idx, row in enumerate(points):
        x = pad_l + (inner_w if len(points) == 1 else idx / (len(points) - 1) * inner_w)
        y = pad_t + (1 - (row["total"] - low) / span) * inner_h
        coords.append((x, y, row))
    line = " ".join(
        ("%s%.1f %.1f" % ("M" if i == 0 else "L", x, y))
        for i, (x, y, _row) in enumerate(coords)
    )
    last = coords[-1]
    area = "%s L%.1f %s L%.1f %s Z" % (
        line,
        last[0],
        h - pad_b,
        coords[0][0],
        h - pad_b,
    )
    first_date = format_short_date(points[0]["date"])
    last_date = format_short_date(points[-1]["date"])
    return (
        '          <p class="figure-label">Total holders</p>\n'
        '          <svg class="md-spark" viewBox="0 0 %s %s" width="100%%" height="130" role="img" aria-label="Daily total holders from %s to %s">\n'
        '            <path class="md-spark-area" d="%s"></path>\n'
        '            <path class="md-spark-line" d="%s" fill="none"></path>\n'
        '            <circle class="md-spark-dot" cx="%.1f" cy="%.1f" r="3.5"></circle>\n'
        '            <text class="md-spark-label" x="%s" y="%s">%s</text>\n'
        '            <text class="md-spark-label md-spark-label-end" x="%s" y="%s">%s</text>\n'
        "          </svg>"
        % (
            w,
            h,
            esc(first_date),
            esc(last_date),
            esc(area),
            esc(line),
            last[0],
            last[1],
            pad_l,
            h - 8,
            esc(first_date),
            w - pad_r,
            h - 8,
            esc(last_date),
        )
    )


def source_link(name, url) -> str:
    if not name:
        return ""
    label = esc(name)
    if url:
        return '<a href="%s" target="_blank" rel="noopener noreferrer">%s</a>' % (esc(url), label)
    return label


def render_holders_lead(data: dict) -> str:
    label = data.get("label") or "Wallets holding SPX"
    total = format_count(data.get("total")) if isinstance(data.get("total"), (int, float)) else "—"
    as_of = format_as_of(parse_time(data.get("updated_at")))
    note = (as_of + ".") if as_of else "The latest saved count is shown below."
    return (
        '          <span class="figure-label" id="holders-label">%s</span>\n'
        '          <span class="figure-value" id="holders-total-value">%s</span>\n'
        '          <p class="figure-note" id="holders-total-note">%s</p>'
        % (esc(label), esc(total), esc(note))
    )


def render_holders_chains(data: dict) -> str:
    total = data.get("total")
    rows = []
    for chain in data.get("chains") or []:
        if not isinstance(chain, dict):
            continue
        name = chain.get("name") or chain.get("id") or "Chain"
        count = format_count(chain.get("holders"))
        share = format_share(chain.get("holders"), total)
        width = share_width(chain.get("holders"), total)
        rows.append(
            "            <tr>\n"
            '              <th scope="row">%s</th>\n'
            '              <td class="num">%s</td>\n'
            '              <td class="num">%s</td>\n'
            '              <td class="bar-col">\n'
            '                <span class="md-bar" role="presentation"><span style="width:%.1f%%"></span></span>\n'
            "              </td>\n"
            "            </tr>"
            % (esc(name), esc(count), esc(share), width)
        )
    if not rows:
        return (
            '            <tr>\n'
            '              <th scope="row">Counts are not yet recorded.</th>\n'
            '              <td class="num">—</td>\n'
            '              <td class="num">—</td>\n'
            '              <td class="bar-col"></td>\n'
            "            </tr>"
        )
    return "\n".join(rows)


CONCENTRATION_COUNT_IDS = {"other", "exchanges", "pools", "bridged", "burned", "other_excluded"}
CONCENTRATION_REQUIRED_IDS = {"top10", "next90", "other", "exchanges", "pools", "bridged", "burned"}


def valid_concentration(conc) -> bool:
    if not isinstance(conc, dict):
        return False
    rows = conc.get("rows")
    if not isinstance(rows, list) or len(rows) < 7:
        return False
    ids = set()
    for row in rows:
        if not isinstance(row, dict):
            return False
        pct = row.get("display_pct")
        if not isinstance(pct, (int, float)) or isinstance(pct, bool) or not math.isfinite(pct) or pct < 0:
            return False
        if row.get("id"):
            ids.add(row.get("id"))
    return CONCENTRATION_REQUIRED_IDS.issubset(ids)


def concentration_row_label(row: dict) -> str:
    label = row.get("label") or row.get("id") or "Wallets"
    row_id = row.get("id")
    count = row.get("count")
    if row_id in CONCENTRATION_COUNT_IDS and isinstance(count, int) and not isinstance(count, bool) and count >= 0:
        return "%s (%s)" % (label, format_count(count))
    return label


def render_holders_concentration(data: dict) -> str:
    conc = data.get("concentration") if isinstance(data, dict) else None
    if not valid_concentration(conc):
        return '        <div class="md-concentration" id="holders-concentration" hidden></div>'
    chain = conc.get("chain_name") or "Ethereum"
    label = "Holder concentration (%s)" % chain
    body = []
    for row in conc["rows"]:
        row_id = row.get("id") or ""
        id_attr = ' id="conc-%s"' % esc(row_id) if row_id else ""
        name = concentration_row_label(row)
        desc = row.get("description") or ""
        if desc:
            heading = (
                '                  <th scope="row">\n'
                '                    <span class="md-row-name">%s</span>\n'
                '                    <span class="md-row-desc">%s</span>\n'
                "                  </th>\n"
                % (esc(name), esc(desc))
            )
        else:
            heading = '                  <th scope="row">%s</th>\n' % esc(name)
        body.append(
            "                <tr>\n"
            "%s"
            '                  <td class="num"%s>%s</td>\n'
            "                </tr>"
            % (heading, id_attr, esc(format_pct(row["display_pct"])))
        )
    return (
        '        <div class="md-concentration" id="holders-concentration">\n'
        '          <p class="figure-label" id="concentration-label">%s</p>\n'
        '          <div class="md-table-wrap">\n'
        '            <table class="md-table md-facts">\n'
        "              <tbody>\n"
        "%s\n"
        '                <tr class="md-total">\n'
        '                  <th scope="row">Total</th>\n'
        '                  <td class="num" id="conc-total">100.0%%</td>\n'
        "                </tr>\n"
        "              </tbody>\n"
        "            </table>\n"
        "          </div>\n"
        '          <p class="figure-note">Of the 1 billion total supply on Ethereum.</p>\n'
        "        </div>"
        % (esc(label), "\n".join(body))
    )


def valid_holding(data) -> bool:
    """A holding-periods snapshot needs a date, at least one band and a source."""
    if not isinstance(data, dict):
        return False
    if not parse_iso_date(data.get("as_of")):
        return False
    bands = data.get("bands")
    if not isinstance(bands, list) or not bands:
        return False
    total = 0.0
    for band in bands:
        if not isinstance(band, dict) or not band.get("label"):
            return False
        pct = band.get("pct")
        if not isinstance(pct, (int, float)) or isinstance(pct, bool) or not (0 <= pct <= 100):
            return False
        total += pct
    if total > 100.0001:
        return False
    recent = data.get("recent")
    if recent is not None:
        if not isinstance(recent, dict) or not recent.get("label"):
            return False
        pct = recent.get("pct")
        if not isinstance(pct, (int, float)) or isinstance(pct, bool) or not (0 <= pct <= 100):
            return False
        if total + pct > 100.0001:
            return False
    source = data.get("source")
    if not isinstance(source, dict) or not source.get("name") or not source.get("url"):
        return False
    return True


def parse_iso_date(value):
    try:
        return datetime.strptime(str(value), "%Y-%m-%d")
    except (TypeError, ValueError):
        return None


def format_long_date(iso_date: str) -> str:
    d = parse_iso_date(iso_date)
    return d.strftime("%-d %B %Y") if d else ""


HOLDING_AXIS_MAX = 40


def render_holding(data: dict) -> str:
    if not valid_holding(data):
        return '        <div class="md-hold" id="holding-periods" hidden></div>'
    chain = data.get("chain") or "Ethereum"
    bands = data["bands"]
    recent = data.get("recent")
    total = sum(b["pct"] for b in bands)
    headline = "About %d%%" % int(round(total))
    long_date = format_long_date(data["as_of"])
    short_date = format_short_date(data["as_of"])
    top = max([b["pct"] for b in bands] + ([recent["pct"]] if recent else []))
    axis_max = HOLDING_AXIS_MAX
    while top > axis_max:
        axis_max += 10

    def bar(label: str, pct: float, text: str, css: str = "") -> str:
        width = max(0.0, min(100.0, pct / axis_max * 100.0))
        return (
            '              <li%s>\n'
            '                <span class="md-hold-label">%s</span>\n'
            '                <span class="md-hold-track" aria-hidden="true"><span class="md-hold-fill" style="width:%.1f%%"></span></span>\n'
            '                <span class="md-hold-value">%s</span>\n'
            "              </li>"
        ) % (' class="%s"' % css if css else "", esc(label), width, esc(text))

    rows = [bar(b["label"], b["pct"], format_pct(b["pct"])) for b in bands]
    if recent:
        text = ("About %d%%" % int(round(recent["pct"]))) if recent.get("approx") else format_pct(recent["pct"])
        rows.append(bar(recent["label"], recent["pct"], text, "is-recent"))
    ticks = "".join("<span>%d%s</span>" % (v, "%" if v == axis_max else "") for v in range(0, axis_max + 1, 10))

    parts = ["%s" % ("; ".join("%s: %s" % (b["label"], format_pct(b["pct"])) for b in bands))]
    summary = (
        "Share of SPX6900 on %s by time held, as of %s. %s. About %d%% has not moved in more than a year."
        % (chain, long_date, parts[0], int(round(total)))
    )
    if recent:
        summary += " %s: about %d%%." % (recent["label"], int(round(recent["pct"])))

    source = data["source"]
    via = source.get("via")

    credit = "Source: %s" % source_link(source.get("name"), source.get("url"))
    if via:
        credit = "Source: %s, via %s" % (esc(source.get("name")), '<a href="%s" target="_blank" rel="noopener noreferrer">%s</a>' % (esc(source.get("url")), esc(via)))
    credit += ", chart dated %s. %s only." % (esc(short_date), esc(chain))

    article = data.get("article") if isinstance(data.get("article"), dict) else {}
    story = ""
    if article.get("href") and article.get("title"):
        story = (
            '          <p class="figure-note md-hold-story">Context: <a href="%s">%s</a>.</p>\n'
            % (esc(article["href"]), esc(article["title"]))
        )
    notes = []
    if source.get("kind"):
        notes.append(esc(source["kind"]) + ".")
    if source.get("note"):
        notes.append(esc(source["note"]))
    notes.append(
        "Supply that last moved between one month and one year ago is not broken down in the figures available, so it is not shown."
    )
    method = esc(data.get("measure") or "")
    return (
        '        <div class="md-hold" id="holding-periods">\n'
        '          <p class="figure-label" id="holding-label">%s</p>\n'
        '          <span class="figure-value md-hold-figure" id="holding-headline">%s</span>\n'
        '          <p class="figure-note md-hold-lede" id="holding-lede">of SPX6900 on %s has not moved in more than a year, as of %s.</p>\n'
        '          <figure class="md-hold-chart">\n'
        '            <figcaption class="md-hold-title" id="holding-title">Share of supply on %s, by time held</figcaption>\n'
        '            <p class="vh" id="holding-desc">%s</p>\n'
        '            <ul class="md-hold-bars" role="img" aria-labelledby="holding-title" aria-describedby="holding-desc">\n'
        "%s\n"
        "            </ul>\n"
        '            <div class="md-hold-axis" aria-hidden="true"><span></span><div class="md-hold-scale">%s</div><span></span></div>\n'
        '            <p class="figure-note md-hold-source" id="holding-source">%s</p>\n'
        "          </figure>\n"
        "%s"
        "%s\n"
        '          <div class="md-note" id="holding-method">\n'
        "            <h3>Sources and method</h3>\n"
        "            <p>%s</p>\n"
        "            <p>%s</p>\n"
        "          </div>\n"
        "        </div>"
    ) % (
        esc(data.get("title") or "How long SPX6900 has been held"),
        esc(headline),
        esc(chain),
        esc(long_date),
        esc(chain),
        esc(summary),
        "\n".join(rows),
        ticks,
        credit,
        story,
        shows_html("holding-shows", holding_shows(data), "          "),
        method,
        " ".join(notes),
    )


def render_holders_method(data: dict) -> str:
    parts = ['          <h3>Sources and method</h3>']
    note = data.get("note")
    if note:
        parts.append("          <p>%s</p>" % esc(note))
    sources = []
    for chain in data.get("chains") or []:
        if not isinstance(chain, dict) or not chain.get("source"):
            continue
        label = chain.get("name") or chain.get("id") or "Chain"
        sources.append("%s: %s" % (esc(label), source_link(chain.get("source"), chain.get("source_url"))))
    conc = data.get("concentration") if isinstance(data, dict) else None
    if valid_concentration(conc) and conc.get("source"):
        sources.append(
            "Ethereum concentration: %s"
            % source_link(conc.get("source"), conc.get("source_url"))
        )
    if sources:
        parts.append("          <p>%s.</p>" % ". ".join(sources))
    if valid_concentration(conc) and conc.get("note"):
        parts.append("          <p>%s</p>" % esc(conc.get("note")))
    return "\n".join(parts)


def fact_row(label: str, value: str, *, css: str = "num", title: str = "", row_id: str = "") -> str:
    title_attr = ' title="%s"' % esc(title) if title else ""
    id_attr = ' id="%s"' % esc(row_id) if row_id else ""
    return (
        "            <tr>\n"
        '              <th scope="row">%s</th>\n'
        '              <td class="%s"%s%s>%s</td>\n'
        "            </tr>"
        % (esc(label), esc(css), id_attr, title_attr, value)
    )


def render_market_snapshot(data: dict) -> str:
    if not data.get("price_usd"):
        return (
            '        <p class="figure-note" id="snapshot-asof">'
            "Price and market value will appear here once the first snapshot is recorded.</p>"
        )

    as_of = format_as_of(parse_time(data.get("as_of") or data.get("updated_at")))
    source = source_link(data.get("source"), data.get("source_url"))
    line = as_of + "." if as_of else ""
    if source:
        line = (line + " Source: " + source + ".") if line else ("Source: " + source + ".")

    change = data.get("change_24h_pct")
    if change is not None:
        change_html = (
            '          <p class="md-lead-change %s" id="snap-change">%s</p>\n'
            % (esc(change_class(change)), esc(format_change(change)))
        )
    else:
        change_html = '          <p class="md-lead-change num md-change" id="snap-change" hidden></p>\n'

    price_title = format_usd_full(data.get("price_usd"))
    price_title_attr = ' title="%s"' % esc(price_title) if price_title else ""

    rows = []
    if data.get("market_cap_usd") is not None:
        rows.append(
            fact_row(
                "Market cap",
                esc(format_usd_compact(data.get("market_cap_usd"))),
                title=format_usd_full(data.get("market_cap_usd")),
                row_id="snap-cap",
            )
        )
    if fdv_is_meaningful(data.get("market_cap_usd"), data.get("fdv_usd")):
        rows.append(
            fact_row(
                "Fully diluted value",
                esc(format_usd_compact(data.get("fdv_usd"))),
                title=format_usd_full(data.get("fdv_usd")),
                row_id="snap-fdv",
            )
        )
    if data.get("volume_24h_usd") is not None:
        rows.append(
            fact_row(
                "24-hour volume",
                esc(format_usd_compact(data.get("volume_24h_usd"))),
                title=format_usd_full(data.get("volume_24h_usd")),
                row_id="snap-volume",
            )
        )
    if data.get("circulating_supply") is not None:
        rows.append(
            fact_row(
                "Circulating supply",
                esc(format_supply(data.get("circulating_supply"))),
                title=format_supply_full(data.get("circulating_supply")),
                row_id="snap-circulating",
            )
        )
    if data.get("max_supply") is not None:
        rows.append(
            fact_row(
                "Max supply",
                esc(format_supply(data.get("max_supply"))),
                title=format_supply_full(data.get("max_supply")),
                row_id="snap-max",
            )
        )

    method = []
    method.append(
        "Figures are taken from %s and are not live. They are refreshed once a day, and the time above is when the source last updated them."
        % (source or "the source named above")
    )
    cap = data.get("market_cap_usd")
    fdv = data.get("fdv_usd")
    if (
        data.get("source") == "CoinGecko"
        and cap is not None
        and fdv is not None
        and not fdv_is_meaningful(cap, fdv)
    ):
        method.append(
            "CoinGecko also publishes a fully diluted valuation; it is not shown separately because it matches the market cap, as circulating supply equals total supply."
        )

    return (
        '        <div class="md-lead md-snapshot-lead">\n'
        '          <div class="md-lead-figure">\n'
        '            <span class="figure-label">Price (USD)</span>\n'
        '            <span class="figure-value" id="snap-price"%s>%s</span>\n'
        "%s"
        '            <p class="figure-note" id="snapshot-asof">%s</p>\n'
        "          </div>\n"
        '          <div class="md-table-wrap">\n'
        '            <table class="md-table md-facts">\n'
        '              <tbody id="snapshot-rows">\n'
        "%s\n"
        "              </tbody>\n"
        "            </table>\n"
        "          </div>\n"
        "        </div>\n"
        "%s\n"
        '        <div class="md-note" id="snapshot-method">\n'
        "          <h3>Sources and method</h3>\n"
        "          <p>%s</p>\n"
        "        </div>"
        % (
            price_title_attr,
            esc(format_price(data.get("price_usd"))),
            change_html,
            line,
            "\n".join(rows),
            shows_html("snapshot-shows", price_shows(data), "        "),
            "</p>\n          <p>".join(method),
        )
    )



def format_as_of_date(iso_date: str) -> str:
    try:
        d = datetime.strptime(iso_date, "%Y-%m-%d")
    except (TypeError, ValueError):
        return ""
    return "As of " + d.strftime("%-d %B %Y") + "."


def nice_ticks(low: float, high: float, target: int = 5) -> list:
    if not math.isfinite(low) or not math.isfinite(high):
        return [100.0]
    if high < low:
        low, high = high, low
    if high == low:
        pad = abs(high) * 0.1 if high else 10.0
        low, high = high - pad, high + pad
    span = high - low
    raw = span / max(target - 1, 1)
    if raw <= 0:
        return [low, high]
    mag = 10 ** math.floor(math.log10(raw))
    unit = 10 * mag
    for step in (1, 2, 2.5, 5, 10):
        candidate = step * mag
        if span / candidate <= target + 1:
            unit = candidate
            break
    start = math.floor(low / unit) * unit
    ticks = []
    value = start
    for _ in range(24):
        if value >= low - unit * 1e-6 and value <= high + unit * 1e-6:
            ticks.append(value)
        if value > high + unit * 1e-6:
            break
        value += unit
    if low <= 100 <= high and all(abs(t - 100) > unit * 1e-6 for t in ticks):
        ticks.append(100.0)
        ticks.sort()
    return ticks or [low, high]


def render_comparison_chart(chart: dict) -> str:
    left = chart.get("spx6900") if isinstance(chart, dict) else None
    right = chart.get("sp500") if isinstance(chart, dict) else None
    if not isinstance(left, list) or not isinstance(right, list) or len(left) < 2 or len(right) < 2:
        return ""

    def values(points):
        out = []
        for row in points:
            if not isinstance(row, dict):
                continue
            day = row.get("date")
            value = row.get("value")
            if not isinstance(day, str) or not isinstance(value, (int, float)) or isinstance(value, bool):
                continue
            if not math.isfinite(value):
                continue
            out.append((day, value))
        return out

    left = values(left)
    right = values(right)
    if len(left) < 2 or len(right) < 2:
        return ""

    nums = [v for _d, v in left + right]
    low, high = min(nums), max(nums)
    pad = (high - low) * 0.08 if high != low else (abs(high) * 0.1 if high else 10.0)
    low, high = low - pad, high + pad
    ticks = nice_ticks(low, high)
    if ticks:
        low = min(low, ticks[0])
        high = max(high, ticks[-1])
    span = high - low or 1.0

    w, h = 520, 200
    pad_l, pad_r, pad_t, pad_b = 36, 10, 10, 28
    inner_w = w - pad_l - pad_r
    inner_h = h - pad_t - pad_b

    def x_for(index, count):
        if count <= 1:
            return pad_l
        return pad_l + index / (count - 1) * inner_w

    def y_for(value):
        return pad_t + (1 - (value - low) / span) * inner_h

    def path_for(points):
        parts = []
        for i, (_day, value) in enumerate(points):
            x = x_for(i, len(points))
            y = y_for(value)
            parts.append("%s%.1f %.1f" % ("M" if i == 0 else "L", x, y))
        return " ".join(parts)

    grid = []
    labels = []
    for tick in ticks:
        y = y_for(tick)
        cls = "md-compare-baseline" if abs(tick - 100) < 1e-6 else "md-compare-grid"
        grid.append(
            '            <line class="%s" x1="%s" y1="%.1f" x2="%s" y2="%.1f"></line>'
            % (cls, pad_l, y, w - pad_r, y)
        )
        label = format(tick, ",.0f") if abs(tick - round(tick)) < 1e-6 else format(tick, ",.1f")
        labels.append(
            '            <text class="md-compare-ylabel" x="%s" y="%.1f">%s</text>'
            % (pad_l - 6, y + 3, esc(label))
        )

    start_label = format_short_date(left[0][0] or chart.get("start") or "")
    end_label = format_short_date(left[-1][0] or chart.get("end") or "")
    title = chart.get("label") or "Past 12 months, rebased to 100"
    aria = "%s. SPX6900 and the S&P 500 from %s to %s." % (title, start_label, end_label)

    return (
        '          <p class="figure-label">%s</p>\n'
        '          <ul class="md-compare-legend">\n'
        '            <li><span class="md-compare-swatch" aria-hidden="true"></span>SPX6900</li>\n'
        '            <li><span class="md-compare-swatch is-sp500" aria-hidden="true"></span>S&amp;P 500</li>\n'
        "          </ul>\n"
        '          <svg class="md-compare-svg" viewBox="0 0 %s %s" width="100%%" height="200" role="img" aria-label="%s">\n'
        "%s\n"
        "%s\n"
        '            <path class="md-compare-line is-sp500" d="%s" fill="none"></path>\n'
        '            <path class="md-compare-line" d="%s" fill="none"></path>\n'
        '            <text class="md-spark-label" x="%s" y="%s">%s</text>\n'
        '            <text class="md-spark-label md-spark-label-end" x="%s" y="%s">%s</text>\n'
        "          </svg>"
        % (
            esc(title),
            w,
            h,
            esc(aria),
            "\n".join(grid),
            "\n".join(labels),
            esc(path_for(right)),
            esc(path_for(left)),
            pad_l,
            h - 8,
            esc(start_label),
            w - pad_r,
            h - 8,
            esc(end_label),
        )
    )


def comparison_sources_sentence(data: dict) -> str:
    sources = data.get("sources") if isinstance(data.get("sources"), dict) else {}
    spx = sources.get("spx6900") if isinstance(sources, dict) else None
    sp500 = sources.get("sp500") if isinstance(sources, dict) else None
    names = []
    if isinstance(spx, list):
        gecko = next((s for s in spx if isinstance(s, dict) and s.get("name") == "CoinGecko"), None)
        llama = next((s for s in spx if isinstance(s, dict) and s.get("name") == "DefiLlama"), None)
        if gecko and llama:
            names.append(
                "SPX6900 daily prices for the past year come from %s; earlier prices, used for the comparison since %s, come from %s"
                % (
                    source_link(gecko.get("name"), gecko.get("url")),
                    format_short_date(data.get("common_start") or "") or "the first available date",
                    source_link(llama.get("name"), llama.get("url")),
                )
            )
        elif gecko or llama:
            only = gecko or llama
            names.append(
                "SPX6900 daily prices come from %s"
                % source_link(only.get("name"), only.get("url"))
            )
    if isinstance(sp500, dict) and sp500.get("name"):
        label = source_link(sp500.get("name"), sp500.get("url"))
        if sp500.get("name") == "FRED":
            names.append(
                "S&amp;P 500 daily closes come from the Federal Reserve Bank of St. Louis (%s)"
                % label
            )
        else:
            names.append("S&amp;P 500 daily closes come from %s" % label)
    if not names:
        return "Sources are named above."
    text = ". ".join(names)
    if not text.endswith("."):
        text += "."
    return text


def render_comparison(data: dict) -> str:
    periods = data.get("periods") if isinstance(data, dict) else None
    if not isinstance(periods, list) or not periods:
        return (
            '        <p class="figure-note">Price returns against the S&amp;P 500 will appear here once the first snapshot is recorded.</p>'
        )

    rows = []
    for row in periods:
        if not isinstance(row, dict):
            continue
        label = row.get("label") or row.get("id") or "Period"
        left = row.get("spx6900")
        right = row.get("sp500")
        rows.append(
            "            <tr>\n"
            '              <th scope="row">%s</th>\n'
            '              <td class="%s">%s</td>\n'
            '              <td class="%s">%s</td>\n'
            "            </tr>"
            % (
                esc(label),
                esc(change_class(left)),
                esc(format_return(left)),
                esc(change_class(right)),
                esc(format_return(right)),
            )
        )
    if not rows:
        return (
            '        <p class="figure-note">Price returns against the S&amp;P 500 will appear here once the first snapshot is recorded.</p>'
        )

    as_of = format_as_of_date(data.get("as_of") or "")
    chart = render_comparison_chart(data.get("chart") or {})
    if chart:
        chart_html = '          <div class="md-compare-chart">\n%s\n          </div>\n' % chart
    else:
        chart_html = ""

    method = (
        "Price returns are calculated over the same dates for both series, using the last available close on or before the start of each period and the latest shared close. "
        "The S&amp;P 500 figures are the price index and do not include dividends. "
        "%s "
        "The chart shows the past 12 months with both series rebased to 100 at the start of that window. "
        "Figures are not live and are refreshed once a day."
        % comparison_sources_sentence(data)
    )
    # Collapse any doubled spaces if a source sentence is empty-ish.
    method = " ".join(method.split())

    lead_note = as_of
    if data.get("as_of_sp500") and data.get("as_of") and data.get("as_of_sp500") != data.get("as_of"):
        # Should not happen when as_of is the shared close, but keep a fallback.
        pass

    return (
        '        <div class="md-compare">\n'
        '          <div class="md-table-wrap">\n'
        + (('            <p class="figure-note" id="comparison-asof">%s</p>\n' % esc(as_of)) if as_of else "")
        + '            <table class="md-table md-compare-table">\n'
        "              <thead>\n"
        "                <tr>\n"
        '                  <th scope="col">Period</th>\n'
        '                  <th scope="col" class="num">SPX6900</th>\n'
        '                  <th scope="col" class="num">S&amp;P 500</th>\n'
        "                </tr>\n"
        "              </thead>\n"
        "              <tbody>\n"
        "%s\n"
        "              </tbody>\n"
        "            </table>\n"
        "          </div>\n"
        "%s"
        "        </div>\n"
        "%s\n"
        '        <div class="md-note" id="comparison-method">\n'
        "          <h3>Sources and method</h3>\n"
        "          <p>%s</p>\n"
        "        </div>"
        % (
            "\n".join(rows),
            chart_html,
            shows_html("comparison-shows", comparison_shows(data), "        "),
            method,
        )
    )



# ---------------------------------------------------------------------------
# "What this shows": one or two plain-English sentences under each data block,
# written from the saved figures so they stay correct after every refresh.
# Describe only: no advice, no predictions. market-data/market-data.js has the
# same rules for the blocks it redraws from live figures (price, holders,
# concentration); _tools/test_market_data.py checks the two agree.
# ---------------------------------------------------------------------------

# A 24-hour price move smaller than this (in percentage points) is "little changed".
PRICE_FLAT_PCT = 0.5
# Holder-count changes over the week, as a percentage of the earlier count:
# under FLAT is "little changed", under SLIGHT is "slightly", otherwise plain rose/fell.
HOLDERS_FLAT_PCT = 0.1
HOLDERS_SLIGHT_PCT = 1.0
# A period return smaller than this (in percentage points) is "little changed".
RETURN_FLAT_PCT = 1.0
# Holder comparisons look back about a week: the latest saved day at least this
# many days before the newest one. Outside the range, the sentence names the date.
HOLDERS_LOOKBACK_DAYS = 7
HOLDERS_WEEK_MIN_DAYS = 6
HOLDERS_WEEK_MAX_DAYS = 8


def _num(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _pct_text(value: float) -> str:
    return "%.1f%%" % abs(value)


def join_names(names: list[str]) -> str:
    names = [n for n in names if n]
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]


def shows_html(element_id: str, sentences: list[str], indent: str = "        ") -> str:
    text = " ".join(s.strip() for s in sentences if s and s.strip())
    if not text:
        return '%s<div class="md-shows" id="%s" hidden></div>' % (indent, element_id)
    return (
        '%s<div class="md-shows" id="%s">\n'
        "%s  <h3>What this shows</h3>\n"
        "%s  <p>%s</p>\n"
        "%s</div>"
    ) % (indent, element_id, indent, indent, esc(text), indent)


def price_shows(market: dict) -> list[str]:
    change = market.get("change_24h_pct") if isinstance(market, dict) else None
    if not _num(change):
        return []
    rounded = round(abs(change), 1)
    if rounded < PRICE_FLAT_PCT:
        return ["The price was little changed over the past 24 hours."]
    verb = "rose" if change > 0 else "fell"
    return ["The price %s %.1f%% over the past 24 hours." % (verb, rounded)]


def _history_points(history) -> list[tuple]:
    points = []
    for row in history or []:
        if not isinstance(row, dict) or not _num(row.get("total")):
            continue
        day = parse_iso_date(row.get("date"))
        if not day:
            continue
        chains = row.get("chains") if isinstance(row.get("chains"), dict) else {}
        points.append((day.date(), row["total"], chains))
    points.sort(key=lambda p: p[0])
    return points


def holders_baseline(history):
    """The saved day about a week before the newest one, or None."""
    points = _history_points(history)
    if len(points) < 2:
        return None
    newest = points[-1][0]
    cutoff = newest - timedelta(days=HOLDERS_LOOKBACK_DAYS)
    older = [p for p in points[:-1] if p[0] <= cutoff]
    if older:
        return older[-1]
    return points[0]


def _holder_move(now, before) -> str:
    """'flat', 'up-slight', 'down-slight', 'up' or 'down'."""
    if not _num(now) or not _num(before) or before <= 0:
        return "flat"
    pct = (now - before) / before * 100
    size = abs(pct)
    if size < HOLDERS_FLAT_PCT or now == before:
        return "flat"
    direction = "up" if pct > 0 else "down"
    return direction + ("-slight" if size < HOLDERS_SLIGHT_PCT else "")


def _period_phrase(days: int, start) -> str:
    if HOLDERS_WEEK_MIN_DAYS <= days <= HOLDERS_WEEK_MAX_DAYS:
        return "over the past week"
    return "since %s" % start.strftime("%-d %B")


def holders_shows(data: dict) -> list[str]:
    if not isinstance(data, dict) or not _num(data.get("total")):
        return []
    base = holders_baseline(data.get("history"))
    chains = [c for c in (data.get("chains") or []) if isinstance(c, dict) and _num(c.get("holders"))]
    if base is None:
        if not chains:
            return []
        top = max(chains, key=lambda c: c["holders"])
        return [
            "%s has the largest share of wallets holding SPX6900, at %s."
            % (top.get("name") or top.get("id"), format_share(top["holders"], data["total"]))
        ]
    base_day, base_total, base_chains = base
    newest_day = _history_points(data.get("history"))[-1][0]
    phrase = _period_phrase((newest_day - base_day).days, base_day)
    move = _holder_move(data["total"], base_total)
    if move == "flat":
        first = "Holder numbers were little changed %s." % phrase
    else:
        word = {"up": "rose", "down": "fell", "up-slight": "rose slightly", "down-slight": "fell slightly"}[move]
        first = "Holder numbers %s %s." % (word, phrase)

    groups = {"up": [], "up-slight": [], "down": [], "down-slight": [], "flat": []}
    for chain in chains:
        before = base_chains.get(chain.get("id")) if isinstance(base_chains, dict) else None
        if not _num(before):
            continue
        groups[_holder_move(chain["holders"], before)].append(chain.get("name") or chain.get("id"))
    clauses = []
    for key, verb in (
        ("up", "rose"),
        ("up-slight", "rose slightly"),
        ("down", "fell"),
        ("down-slight", "dipped slightly"),
        ("flat", "were little changed"),
    ):
        names = groups[key]
        if not names:
            continue
        if key == "flat" and len(names) == 1:
            verb = "was little changed"
        clauses.append("%s %s" % (join_names(names), verb))
    if not clauses:
        return [first]
    if len(clauses) == 1:
        second = clauses[0][0].upper() + clauses[0][1:] + "."
    else:
        second = ", ".join(clauses[:-1]) + ", while " + clauses[-1] + "."
    return [first, second]


def _conc_pct(conc: dict, row_id: str):
    for row in conc.get("rows") or []:
        if isinstance(row, dict) and row.get("id") == row_id and _num(row.get("display_pct")):
            return row["display_pct"]
    return None


def concentration_shows(data: dict) -> list[str]:
    conc = data.get("concentration") if isinstance(data, dict) else None
    if not valid_concentration(conc):
        return []
    top10 = _conc_pct(conc, "top10")
    next90 = _conc_pct(conc, "next90")
    if top10 is None or next90 is None:
        return []
    chain = conc.get("chain_name") or "Ethereum"
    combined = round(top10, 1) + round(next90, 1)
    return [
        "The 100 largest wallets hold %.1f%% of the SPX6900 supply on %s, not counting "
        "exchanges, trading pools, bridges and burned tokens." % (combined, chain)
    ]


def holding_shows(data: dict) -> list[str]:
    if not valid_holding(data):
        return []
    chain = data.get("chain") or "Ethereum"
    total = sum(b["pct"] for b in data["bands"])
    sentences = [
        "About %d%% of the SPX6900 supply on %s has stayed in the same wallets for more than a year."
        % (int(round(total)), chain)
    ]
    recent = data.get("recent")
    if recent:
        sentences.append("About %d%% moved in the past month." % int(round(recent["pct"])))
    return sentences


def _return_state(value) -> str | None:
    if not _num(value):
        return None
    if round(abs(value), 1) < RETURN_FLAT_PCT:
        return "flat"
    return "up" if value > 0 else "down"


PAST_VERBS = {"up": "rose", "down": "fell", "flat": "was little changed"}
PERFECT_VERBS = {"up": "has risen", "down": "has fallen", "flat": "is little changed"}


def _pair_clause(a: str, a_state: str, b: str, b_state: str, perfect: bool = False) -> str:
    verb = PERFECT_VERBS if perfect else PAST_VERBS
    if a_state == b_state:
        if a_state == "flat":
            plural = "have been little changed" if perfect else "were little changed"
            return "both %s and %s %s" % (a, b, plural)
        both = {"up": "have risen", "down": "have fallen"}[a_state] if perfect else verb[a_state]
        return "both %s and %s %s" % (a, b, both)
    return "%s %s while %s %s" % (a, verb[a_state], b, verb[b_state])


COMPARISON_LEADS = {
    "1w": "Over the past week",
    "1m": "Over the past month",
    "ytd": "So far this year",
    "1y": "Over the past year",
}


def comparison_shows(data: dict) -> list[str]:
    periods = data.get("periods") if isinstance(data, dict) else None
    if not isinstance(periods, list):
        return []
    by_id = {p.get("id"): p for p in periods if isinstance(p, dict)}
    sentences = []
    year = by_id.get("1y")
    if year:
        a = _return_state(year.get("spx6900"))
        b = _return_state(year.get("sp500"))
        if a and b:
            sentences.append("Over the past year, %s." % _pair_clause("SPX6900", a, "the S&P 500", b))
    since = by_id.get("since")
    if since:
        a = _return_state(since.get("spx6900"))
        b = _return_state(since.get("sp500"))
        if a and b:
            label = since.get("label") or "Since the start"
            lead = label.replace("Aug", "August")
            sentences.append("%s, %s." % (lead, _pair_clause("SPX6900", a, "the S&P 500", b, perfect=True)))
    return sentences[:2]

def build() -> None:
    if not PAGE.exists():
        raise BuildError("missing %s" % PAGE)
    page = PAGE.read_text()
    holders = load_json(HOLDERS)
    market = load_json(MARKET)
    comparison = load_json(COMPARISON)
    holding = load_json(HOLDING)

    if holders.get("total") is None:
        lead = (
            '          <span class="figure-label" id="holders-label">Wallets holding SPX</span>\n'
            '          <span class="figure-value" id="holders-total-value">—</span>\n'
            '          <p class="figure-note" id="holders-total-note">The holder count has not been recorded yet.</p>'
        )
        history = render_history([])
        chains = render_holders_chains({})
        concentration = render_holders_concentration({})
        method = '          <h3>Sources and method</h3>\n          <p>The latest saved counts will appear here once they are recorded.</p>'
    else:
        lead = render_holders_lead(holders)
        history = render_history(holders.get("history"))
        chains = render_holders_chains(holders)
        concentration = render_holders_concentration(holders)
        method = render_holders_method(holders)

    page = replace_block(page, "holders-lead", lead)
    page = replace_block(page, "holders-history", history)
    page = replace_block(page, "holders-chains", chains)
    page = replace_block(page, "holders-concentration", concentration)
    page = replace_block(page, "holders-method", method)
    page = replace_block(page, "holders-shows", shows_html("holders-shows", holders_shows(holders)))
    page = replace_block(
        page, "concentration-shows", shows_html("concentration-shows", concentration_shows(holders))
    )
    page = replace_block(page, "market-snapshot", render_market_snapshot(market))
    page = replace_block(page, "comparison", render_comparison(comparison))
    page = replace_block(page, "holding-periods", render_holding(holding))
    PAGE.write_text(page)
    print("baked figures into %s" % PAGE.relative_to(ROOT))


def main() -> int:
    build()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except BuildError as e:
        raise SystemExit("build_market_data failed: %s" % e)
