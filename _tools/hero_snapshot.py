#!/usr/bin/env python3
"""Copy the homepage Market snapshot figures into library.js (STACKS.heroSnapshot).

Reads data/market.json (price, 24h change, market cap), data/holders.json
(total holders) and data/holding-periods.json (share of SPX6900 supply on
Ethereum unmoved for a year or more: the sum of its bands). stacks.js renders
the block from this copy, both in the browser and when _tools/bake_pages.py
bakes the homepage, so the static HTML and the script always agree.
bake_pages.py calls sync() on every run. Edit the data files, not library.js.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIBRARY = ROOT / "library.js"
START = "  /* heroSnapshot: generated from data/market.json, data/holders.json and data/holding-periods.json by _tools/hero_snapshot.py. Edit the data files, not here. */\n"
END = "  /* /heroSnapshot */\n"
ANCHOR = "  /* /voiceDescriptions */\n"


def snapshot() -> dict:
    market = json.loads((ROOT / "data" / "market.json").read_text())
    holders = json.loads((ROOT / "data" / "holders.json").read_text())
    holding = json.loads((ROOT / "data" / "holding-periods.json").read_text())
    bands = holding.get("bands") or []
    unmoved = round(sum(float(b["pct"]) for b in bands), 1) if bands else None
    source = holding.get("source") or {}
    return {
        "price_usd": market.get("price_usd"),
        "change_24h_pct": market.get("change_24h_pct"),
        "market_cap_usd": market.get("market_cap_usd"),
        "market_as_of": market.get("as_of") or market.get("updated_at"),
        "market_source": market.get("source") or "CoinGecko",
        "holders_total": holders.get("total"),
        "holders_as_of": holders.get("updated_at"),
        "unmoved_1y_pct": unmoved,
        "unmoved_as_of": holding.get("as_of"),
        "unmoved_chain": holding.get("chain") or "Ethereum",
        "unmoved_source": source.get("name") or "",
        "unmoved_via": source.get("via") or "",
    }


def sync(check: bool = False) -> bool:
    """Return True if library.js is (or would be) changed."""
    text = LIBRARY.read_text()
    body = json.dumps(snapshot(), ensure_ascii=False, indent=2).replace("\n", "\n  ")
    block = START + "  heroSnapshot: " + body + ",\n" + END
    if START in text and END in text:
        start = text.index(START)
        end = text.index(END) + len(END)
        new = text[:start] + block + text[end:]
    else:
        if ANCHOR not in text:
            raise SystemExit("hero_snapshot: library.js has no voiceDescriptions end marker")
        new = text.replace(ANCHOR, ANCHOR + block, 1)
    if new == text:
        return False
    if not check:
        LIBRARY.write_text(new)
    return True


if __name__ == "__main__":
    changed = sync(check="--check" in sys.argv)
    print("library.js heroSnapshot %s" % ("out of date" if changed and "--check" in sys.argv else "updated" if changed else "current"))
    raise SystemExit(1 if changed and "--check" in sys.argv else 0)
