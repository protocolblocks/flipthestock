#!/usr/bin/env python3
"""Bake the Diamond Hands Report into diamond-hands/index.html.

Run from the repo root after update_diamond_hands.py (or after editing
data/holding-periods.json):
    python3 _tools/build_diamond_hands.py          # rewrite the page block
    python3 _tools/build_diamond_hands.py --check  # exit 1 if it is out of date

Reads data/diamond-hands.json (Bitcoin, Ethereum) and data/holding-periods.json
(SPX6900, the same snapshot Market Data uses). A figure with no source is
drawn as a labelled "Data to come" placeholder, never as a number.
Jekyll skips folders starting with "_", so this file is not published.
"""
from __future__ import annotations

import html
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "diamond-hands" / "index.html"
DATA = ROOT / "data" / "diamond-hands.json"
HOLDING = ROOT / "data" / "holding-periods.json"
START, END = "<!-- generated:diamond-hands -->", "<!-- /generated:diamond-hands -->"
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def long_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return "%d %s %d" % (d.day, MONTHS[d.month - 1], d.year)


def short_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return "%d %s %d" % (d.day, MONTHS[d.month - 1][:3], d.year)


def pct1(v: float) -> str:
    return "%.1f%%" % v


def link(url: str, label: str) -> str:
    return '<a href="%s" target="_blank" rel="noopener noreferrer">%s</a>' % (esc(url), esc(label))


def load_coins() -> list[dict]:
    """One normalised record per coin. None means no sourced figure."""
    data = json.loads(DATA.read_text())
    holding = json.loads(HOLDING.read_text())
    coins = []
    for c in data["coins"]:
        if c.get("from_holding_periods"):
            total = round(sum(b["pct"] for b in holding["bands"]), 1)
            rec = {
                "id": c["id"], "name": c["name"], "symbol": c["symbol"],
                "as_of": holding["as_of"], "pct": total, "approx": True,
                "change": (None if c.get("year_ago_pct") is None else round(total - c["year_ago_pct"], 1)),
                "year_ago_date": c.get("year_ago_date"),
                "moved": holding["recent"]["pct"], "moved_approx": bool(holding["recent"].get("approx")),
                "source": holding["source"],
            }
        else:
            pct = c.get("unmoved_1y_pct")
            ago = c.get("year_ago_pct")
            rec = {
                "id": c["id"], "name": c["name"], "symbol": c["symbol"],
                "as_of": c["as_of"], "pct": pct, "approx": False,
                "change": None if pct is None or ago is None else round(pct - ago, 1),
                "year_ago_date": c.get("year_ago_date"),
                "moved": c.get("moved_1m_pct"), "moved_approx": False,
                "moved_source": c.get("moved_1m_source"),
                "same_day": c.get("on_spx_date_pct"),
                "source": c["source"],
            }
        coins.append(rec)
    coins.sort(key=lambda r: -(r["pct"] if r["pct"] is not None else -1))
    return coins


def placeholder(tag: str = "Data to come") -> str:
    return '<span class="dh-dash" aria-label="No figure yet">—</span><span class="dh-tag">%s</span>' % esc(tag)


def cell_pct(v, approx=False) -> str:
    if v is None:
        return '<td class="num dh-ph">%s</td>' % placeholder()
    if approx:
        return '<td class="num">About %s<span class="dh-tag">Approx.</span></td>' % esc("%.0f%%" % v)
    return '<td class="num">%s</td>' % esc(pct1(v))


def cell_change(v) -> str:
    if v is None:
        return '<td class="num dh-ph">%s</td>' % placeholder()
    sign = "+" if v >= 0 else "−"
    return '<td class="num">%s%.1f pts</td>' % (sign, abs(v))


def render_table(coins: list[dict]) -> str:
    rows = []
    for i, c in enumerate(coins, 1):
        rows.append(
            '            <tr>\n'
            '              <th scope="row"><span class="dh-rank">%d</span><span class="md-row-name">%s <span class="dh-sym">%s</span></span>'
            '<span class="md-row-desc">As of %s</span></th>\n'
            '              %s\n              %s\n              %s\n            </tr>'
            % (i, esc(c["name"]), esc(c["symbol"]), esc(short_date(c["as_of"])),
               cell_pct(c["pct"], c["approx"]), cell_change(c["change"]),
               cell_pct(c["moved"], c["moved_approx"])))
    return (
        '        <div class="md-table-wrap">\n'
        '          <table class="md-table dh-table">\n'
        '            <caption class="vh">Share of supply unmoved for one year or more, with the change over twelve months and the share that moved in the past month</caption>\n'
        '            <thead>\n              <tr>\n'
        '                <th scope="col">Coin</th>\n'
        '                <th scope="col" class="num">Unmoved 1 year or more</th>\n'
        '                <th scope="col" class="num">Change in 12 months</th>\n'
        '                <th scope="col" class="num">Moved in past month</th>\n'
        '              </tr>\n            </thead>\n'
        '            <tbody>\n' + "\n".join(rows) + '\n            </tbody>\n          </table>\n        </div>')


def render_chart(coins: list[dict]) -> str:
    items, desc = [], []
    for c in coins:
        if c["pct"] is None:
            items.append(
                '              <li>\n                <span class="md-hold-label">%s</span>\n'
                '                <span class="md-hold-track" aria-hidden="true"></span>\n'
                '                <span class="md-hold-value">—</span>\n              </li>' % esc(c["name"]))
            desc.append("%s: no figure yet" % c["name"])
            continue
        value = ("About %.0f%%" % c["pct"]) if c["approx"] else pct1(c["pct"])
        label = c["name"] + (" (approx.)" if c["approx"] else "")
        items.append(
            '              <li>\n                <span class="md-hold-label">%s</span>\n'
            '                <span class="md-hold-track" aria-hidden="true"><span class="md-hold-fill" style="width:%.1f%%"></span></span>\n'
            '                <span class="md-hold-value">%s</span>\n              </li>'
            % (esc(label), c["pct"], esc(value)))
        desc.append("%s: %s" % (c["name"], value.lower().replace("about", "about")))
    return (
        '        <figure class="md-hold-chart dh-chart">\n'
        '          <figcaption class="md-hold-title" id="dh-chart-title">Share of supply unmoved for one year or more</figcaption>\n'
        '          <p class="vh" id="dh-chart-desc">%s.</p>\n'
        '          <ul class="md-hold-bars" role="img" aria-labelledby="dh-chart-title" aria-describedby="dh-chart-desc">\n%s\n          </ul>\n'
        '          <div class="md-hold-axis" aria-hidden="true"><span></span><div class="md-hold-scale"><span>0</span><span>25</span><span>50</span><span>75</span><span>100%%</span></div><span></span></div>\n'
        '        </figure>' % (esc("; ".join(desc)), "\n".join(items)))


def render_shows(coins: list[dict]) -> str:
    by = {c["id"]: c for c in coins}
    btc, eth, spx = by["btc"], by["eth"], by["spx"]
    s1 = ("More than half of each coin's supply has not moved in a year. Bitcoin leads at %s, then Ethereum at %s, "
          "and SPX6900 at about %.0f%%." % (pct1(btc["pct"]), pct1(eth["pct"]), spx["pct"]))
    s2 = ("Bitcoin's and Ethereum's shares are both higher than a year earlier, by %.1f and %.1f points. "
          "The three figures are built in different ways, so small gaps should not be over-read."
          % (btc["change"], eth["change"]))
    return ('        <div class="md-shows" id="dh-shows">\n          <h3>What this shows</h3>\n'
            '          <p>%s %s</p>\n        </div>' % (esc(s1), esc(s2)))


def placeholder_paragraphs(coins: list[dict]) -> list[str]:
    no_change = [c["name"] for c in coins if c["change"] is None]
    no_moved = [c["name"] for c in coins if c["moved"] is None]
    if not no_change and not no_moved:
        return ["Every cell has a sourced figure."]
    out = ["Cells marked “Data to come” have no sourced figure yet and show no number."]
    if no_change:
        out.append("No dated reading from a year earlier is on file for the 12-month change of %s." % ", ".join(no_change))
    if no_moved:
        out.append("No free, consistent source was found for the share that moved in the past month for %s." % ", ".join(no_moved))
    out.append("Figures marked approximate are read from a chart and are not exact.")
    return [" ".join(out)]


def same_day_paragraphs(btc: dict, eth: dict, spx: dict) -> list[str]:
    out = []
    if btc.get("same_day") is not None and eth.get("same_day") is not None:
        same = btc["same_day"] > eth["same_day"] > spx["pct"]
        out.append(
            "The SPX6900 reading is dated %s. On that day Bitcoin was %s and Ethereum %s on the same sources, so the %s."
            % (long_date(spx["as_of"]), pct1(btc["same_day"]), pct1(eth["same_day"]),
               "order is the same" if same else "order differs from the latest figures"))
    out.append("The report describes holder behaviour only. It is not a forecast or financial advice.")
    return out


def method_sections(coins: list[dict] | None = None) -> list[tuple[str, list[str]]]:
    """Sources-and-method wording for the report: (subheading, paragraphs).

    It is shown on /sources/ (built by build_sources.py), not on the report.
    """
    coins = coins or load_coins()
    by = {c["id"]: c for c in coins}
    btc, eth, spx = by["btc"], by["eth"], by["spx"]
    bs, es_, ss = btc["source"], eth["source"], spx["source"]
    chk = "; ".join("%s showed %s on %s" % (link(k["url"], k["name"]), pct1(k["pct"]), short_date(k["date"]))
                    for k in bs.get("checks", []))
    return [
        ("What is measured", [
            "The share of a coin's supply that has not moved for at least one year. "
            "Coins that sit still count; coins sent anywhere, even to another wallet owned by the same person, restart the clock. "
            "A coin that moved is therefore not always a coin that was sold.",
        ]),
        ("Bitcoin", [
            "Figure: %s on %s, from %s (reuse licensed %s). It counts each unspent bitcoin by its own age on a Bitcoin node. "
            "A year earlier, on %s, it was %s.%s"
            % (pct1(btc["pct"]), short_date(btc["as_of"]), link(bs["url"], bs["name"] + ", Bitcoin"), esc(bs["license"]),
               short_date(btc["year_ago_date"]), pct1(btc["pct"] - btc["change"]),
               (" Cross-check: %s." % chk) if chk else ""),
            "The “moved in past month” figure (%s) is the sum of the under-one-day, one-day-to-one-week and one-week-to-one-month age bands from %s."
            % (pct1(btc["moved"]), link(btc["moved_source"]["url"], btc["moved_source"]["name"])),
        ]),
        ("Ethereum", [
            "Figure: %s on %s, from %s (reuse licensed %s). A year earlier, on %s, it was %s."
            % (pct1(eth["pct"]), short_date(eth["as_of"]), link(es_["url"], es_["name"] + ", Ethereum"), esc(es_["license"]),
               short_date(eth["year_ago_date"]), pct1(eth["pct"] - eth["change"])),
            "It follows each address's coins first in, first out, and counts ETH held in ordinary accounts and contracts. "
            "ETH locked in staking (the deposits that help secure the network) is left out, and so is the staking deposit contract. "
            "Coins moved between one owner's addresses count as moved, and a large exchange wallet counts as one holder, so this figure can understate how long individual people have held.",
        ] + (["No free, consistent source was found for the share of ETH that moved in the past month, so that cell is a placeholder."]
             if eth["moved"] is None else [])),
        ("SPX6900", [
            "On Ethereum: about %.0f%% unmoved for a year or more (the 1–2, 2–3 and 3-year-plus bands added up) and about %.0f%% moved in the past month, "
            "both as of %s. They are read from a Glassnode chart posted on X and are approximate. This is the same snapshot used on %s. "
            "Glassnode counts each wallet by the average age of its coins, which is a different method from the two above."
            % (spx["pct"], spx["moved"], short_date(spx["as_of"]), '<a href="../market-data/">Market Data</a>'),
        ]),
        ("Placeholders", placeholder_paragraphs(coins)),
        ("Same-day check", same_day_paragraphs(btc, eth, spx)),
    ]


def render_block() -> str:
    coins = load_coins()
    dates = sorted({c["as_of"] for c in coins})
    return (
        '      <header class="sec-head">\n'
        '      <p class="ft-tag">Markets</p>\n'
        '      <h1>Diamond Hands Report</h1>\n'
        '      <p class="dek">How much of Bitcoin, Ethereum and SPX6900 has stayed put for a year or more: a monthly look at which holders hold tightest.</p>\n'
        '      </header>\n\n'
        '      <p class="dh-preview">Cells marked “Data to come” have no sourced figure yet.</p>\n\n'
        '      <p class="dh-lede">Bitcoin (BTC), launched in 2009, is the oldest and largest cryptocurrency. Ethereum (ETH) is the second largest, and the network that many other tokens run on. Each is compared here with SPX6900 on one simple measure: how much of the supply has sat untouched for at least a year.</p>\n\n'
        '      <section class="data-block" id="ranking" aria-labelledby="ranking-heading">\n'
        '        <div class="section-head"><h2 id="ranking-heading">Ranked by share unmoved for a year or more</h2></div>\n'
        + render_table(coins) + '\n'
        + '        <p class="figure-note dh-asof">Figures are dated per row, from %s to %s. SPX6900’s daily figures are on <a href="../market-data/">Market Data</a>.</p>\n'
        % (esc(short_date(dates[0])), esc(short_date(dates[-1])))
        + render_chart(coins) + '\n'
        + render_shows(coins) + '\n'
        '      <p class="md-sources-link"><a href="../sources/#diamond-hands">Sources and method</a></p>\n'
        '      </section>')


def bake(page: str) -> str:
    if START not in page or END not in page:
        raise SystemExit("markers missing in %s" % PAGE)
    pre, rest = page.split(START, 1)
    _, post = rest.split(END, 1)
    return pre + START + "\n" + render_block() + "\n      " + END + post


def main(argv: list[str]) -> int:
    page = PAGE.read_text()
    new = bake(page)
    if "--check" in argv:
        if new != page:
            print("diamond-hands/index.html is out of date; run _tools/build_diamond_hands.py")
            return 1
        print("diamond-hands/index.html is up to date")
        return 0
    if new != page:
        PAGE.write_text(new)
        print("rewrote", PAGE)
    else:
        print("no change")
    import build_diamond_hands_card
    import build_sources
    build_diamond_hands_card.build()
    build_sources.build()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
