#!/usr/bin/env python3
"""Fetch SPX6900 and S&P 500 daily prices and write data/comparison.json.

Run from the repo root:
    python3 _tools/update_comparison.py

SPX6900 history comes from CoinGecko for the past year (the public
chart ends there) and from DefiLlama for earlier dates, back to the
first day a price is available. The S&P 500 price index comes from
FRED, with Stooq as a fallback. If every fetch fails, the last good
file is left unchanged. Jekyll skips folders starting with "_".
"""
from __future__ import annotations

import json
import math
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "comparison.json"
TZ = ZoneInfo("America/Edmonton")
UA = "FlipTheStock/1.0 (+https://www.flipthestock.com/; market-data snapshot)"

COIN_ID = "spx6900"
CG_PAGE = "https://www.coingecko.com/en/coins/spx6900"
CG_CHART_URL = (
    "https://api.coingecko.com/api/v3/coins/%s/market_chart"
    "?vs_currency=usd&days=365&interval=daily" % COIN_ID
)
LLAMA_PAGE = "https://defillama.com"
LLAMA_COIN = "coingecko:spx6900"
# DexScreener's official Ethereum pair was created on 16 August 2023;
# the first DefiLlama daily price is a few days later.
LLAMA_FROM = 1692154331
FRED_PAGE = "https://fred.stlouisfed.org/series/SP500"
FRED_CSV_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=SP500"
STOOQ_PAGE = "https://stooq.com/q/d/?s=%5Espx"
STOOQ_CSV_URL = "https://stooq.com/q/d/l/?s=%5Espx&i=d"

PERIODS = (
    ("1w", "1 week", 7),
    ("1m", "1 month", 30),
    ("1y", "1 year", 365),
)
CHART_DAYS = 365
CHART_MAX_POINTS = 160


class FetchError(Exception):
    pass


def get_bytes(url: str, accept: str, timeout: int = 45) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": UA,
            "Accept": accept,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            body = res.read()
            if res.status != 200:
                raise FetchError("%s returned HTTP %s" % (url, res.status))
    except urllib.error.HTTPError as e:
        raise FetchError("%s returned HTTP %s" % (url, e.code)) from e
    except urllib.error.URLError as e:
        raise FetchError("%s failed: %s" % (url, e.reason)) from e
    return body


def get_json(url: str, timeout: int = 45):
    body = get_bytes(url, "application/json", timeout=timeout)
    try:
        data = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise FetchError("%s returned invalid JSON" % url) from e
    return data


def get_text(url: str, timeout: int = 45) -> str:
    body = get_bytes(url, "text/csv,text/plain,*/*", timeout=timeout)
    try:
        return body.decode("utf-8")
    except UnicodeDecodeError as e:
        raise FetchError("%s returned invalid text" % url) from e


def as_number(value, name: str):
    if isinstance(value, bool) or value is None:
        raise FetchError("missing %s" % name)
    if isinstance(value, str):
        value = value.replace(",", "").strip()
        if not value or value == ".":
            raise FetchError("empty %s" % name)
    try:
        number = float(value)
    except (TypeError, ValueError) as e:
        raise FetchError("%s is not a number: %r" % (name, value)) from e
    if not math.isfinite(number) or number <= 0:
        raise FetchError("%s must be a positive finite number, got %r" % (name, value))
    return number


def as_date_from_ts(value, unit: str = "s") -> date:
    try:
        ts = float(value)
    except (TypeError, ValueError) as e:
        raise FetchError("invalid timestamp: %r" % (value,)) from e
    if unit == "ms":
        ts = ts / 1000.0
    if ts <= 0 or not math.isfinite(ts):
        raise FetchError("invalid timestamp: %r" % (value,))
    return datetime.fromtimestamp(ts, tz=timezone.utc).date()


def parse_iso_date(value) -> date:
    text = str(value).strip()
    try:
        return date.fromisoformat(text[:10])
    except (TypeError, ValueError) as e:
        raise FetchError("invalid date: %r" % (value,)) from e


def series_from_rows(rows) -> dict[date, float]:
    """Keep the last price recorded on each UTC calendar day."""
    out: dict[date, float] = {}
    for day, price in rows:
        out[day] = price
    if len(out) < 2:
        raise FetchError("series has fewer than two daily prices")
    return dict(sorted(out.items()))


def from_coingecko_chart(data: dict) -> dict[date, float]:
    prices = data.get("prices") if isinstance(data, dict) else None
    if not isinstance(prices, list) or not prices:
        raise FetchError("CoinGecko chart had no prices")
    rows = []
    for item in prices:
        if not isinstance(item, (list, tuple)) or len(item) < 2:
            continue
        try:
            rows.append((as_date_from_ts(item[0], "ms"), as_number(item[1], "price")))
        except FetchError:
            continue
    return series_from_rows(rows)


def from_llama_chart(data: dict) -> dict[date, float]:
    coins = data.get("coins") if isinstance(data, dict) else None
    if not isinstance(coins, dict) or not coins:
        raise FetchError("DefiLlama chart had no coins")
    block = next(iter(coins.values()))
    prices = block.get("prices") if isinstance(block, dict) else None
    if not isinstance(prices, list) or not prices:
        raise FetchError("DefiLlama chart had no prices")
    rows = []
    for item in prices:
        if not isinstance(item, dict):
            continue
        try:
            rows.append(
                (as_date_from_ts(item.get("timestamp"), "s"), as_number(item.get("price"), "price"))
            )
        except FetchError:
            continue
    return series_from_rows(rows)


def from_csv_series(text: str, close_index: int | None = None) -> dict[date, float]:
    rows = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 2:
            continue
        header = parts[0].lower()
        if header in {"date", "observation_date"} or header.startswith("date"):
            # Detect a Close column when the header is present.
            if close_index is None:
                names = [p.lower() for p in parts]
                if "close" in names:
                    close_index = names.index("close")
                elif "sp500" in names:
                    close_index = names.index("sp500")
                else:
                    close_index = 1
            continue
        idx = 1 if close_index is None else close_index
        if idx >= len(parts):
            continue
        try:
            day = parse_iso_date(parts[0])
            price = as_number(parts[idx], "close")
        except FetchError:
            continue
        rows.append((day, price))
    return series_from_rows(rows)


def fetch_coingecko_series() -> dict[date, float]:
    data = get_json(CG_CHART_URL)
    series = from_coingecko_chart(data)
    print("SPX6900: %s daily prices from CoinGecko (%s to %s)" % (
        len(series), min(series).isoformat(), max(series).isoformat()
    ))
    return series


def fetch_llama_window(start: int) -> dict[date, float]:
    url = (
        "https://coins.llama.fi/chart/%s?period=24h&span=500&start=%s"
        % (urllib.parse.quote(LLAMA_COIN, safe=":"), start)
    )
    return from_llama_chart(get_json(url))


def fetch_llama_series() -> dict[date, float]:
    merged: dict[date, float] = {}
    start = LLAMA_FROM
    seen = set()
    today = datetime.now(timezone.utc).date()
    for _ in range(8):
        if start in seen:
            break
        seen.add(start)
        try:
            window = fetch_llama_window(start)
        except FetchError as e:
            if merged:
                break
            raise FetchError("DefiLlama chart failed: %s" % e) from e
        before = len(merged)
        merged.update(window)
        if not window or (len(merged) == before and max(window) <= max(merged)):
            # No new days; stop rather than looping on the same window.
            if max(window) >= today - timedelta(days=2):
                break
        last_day = max(merged)
        if last_day >= today - timedelta(days=2):
            break
        # Advance to the last timestamp in this window so the next
        # request overlaps by a day and then continues forward.
        last_ts = int(datetime(last_day.year, last_day.month, last_day.day, tzinfo=timezone.utc).timestamp())
        start = last_ts
        time.sleep(0.3)
    series = series_from_rows(merged.items())
    print("SPX6900: %s daily prices from DefiLlama (%s to %s)" % (
        len(series), min(series).isoformat(), max(series).isoformat()
    ))
    return series


def merge_series(base: dict[date, float], overlay: dict[date, float]) -> dict[date, float]:
    out = dict(base)
    out.update(overlay)
    return dict(sorted(out.items()))


def fetch_spx6900() -> tuple[dict[date, float], list[dict]]:
    errors = []
    llama: dict[date, float] = {}
    gecko: dict[date, float] = {}
    sources = []
    try:
        llama = fetch_llama_series()
        sources.append({"name": "DefiLlama", "url": LLAMA_PAGE})
    except FetchError as e:
        print("  DefiLlama failed: %s" % e)
        errors.append("DefiLlama: %s" % e)
    time.sleep(0.3)
    try:
        gecko = fetch_coingecko_series()
        sources.append({"name": "CoinGecko", "url": CG_PAGE})
    except FetchError as e:
        print("  CoinGecko chart failed: %s" % e)
        errors.append("CoinGecko: %s" % e)
    if gecko and llama:
        # Prefer CoinGecko on overlapping days so the past year matches
        # the snapshot on this page.
        series = merge_series(llama, gecko)
    elif gecko:
        series = gecko
    elif llama:
        series = llama
    else:
        raise FetchError("SPX6900 history failed (%s)" % "; ".join(errors))
    return series, sources


def fetch_sp500() -> tuple[dict[date, float], dict]:
    errors = []
    attempts = (
        ("FRED", FRED_CSV_URL, FRED_PAGE),
        ("Stooq", STOOQ_CSV_URL, STOOQ_PAGE),
    )
    for name, url, page in attempts:
        try:
            text = get_text(url)
            series = from_csv_series(text)
            print("S&P 500: %s daily closes from %s (%s to %s)" % (
                len(series), name, min(series).isoformat(), max(series).isoformat()
            ))
            return series, {"name": name, "url": page}
        except FetchError as e:
            print("  %s failed: %s" % (name, e))
            errors.append("%s: %s" % (name, e))
            time.sleep(0.4)
    raise FetchError("S&P 500 history failed (%s)" % "; ".join(errors))


def price_on_or_before(series: dict[date, float], day: date):
    if day in series:
        return series[day], day
    earlier = [d for d in series if d <= day]
    if not earlier:
        return None, None
    found = max(earlier)
    return series[found], found


def period_return(series: dict[date, float], start: date, end: date):
    first, first_day = price_on_or_before(series, start)
    last, last_day = price_on_or_before(series, end)
    if first is None or last is None or first_day is None or last_day is None:
        return None
    if last_day <= first_day or first == 0:
        return None
    return {
        "start": first_day.isoformat(),
        "end": last_day.isoformat(),
        "start_price": first,
        "end_price": last,
        "return_pct": (last / first - 1.0) * 100.0,
    }


def common_end(left: dict[date, float], right: dict[date, float]) -> date:
    return min(max(left), max(right))


def compute_periods(
    spx6900: dict[date, float],
    sp500: dict[date, float],
    end: date,
) -> list[dict]:
    rows = []
    for pid, label, days in PERIODS:
        start = end - timedelta(days=days)
        left = period_return(spx6900, start, end)
        right = period_return(sp500, start, end)
        if not left or not right:
            continue
        rows.append({
            "id": pid,
            "label": label,
            "spx6900": left["return_pct"],
            "sp500": right["return_pct"],
            "start": left["start"],
            "end": left["end"],
        })
    # Year to date uses the last close of the previous calendar year.
    ytd_start = date(end.year - 1, 12, 31)
    left = period_return(spx6900, ytd_start, end)
    right = period_return(sp500, ytd_start, end)
    if left and right:
        rows.append({
            "id": "ytd",
            "label": "Year to date",
            "spx6900": left["return_pct"],
            "sp500": right["return_pct"],
            "start": left["start"],
            "end": left["end"],
        })
    origin = min(spx6900)
    left = period_return(spx6900, origin, end)
    right = period_return(sp500, origin, end)
    if left and right:
        rows.append({
            "id": "since",
            "label": "Since %s" % origin.strftime("%-d %b %Y"),
            "spx6900": left["return_pct"],
            "sp500": right["return_pct"],
            "start": left["start"],
            "end": left["end"],
        })
    # Keep a stable display order: 1 week, 1 month, YTD, 1 year, since.
    order = {"1w": 0, "1m": 1, "ytd": 2, "1y": 3, "since": 4}
    rows.sort(key=lambda row: order.get(row["id"], 9))
    return rows


def daterange(start: date, end: date):
    day = start
    while day <= end:
        yield day
        day += timedelta(days=1)


def rebase_line(series: dict[date, float], start: date, end: date) -> list[dict]:
    base, base_day = price_on_or_before(series, start)
    if base is None or base == 0:
        return []
    points = []
    last = None
    cursor = base_day
    for day in daterange(base_day, end):
        if day in series:
            last = series[day]
            cursor = day
        if last is None:
            continue
        if day < start:
            continue
        points.append({
            "date": day.isoformat(),
            "value": last / base * 100.0,
            "observed": day in series,
        })
    if len(points) < 2:
        return []
    # Drop the helper flag from the published payload later; keep it
    # here so the chart can prefer observed S&P closes when downsampling.
    return points


def downsample(points: list[dict], max_points: int = CHART_MAX_POINTS) -> list[dict]:
    if len(points) <= max_points:
        return points
    n = len(points)
    idxs = sorted({round(i * (n - 1) / (max_points - 1)) for i in range(max_points)})
    if idxs[0] != 0:
        idxs.insert(0, 0)
    if idxs[-1] != n - 1:
        idxs.append(n - 1)
    return [points[i] for i in idxs]


def build_chart(spx6900: dict[date, float], sp500: dict[date, float], end: date) -> dict | None:
    start = end - timedelta(days=CHART_DAYS)
    left = rebase_line(spx6900, start, end)
    right = rebase_line(sp500, start, end)
    if not left or not right:
        return None
    # Align on the later of the two rebase starts so both begin at 100
    # on the same date.
    first = max(date.fromisoformat(left[0]["date"]), date.fromisoformat(right[0]["date"]))
    left = [p for p in left if date.fromisoformat(p["date"]) >= first]
    right = [p for p in right if date.fromisoformat(p["date"]) >= first]
    if len(left) < 2 or len(right) < 2:
        return None
    left = downsample(left)
    right = downsample(right)
    return {
        "label": "Past 12 months, rebased to 100",
        "start": left[0]["date"],
        "end": left[-1]["date"],
        "spx6900": [{"date": p["date"], "value": p["value"]} for p in left],
        "sp500": [{"date": p["date"], "value": p["value"]} for p in right],
    }


def payload(
    *,
    fetched_at: datetime,
    end: date,
    origin: date,
    periods: list[dict],
    chart: dict | None,
    spx6900_sources: list[dict],
    sp500_source: dict,
    last_spx6900: date,
    last_sp500: date,
) -> dict:
    out = {
        "updated_at": fetched_at.isoformat(timespec="seconds"),
        "as_of": end.isoformat(),
        "as_of_spx6900": last_spx6900.isoformat(),
        "as_of_sp500": last_sp500.isoformat(),
        "common_start": origin.isoformat(),
        "sources": {
            "spx6900": spx6900_sources,
            "sp500": sp500_source,
        },
        "periods": periods,
    }
    if chart:
        out["chart"] = chart
    return out


def load_existing() -> dict:
    if not OUT.exists():
        return {}
    try:
        data = json.loads(OUT.read_text())
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def write_payload(data: dict) -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, indent=2) + "\n")
    print("wrote %s" % OUT.relative_to(ROOT))


def fetch_comparison(fetched_at: datetime) -> dict:
    spx6900, spx_sources = fetch_spx6900()
    time.sleep(0.3)
    sp500, sp500_source = fetch_sp500()
    end = common_end(spx6900, sp500)
    periods = compute_periods(spx6900, sp500, end)
    if not periods:
        raise FetchError("could not compute any overlapping return periods")
    chart = build_chart(spx6900, sp500, end)
    return payload(
        fetched_at=fetched_at,
        end=end,
        origin=min(spx6900),
        periods=periods,
        chart=chart,
        spx6900_sources=spx_sources,
        sp500_source=sp500_source,
        last_spx6900=max(spx6900),
        last_sp500=max(sp500),
    )


def update() -> dict:
    """Fetch a new comparison, or return the last good one if the fetch fails."""
    existing = load_existing()
    fetched_at = datetime.now(TZ)
    try:
        data = fetch_comparison(fetched_at)
    except FetchError as e:
        if existing.get("periods"):
            print(
                "keeping last good comparison from %s (%s)"
                % (existing.get("as_of") or existing.get("updated_at"), e)
            )
            return existing
        raise
    write_payload(data)
    return data


def main() -> int:
    update()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except FetchError as e:
        raise SystemExit("update_comparison failed: %s" % e)
