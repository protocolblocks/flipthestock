#!/usr/bin/env python3
"""Build /sources/ ("Sources and method"): every source and method note for the
data pages, in one place.

Run from the repo root:
    python3 _tools/build_sources.py          # rewrite the page block
    python3 _tools/build_sources.py --check  # exit 1 if it is out of date

The wording comes from the same data as the pages it describes:
build_market_data.py (price, holders, holding periods, S&P 500 comparison)
and build_diamond_hands.py (the Diamond Hands Report). Both of those call
build() here at the end of their own runs, so the daily refresh keeps this page
current. The data pages themselves carry no notes, only a link to this page.
Jekyll skips folders starting with "_", so this file is not published.
"""
from __future__ import annotations

import sys
from pathlib import Path

import build_diamond_hands as report
import build_market_data as market

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "sources" / "index.html"
START, END = "<!-- generated:sources -->", "<!-- /generated:sources -->"


def paragraphs(items: list[str]) -> str:
    return "\n".join("          <p>%s</p>" % p for p in items)


def block(anchor: str, heading: str, items: list[str], page_link: str = "") -> str:
    if not items:
        return ""
    link = ""
    if page_link:
        link = '\n          <p class="src-back"><a href="%s">See this on the page</a></p>' % market.esc(page_link)
    return (
        '        <section class="src-block" id="%s" aria-labelledby="%s-heading">\n'
        '          <h3 id="%s-heading">%s</h3>\n%s%s\n        </section>'
        % (anchor, anchor, anchor, market.esc(heading), paragraphs(items), link)
    )


def market_blocks() -> list[tuple[str, str, list[str], str]]:
    snapshot = market.load_json(market.MARKET)
    holders = market.load_json(market.HOLDERS)
    holding = market.load_json(market.HOLDING)
    comparison = market.load_json(market.COMPARISON)
    holders_items = market.holders_method_paragraphs(holders) if holders.get("total") is not None else [
        "The latest saved counts will appear here once they are recorded."
    ]
    return [
        ("market-price", "Price and value", market.snapshot_method_paragraphs(snapshot), "../market-data/#snapshot"),
        ("market-holders", "Holders", holders_items, "../market-data/#holders"),
        ("market-holding", "How long it has been held", market.holding_method_paragraphs(holding), "../market-data/#holding"),
        ("market-comparison", "Against the S&P 500", market.comparison_method_paragraphs(comparison), "../market-data/#comparison"),
    ]


def render_block() -> str:
    out = [
        '      <header class="sec-head">',
        '      <p class="ft-tag">About the data</p>',
        "      <h1>Sources and method</h1>",
        '      <p class="dek">Where each figure on the data pages comes from, and how it is worked out. Every figure on those pages is shown with its date and source; the longer notes are here.</p>',
        "      </header>",
        "",
        '      <nav class="src-toc" aria-label="On this page">',
        "        <ul>",
        '          <li><a href="#market-data">Market Data</a>',
        "            <ul>",
    ]
    mblocks = market_blocks()
    for anchor, heading, items, _ in mblocks:
        if items:
            out.append('              <li><a href="#%s">%s</a></li>' % (anchor, market.esc(heading)))
    out += [
        "            </ul>",
        "          </li>",
        '          <li><a href="#diamond-hands">Diamond Hands Report</a>',
        "            <ul>",
    ]
    sections = report.method_sections()
    for title, _ in sections:
        out.append('              <li><a href="#dh-%s">%s</a></li>' % (slug(title), market.esc(title)))
    out += ["            </ul>", "          </li>", "        </ul>", "      </nav>", ""]

    out += [
        '      <section class="data-block src-section" id="market-data" aria-labelledby="market-data-heading">',
        '        <div class="section-head"><h2 id="market-data-heading">Market Data</h2></div>',
        '        <p class="figure-note src-intro">The page is <a href="../market-data/">Market Data</a>. Figures are refreshed once a day.</p>',
    ]
    out += [block(a, h, i, l) for a, h, i, l in mblocks if i]
    out += ["      </section>", ""]

    out += [
        '      <section class="data-block src-section" id="diamond-hands" aria-labelledby="diamond-hands-heading">',
        '        <div class="section-head"><h2 id="diamond-hands-heading">Diamond Hands Report</h2></div>',
        '        <p class="figure-note src-intro">The page is the <a href="../diamond-hands/">Diamond Hands Report</a>. It is updated monthly.</p>',
    ]
    out += [block("dh-" + slug(t), t, items) for t, items in sections]
    out += [
        "      </section>",
        "",
        '      <p class="figure-note src-foot">This site describes what holders and prices have done. It is not a forecast or financial advice.</p>',
    ]
    return "\n".join(out)


def slug(text: str) -> str:
    return "".join(ch if ch.isalnum() else "-" for ch in text.lower()).strip("-")


def bake(page: str) -> str:
    if START not in page or END not in page:
        raise SystemExit("markers missing in %s" % PAGE)
    pre, rest = page.split(START, 1)
    _, post = rest.split(END, 1)
    return pre + START + "\n" + render_block() + "\n      " + END + post


def build() -> bool:
    page = PAGE.read_text()
    new = bake(page)
    if new != page:
        PAGE.write_text(new)
        print("rewrote", PAGE.relative_to(ROOT))
        return True
    print("sources page unchanged")
    return False


def main(argv: list[str]) -> int:
    if "--check" in argv:
        if bake(PAGE.read_text()) != PAGE.read_text():
            print("sources/index.html is out of date; run _tools/build_sources.py")
            return 1
        print("sources/index.html is up to date")
        return 0
    build()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
