#!/usr/bin/env python3
"""Fetch SPX6900 holder counts and refresh the Market Data page.

Run from the repo root:
    python3 _tools/update_holders.py

Writes data/holders.json, then refreshes data/market.json and
data/comparison.json, bakes the figures into market-data/index.html,
and rebuilds the Market Data share card. Jekyll skips folders starting
with "_", so this file is not published.
"""
from __future__ import annotations

import importlib.util
import json
import math
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "holders.json"
TZ = ZoneInfo("America/Edmonton")
UA = "FlipTheStock/1.0 (+https://www.flipthestock.com/; market-data holder counts)"

# Official contracts, copied from the site's Explained page (and spx6900.com).
ETH = "0xE0f63A424a4439cBE457D80E4f4b51aD25b2c56C"
BASE = "0x50dA645f148798F68EF2d7dB7C1CB22A6819bb2C"
SOL = "J3NKxxXZcnNiMjKw9hYb2K4LUxgwB6t1FtPtQVsv3KFr"
BNB = "0x7c6563b36B2144E7F3175c92977b0e19cE4966de"
SUI = "0x0ee60b2540f5373903679500d0f88710cbb106d47c6dae028fb9c4795a835dda::coin::COIN"

NOTE = (
    "This counts wallets with a non-zero balance, including exchange and "
    "contract wallets. Wallets are counted per chain, so someone holding on "
    "more than one chain is counted more than once. The total adds the "
    "Ethereum token to the bridged copies on Base and Solana. Bridged copies "
    "on BNB Chain and Sui are omitted because no reliable free source returned "
    "a current figure."
)

OMITTED = [
    {
        "id": "bnb",
        "name": "BNB Chain",
        "contract": BNB,
        "reason": "No reliable free source returned a current holder count.",
    },
    {
        "id": "sui",
        "name": "Sui",
        "contract": SUI,
        "reason": "No reliable free source returned a current holder count.",
    },
]


# Documented exclusions and label cues for holder concentration.
# Addresses are matched case-insensitively. Label cues are applied to
# Blockscout names, tags and slugs after punctuation is turned into spaces.
ALWAYS_EXCLUDE = {
    "0x0000000000000000000000000000000000000000": "zero address",
    "0x000000000000000000000000000000000000dead": "burn address",
    ETH.lower(): "SPX6900 token contract",
    "0x3ee18b2214aff97000d974cf647e7c347e8fa585": "Wormhole Token Bridge",
    "0x3154cf16ccdb4c6d922629664174b904d80f2c35": "Base L1 Standard Bridge",
}

# Protocol and venue names: substring match on the normalised label text.
BRIDGE_MARKERS = (
    "bridge",
    "wormhole",
    "layerzero",
    "axelar",
)
BURN_MARKERS = (
    "burn",
    "dead",
)
POOL_MARKERS = (
    "liquidity pool",
    "uniswap",
    "sushiswap",
    "pancakeswap",
    "camelot",
    "aerodrome",
    "velodrome",
    "balancer",
    "uniswapv2pair",
    "uniswapv3pool",
)
EXCHANGE_MARKERS = (
    "exchange",
    "binance",
    "coinbase",
    "kraken",
    "bybit",
    "okx",
    "okex",
    "kucoin",
    "gate io",
    "gateio",
    "mexc",
    "bitfinex",
    "bitstamp",
    "bitvavo",
    "bitpanda",
    "crypto com",
    "cryptocom",
    "coinspot",
    "upbit",
    "bithumb",
    "deribit",
    "phemex",
    "lbank",
    "indodax",
    "revolut",
    "falconx",
    "gemini",
    "robinhood",
    "huobi",
    "htx",
    "poloniex",
    "bitget",
    "whitebit",
    "bingx",
    "coincheck",
    "hot wallet",
    "deposit address",
    "cold wallet",
)
# Smart-account wallets are contracts, but they are still holders.
SAFE_MARKERS = (
    "safeproxy",
    "gnosissafeproxy",
    "smart account by safe",
)

CONCENTRATION_NOTE = (
    "Shares are of the 1 billion total supply on Ethereum and add up to 100%. "
    "Excluded addresses are exchange wallets, liquidity pools, bridges and the "
    "burn address. Labels come from Blockscout; pool addresses are also taken "
    "from DexScreener. Solana is omitted because no reliable free source "
    "returned a labelled list of top holders."
)

# Fetch enough holders that, after exclusions, 100 remain. Extra pages
# improve the excluded-address total, so the long tail is cleaner.
CONCENTRATION_TARGET_KEPT = 120
CONCENTRATION_MAX_PAGES = 8

class FetchError(Exception):
    pass


def get_json(url: str, timeout: int = 25) -> dict:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": UA,
            "Accept": "application/json",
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
    try:
        data = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise FetchError("%s returned invalid JSON" % url) from e
    if not isinstance(data, dict):
        raise FetchError("%s returned a non-object JSON payload" % url)
    return data


def as_int(value) -> int:
    if isinstance(value, bool) or value is None:
        raise FetchError("missing holder count")
    if isinstance(value, str):
        value = value.replace(",", "").strip()
        if not value:
            raise FetchError("empty holder count")
    try:
        number = int(value)
    except (TypeError, ValueError) as e:
        raise FetchError("holder count is not an integer: %r" % (value,)) from e
    if number <= 0:
        raise FetchError("holder count must be positive, got %s" % number)
    return number


def ethplorer() -> tuple[int, str, str]:
    url = "https://api.ethplorer.io/getTokenInfo/%s?apiKey=freekey" % ETH
    data = get_json(url)
    return (
        as_int(data.get("holdersCount")),
        "Ethplorer",
        "https://ethplorer.io/address/%s" % ETH.lower(),
    )


def blockscout_eth() -> tuple[int, str, str]:
    url = "https://eth.blockscout.com/api/v2/tokens/%s" % ETH
    data = get_json(url)
    return (
        as_int(data.get("holders_count")),
        "Blockscout",
        "https://eth.blockscout.com/token/%s" % ETH,
    )


def geckoterminal(network: str, address: str, page: str) -> tuple[int, str, str]:
    url = "https://api.geckoterminal.com/api/v2/networks/%s/tokens/%s/info" % (
        network,
        address,
    )
    data = get_json(url)
    holders = (
        data.get("data", {})
        .get("attributes", {})
        .get("holders", {})
        .get("count")
    )
    updated = (
        data.get("data", {})
        .get("attributes", {})
        .get("holders", {})
        .get("last_updated")
    )
    # Reject obviously stale snapshots (older than 3 days) so a frozen
    # figure is not treated as current.
    if updated:
        try:
            ts = datetime.fromisoformat(str(updated).replace("Z", "+00:00"))
            age = datetime.now(tz=ts.tzinfo) - ts
            if age.total_seconds() > 3 * 24 * 3600:
                raise FetchError(
                    "GeckoTerminal %s holder count is stale (%s)" % (network, updated)
                )
        except FetchError:
            raise
        except Exception:
            pass
    return as_int(holders), "GeckoTerminal", page


def first_ok(name: str, fetchers) -> tuple[int, str, str]:
    errors = []
    for fetch in fetchers:
        try:
            result = fetch()
            print("%s: %s holders from %s" % (name, result[0], result[1]))
            return result
        except FetchError as e:
            print("  %s failed: %s" % (name, e))
            errors.append(str(e))
        time.sleep(0.4)
    raise FetchError("%s: all sources failed (%s)" % (name, "; ".join(errors)))


def as_raw_int(value, what: str) -> int:
    if isinstance(value, bool) or value is None:
        raise FetchError("missing %s" % what)
    if isinstance(value, str):
        value = value.replace(",", "").strip()
        if not value:
            raise FetchError("empty %s" % what)
    try:
        number = int(value)
    except (TypeError, ValueError) as e:
        raise FetchError("%s is not an integer: %r" % (what, value)) from e
    if number <= 0:
        raise FetchError("%s must be positive, got %s" % (what, number))
    return number


def normalise_label(parts) -> str:
    text = " ".join(str(p) for p in parts if p)
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def has_marker(text: str, markers) -> bool:
    if not text:
        return False
    padded = " %s " % text
    for marker in markers:
        if " %s " % marker in padded:
            return True
        # DEX names often appear inside contract names such as JamUniswapV2Pair.
        if " " not in marker and marker in text:
            return True
    return False


def exclusion_reason(
    address: str,
    *,
    name: str = "",
    tags=None,
    extra_exclude=None,
) -> str | None:
    """Return a short reason if this wallet should be left out of concentration."""
    addr = (address or "").lower()
    if not re.fullmatch(r"0x[0-9a-f]{40}", addr):
        return None
    if addr in ALWAYS_EXCLUDE:
        return ALWAYS_EXCLUDE[addr]
    extra = extra_exclude or {}
    if addr in extra:
        return extra[addr]

    tag_names = []
    slugs = []
    if isinstance(tags, list):
        for tag in tags:
            if not isinstance(tag, dict):
                continue
            if tag.get("name"):
                tag_names.append(str(tag.get("name")))
            if tag.get("slug"):
                slugs.append(str(tag.get("slug")))
    blob = normalise_label([name] + tag_names + slugs)
    # Safes are contracts, but they count as wallets.
    if has_marker(blob, SAFE_MARKERS):
        # A Safe should still be excluded if it is also a known venue
        # (none of the documented cases), so fall through only for venue tags.
        pass
    if has_marker(blob, BURN_MARKERS):
        return "burn/dead address"
    if has_marker(blob, BRIDGE_MARKERS):
        return "bridge"
    if has_marker(blob, POOL_MARKERS):
        return "liquidity pool/DEX pair"
    if has_marker(blob, EXCHANGE_MARKERS):
        return "exchange wallet"
    return None


def holder_label(name: str, tags) -> str:
    if name:
        return name
    if isinstance(tags, list):
        for tag in tags:
            if isinstance(tag, dict) and tag.get("name") and tag.get("tagType") == "name":
                return str(tag.get("name"))
        for tag in tags:
            if isinstance(tag, dict) and tag.get("name"):
                label = str(tag.get("name"))
                if label not in {"note_0", "Null"}:
                    return label
    return ""


def dex_pool_exclusions(address: str) -> dict[str, str]:
    """Map Ethereum pair addresses for this token to an exclusion reason."""
    url = "https://api.dexscreener.com/latest/dex/tokens/%s" % address
    try:
        data = get_json(url)
    except FetchError as e:
        print("  DexScreener pool list failed: %s" % e)
        return {}
    pairs = data.get("pairs")
    if not isinstance(pairs, list):
        return {}
    found = {}
    for pair in pairs:
        if not isinstance(pair, dict):
            continue
        if str(pair.get("chainId") or "").lower() != "ethereum":
            continue
        raw = str(pair.get("pairAddress") or "").lower()
        if not re.fullmatch(r"0x[0-9a-f]{40}", raw):
            continue
        dex = pair.get("dexId") or "DEX"
        quote = (pair.get("quoteToken") or {}).get("symbol") or "token"
        found[raw] = "liquidity pool/DEX pair (%s SPX/%s)" % (dex, quote)
    print("DexScreener: %s Ethereum pools for exclusion" % len(found))
    return found


def fetch_blockscout_token() -> tuple[int, int, int]:
    url = "https://eth.blockscout.com/api/v2/tokens/%s" % ETH
    data = get_json(url)
    decimals = as_raw_int(data.get("decimals"), "token decimals")
    total = as_raw_int(data.get("total_supply"), "total supply")
    holder_count = as_raw_int(data.get("holders_count"), "holder count")
    return total, decimals, holder_count


def fetch_blockscout_holders(extra_exclude: dict[str, str]) -> list[dict]:
    """Page through Blockscout holders until enough remain after exclusions."""
    holders = []
    kept = 0
    url = "https://eth.blockscout.com/api/v2/tokens/%s/holders" % ETH
    for page in range(CONCENTRATION_MAX_PAGES):
        data = get_json(url)
        items = data.get("items")
        if not isinstance(items, list) or not items:
            break
        for item in items:
            if not isinstance(item, dict):
                continue
            addr_info = item.get("address") if isinstance(item.get("address"), dict) else {}
            address = addr_info.get("hash") or ""
            try:
                value = as_raw_int(item.get("value"), "holder balance")
            except FetchError:
                continue
            tags = addr_info.get("metadata", {}).get("tags") if isinstance(addr_info.get("metadata"), dict) else []
            if not isinstance(tags, list):
                tags = []
            name = addr_info.get("name") or ""
            reason = exclusion_reason(
                address,
                name=name,
                tags=tags,
                extra_exclude=extra_exclude,
            )
            row = {
                "address": address,
                "value": value,
                "name": name,
                "tags": tags,
                "is_contract": bool(addr_info.get("is_contract")),
                "reason": reason,
            }
            holders.append(row)
            if reason is None:
                kept += 1
        print(
            "Blockscout holders page %s: %s fetched, %s kept after exclusions"
            % (page + 1, len(holders), kept)
        )
        nxt = data.get("next_page_params")
        if not isinstance(nxt, dict) or not nxt:
            break
        url = "https://eth.blockscout.com/api/v2/tokens/%s/holders?%s" % (
            ETH,
            urllib.parse.urlencode(nxt),
        )
        time.sleep(0.4)
    if kept < 100:
        raise FetchError(
            "Blockscout returned only %s holders after exclusions, need 100 (fetched %s)"
            % (kept, len(holders))
        )
    return holders


def round_shares_to_pct(shares, digits: int = 1) -> list[float]:
    """Round shares to `digits` decimals so they sum to exactly 100.0.

    Uses the largest-remainder method. `shares` must already sum to 100.
    """
    if len(shares) == 0:
        return []
    factor = 10 ** digits
    target = 100 * factor
    exact = []
    for value in shares:
        if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or value < 0:
            raise FetchError("share is not a usable percentage: %r" % (value,))
        exact.append(value * factor)
    floors = [int(math.floor(value + 1e-12)) for value in exact]
    leftover = target - sum(floors)
    remainders = [value - floor for value, floor in zip(exact, floors)]
    order = sorted(range(len(shares)), key=lambda i: (-remainders[i], i))
    result = floors[:]
    if leftover > 0:
        for i in order[:leftover]:
            result[i] += 1
    elif leftover < 0:
        reduce_order = sorted(range(len(shares)), key=lambda i: (remainders[i], i))
        for i in reduce_order[: -leftover]:
            result[i] -= 1
    return [n / factor for n in result]


def compute_concentration(
    holders: list[dict],
    *,
    total_supply: int,
    decimals: int,
    as_of: str,
    extra_exclude=None,
    holder_count=None,
) -> dict:
    if total_supply <= 0:
        raise FetchError("total supply must be positive")
    kept = []
    excluded = []
    excluded_value = 0
    for row in holders:
        if not isinstance(row, dict):
            continue
        address = row.get("address") or ""
        value = row.get("value")
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            continue
        reason = row.get("reason")
        if reason is None:
            reason = exclusion_reason(
                address,
                name=row.get("name") or "",
                tags=row.get("tags"),
                extra_exclude=extra_exclude,
            )
        share = value / total_supply * 100
        entry = {
            "address": address.lower() if isinstance(address, str) else address,
            "reason": reason,
            "label": holder_label(row.get("name") or "", row.get("tags")),
            "share_pct": round(share, 4),
        }
        if reason:
            excluded.append(entry)
            excluded_value += value
        else:
            kept.append({"address": entry["address"], "value": value, "share_pct": entry["share_pct"]})

    if len(kept) < 100:
        raise FetchError(
            "only %s holders remain after exclusions, need 100" % len(kept)
        )

    top10_value = sum(r["value"] for r in kept[:10])
    next90_value = sum(r["value"] for r in kept[10:100])
    used = top10_value + next90_value + excluded_value
    if used > total_supply:
        raise FetchError("identified balances exceed total supply")
    other_value = total_supply - used

    top10_pct = top10_value / total_supply * 100
    next90_pct = next90_value / total_supply * 100
    other_pct = other_value / total_supply * 100
    excluded_pct = excluded_value / total_supply * 100
    display = round_shares_to_pct([top10_pct, next90_pct, other_pct, excluded_pct])

    other_count = None
    if isinstance(holder_count, int) and not isinstance(holder_count, bool) and holder_count >= 100 + len(excluded):
        other_count = holder_count - 100 - len(excluded)

    unit = 10 ** decimals
    rows = [
        {
            "id": "top10",
            "label": "Top 10 wallets",
            "pct": round(top10_pct, 4),
            "display_pct": display[0],
            "count": 10,
        },
        {
            "id": "next90",
            "label": "Wallets 11–100",
            "pct": round(next90_pct, 4),
            "display_pct": display[1],
            "count": 90,
        },
        {
            "id": "other",
            "label": "All other wallets",
            "pct": round(other_pct, 4),
            "display_pct": display[2],
            "count": other_count,
        },
        {
            "id": "excluded",
            "label": "Excluded addresses",
            "pct": round(excluded_pct, 4),
            "display_pct": display[3],
            "count": len(excluded),
        },
    ]
    return {
        "as_of": as_of,
        "source": "Blockscout",
        "source_url": "https://eth.blockscout.com/token/%s" % ETH,
        "chain": "ethereum",
        "chain_name": "Ethereum",
        "total_supply": total_supply / unit if unit else total_supply,
        "decimals": decimals,
        "holder_count": holder_count if isinstance(holder_count, int) and not isinstance(holder_count, bool) else None,
        "top10_pct": round(top10_pct, 4),
        "next90_pct": round(next90_pct, 4),
        "other_pct": round(other_pct, 4),
        "excluded_pct": round(excluded_pct, 4),
        "excluded_count": len(excluded),
        "holders_fetched": len(holders),
        "rows": rows,
        "excluded": excluded,
        "note": CONCENTRATION_NOTE,
    }


def concentration_is_complete(conc) -> bool:
    if not isinstance(conc, dict):
        return False
    rows = conc.get("rows")
    if not isinstance(rows, list) or len(rows) != 4:
        return False
    for row in rows:
        if not isinstance(row, dict):
            return False
        pct = row.get("display_pct")
        if not isinstance(pct, (int, float)) or isinstance(pct, bool) or not math.isfinite(pct) or pct < 0:
            return False
    return True


def fetch_concentration(as_of: str) -> dict:
    extra = dex_pool_exclusions(ETH)
    time.sleep(0.4)
    total_supply, decimals, holder_count = fetch_blockscout_token()
    time.sleep(0.4)
    holders = fetch_blockscout_holders(extra)
    result = compute_concentration(
        holders,
        total_supply=total_supply,
        decimals=decimals,
        as_of=as_of,
        extra_exclude=extra,
        holder_count=holder_count,
    )
    print(
        "Ethereum concentration: top 10 %s%%, wallets 11-100 %s%%, other %s%%, excluded %s%% (n=%s of %s holders, fetched %s)"
        % (
            result["rows"][0]["display_pct"],
            result["rows"][1]["display_pct"],
            result["rows"][2]["display_pct"],
            result["rows"][3]["display_pct"],
            result["excluded_count"],
            result.get("holder_count"),
            result["holders_fetched"],
        )
    )
    return result


def load_tool(name: str):
    path = Path(__file__).resolve().parent / (name + ".py")
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError("could not load %s" % path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_existing() -> dict:
    if not OUT.exists():
        return {}
    try:
        return json.loads(OUT.read_text())
    except (OSError, json.JSONDecodeError):
        return {}


def history_for(today: str, total: int, existing: dict) -> list:
    history = []
    prev = existing.get("history") if isinstance(existing, dict) else None
    if isinstance(prev, list):
        for row in prev:
            if not isinstance(row, dict):
                continue
            date = row.get("date")
            value = row.get("total")
            if date == today or not isinstance(date, str) or not isinstance(value, int):
                continue
            history.append({"date": date, "total": value})
    history.append({"date": today, "total": total})
    return history[-365:]


def main() -> int:
    eth_n, eth_src, eth_url = first_ok(
        "Ethereum",
        [
            ethplorer,
            blockscout_eth,
            lambda: geckoterminal(
                "eth",
                ETH,
                "https://www.geckoterminal.com/eth/tokens/%s" % ETH.lower(),
            ),
        ],
    )
    time.sleep(0.6)
    base_n, base_src, base_url = first_ok(
        "Base",
        [
            lambda: geckoterminal(
                "base",
                BASE,
                "https://www.geckoterminal.com/base/tokens/%s" % BASE.lower(),
            ),
        ],
    )
    time.sleep(0.6)
    sol_n, sol_src, sol_url = first_ok(
        "Solana",
        [
            lambda: geckoterminal(
                "solana",
                SOL,
                "https://www.geckoterminal.com/solana/tokens/%s" % SOL,
            ),
        ],
    )

    now = datetime.now(TZ)
    total = eth_n + base_n + sol_n
    existing = load_existing()
    payload = {
        "updated_at": now.isoformat(timespec="seconds"),
        "total": total,
        "label": "Wallets holding SPX",
        "note": NOTE,
        "chains": [
            {
                "id": "ethereum",
                "name": "Ethereum",
                "contract": ETH,
                "holders": eth_n,
                "source": eth_src,
                "source_url": eth_url,
            },
            {
                "id": "base",
                "name": "Base",
                "contract": BASE,
                "holders": base_n,
                "source": base_src,
                "source_url": base_url,
            },
            {
                "id": "solana",
                "name": "Solana",
                "contract": SOL,
                "holders": sol_n,
                "source": sol_src,
                "source_url": sol_url,
            },
        ],
        "omitted": OMITTED,
        "history": history_for(now.date().isoformat(), total, existing),
    }
    try:
        payload["concentration"] = fetch_concentration(payload["updated_at"])
    except FetchError as e:
        prior = existing.get("concentration") if isinstance(existing, dict) else None
        if concentration_is_complete(prior):
            print("concentration not refreshed, keeping previous snapshot: %s" % e)
            payload["concentration"] = prior
        else:
            print("concentration omitted: %s" % e)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2) + "\n")
    print("wrote %s (total %s)" % (OUT.relative_to(ROOT), total))

    try:
        load_tool("update_market").update()
    except Exception as e:
        print("market snapshot not refreshed: %s" % e)

    try:
        load_tool("update_comparison").update()
    except Exception as e:
        print("comparison snapshot not refreshed: %s" % e)

    load_tool("build_market_data").build()

    try:
        load_tool("build_market_card").build()
    except Exception as e:
        print("market share card not refreshed: %s" % e)

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except FetchError as e:
        raise SystemExit("update_holders failed: %s" % e)
