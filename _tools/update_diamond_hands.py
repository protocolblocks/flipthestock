#!/usr/bin/env python3
"""Refresh the Bitcoin and Ethereum figures for the Diamond Hands Report.

Run from the repo root (monthly is enough; daily also works):
    python3 _tools/update_diamond_hands.py          # fetch, write data/diamond-hands.json
    python3 _tools/update_diamond_hands.py --dry    # fetch and print only
    python3 _tools/build_diamond_hands.py           # then bake the page

Both series come from CryptoKeyhole's free, keyless API (CC BY 4.0, credit
and link required). Each day's value is final; the newest day can be
"partial", so we use the latest day marked final. SPX6900 is not fetched here:
its figure lives in data/holding-periods.json and is updated by hand.
After a new SPX6900 reading, run this script again so the BTC and ETH
"on the SPX6900 date" check matches the new date. Optional manual fields on the
spx coin in data/diamond-hands.json: year_ago_date and year_ago_pct (a dated
reading from a year earlier) turn its "change in 12 months" cell into a figure.
"""
from __future__ import annotations

import json
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "diamond-hands.json"
HOLDING = ROOT / "data" / "holding-periods.json"
API = "https://cryptokeyhole.com/api/v1/series?metric=%s&interval=24h&start=%d&limit=20000"
UA = "FlipTheStock/1.0 (+https://www.flipthestock.com/; diamond hands report)"
EXPLORE21 = "https://data.explore21.com/v1/metrics/bitcoin-hodl-waves"  # CC BY 4.0
MONTH_BANDS = ("age_lt_1d_pct", "age_1d_1w_pct", "age_1w_1m_pct")
METRICS = {"btc": "ckh.UtxoAgeOver1Y", "eth": "eth.SupplyLastActiveOver1YPercent"}


def fetch_series(metric: str, days: int = 400) -> dict[str, float]:
    start = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp())
    req = urllib.request.Request(API % (metric, start), headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.load(resp)
    out: dict[str, float] = {}
    for p in body.get("points", []):
        if p.get("finality") != "final":
            continue
        day = datetime.fromtimestamp(int(p["t"]), timezone.utc).date().isoformat()
        out[day] = float(p["v"])
    return out


YEAR_BANDS = ("age_1y_2y_pct", "age_2y_3y_pct", "age_3y_5y_pct", "age_5y_7y_pct", "age_7y_10y_pct", "age_gt_10y_pct")


def explore21_rows() -> list[dict]:
    req = urllib.request.Request(EXPLORE21, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)["data"]


def bitcoin_moved_past_month(rows: list[dict]) -> tuple[str, float]:
    """Share of bitcoin that moved in the past month, from Explore21's age bands."""
    last = rows[-1]
    return last["date"], round(sum(last[b] for b in MONTH_BANDS), 1)


def bitcoin_cross_check(rows: list[dict], day: str) -> list[dict]:
    """Explore21's own 1-year-plus figure for the same date, as an independent check."""
    for row in rows:
        if row["date"] == day:
            return [{"name": "Explore21", "url": "https://charts.explore21.com/bitcoin-hodl-waves",
                     "pct": round(sum(row[b] for b in YEAR_BANDS), 1), "date": day}]
    return []


def year_before(day: str) -> str:
    d = datetime.strptime(day, "%Y-%m-%d").date()
    try:
        return d.replace(year=d.year - 1).isoformat()
    except ValueError:  # 29 February
        return d.replace(year=d.year - 1, day=28).isoformat()


def refresh(data: dict) -> dict:
    for coin in data["coins"]:
        metric = METRICS.get(coin["id"])
        if not metric:
            continue
        series = fetch_series(metric)
        if not series:
            raise SystemExit("no final points for %s" % metric)
        latest = max(series)
        ago = year_before(latest)
        if ago not in series:
            raise SystemExit("no value a year before %s for %s" % (latest, metric))
        coin["as_of"] = latest
        coin["unmoved_1y_pct"] = round(series[latest], 3)
        coin["year_ago_date"] = ago
        coin["year_ago_pct"] = round(series[ago], 3)
        # The same measure on the date of the SPX6900 reading, so the report can
        # check that the ranking holds on a like-for-like day.
        spx_date = json.loads(HOLDING.read_text())["as_of"]
        data["on_spx_date"] = spx_date
        coin["on_spx_date_pct"] = round(series[spx_date], 3) if spx_date in series else None
        if coin["id"] == "btc":
            rows = explore21_rows()
            coin["source"]["checks"] = bitcoin_cross_check(rows, latest)
            day, moved = bitcoin_moved_past_month(rows)
            coin["moved_1m_pct"] = moved
            coin["moved_1m_date"] = day
            coin["moved_1m_source"] = {"name": "Explore21", "url": "https://charts.explore21.com/bitcoin-hodl-waves"}
    return data


def main(argv: list[str]) -> int:
    data = json.loads(DATA.read_text())
    data = refresh(data)
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if "--dry" in argv:
        print(text)
    else:
        DATA.write_text(text)
        print("wrote", DATA)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
