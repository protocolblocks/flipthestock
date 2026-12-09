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
# Address -> (category, reason). Categories: burn, bridge, pool, exchange.
ALWAYS_EXCLUDE = {
    "0x0000000000000000000000000000000000000000": ("burn", "zero address"),
    "0x000000000000000000000000000000000000dead": ("burn", "burn address"),
    ETH.lower(): ("other_excluded", "SPX6900 token contract"),
    "0x3ee18b2214aff97000d974cf647e7c347e8fa585": ("bridge", "Wormhole Token Bridge"),
    "0x3154cf16ccdb4c6d922629664174b904d80f2c35": ("bridge", "Base L1 Standard Bridge"),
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
    "Exchanges, trading pools, bridges and burned tokens are shown separately. "
    "Labels come from Blockscout; pool addresses are also taken from DexScreener. "
    "Solana is omitted because no reliable free source returned a labelled list "
    "of top holders."
)

# Contract names that are types, not useful labels. Prefer explorer name tags.
GENERIC_CONTRACT_NAMES = {
    "erc1967proxy",
    "hotwallet",
    "safeproxy",
    "gnosissafeproxy",
    "proxy",
    "l1chugsplashproxy",
    "tokenbridge",
    "uniswap v2",
    "uniswapv2pair",
    "uniswapv3pool",
    "jamuniswapv2pair",
}

CONCENTRATION_ROWS = [
    {
        "id": "top10",
        "label": "Top 10 wallets",
        "description": "The ten largest wallets, not counting the groups below.",
        "show_count": False,
    },
    {
        "id": "next90",
        "label": "Wallets 11–100",
        "description": "The next 90 largest wallets, not counting the groups below.",
        "show_count": False,
    },
    {
        "id": "other",
        "label": "All other wallets",
        "description": "Every remaining wallet outside the top 100.",
        "show_count": True,
    },
    {
        "id": "exchanges",
        "category": "exchange",
        "label": "Exchanges",
        "description": "Tokens held on exchanges for customers.",
        "show_count": True,
    },
    {
        "id": "pools",
        "category": "pool",
        "label": "Trading pools",
        "description": "Tokens locked in Uniswap and other DEX liquidity pools.",
        "show_count": True,
    },
    {
        "id": "bridged",
        "category": "bridge",
        "label": "Bridged to other chains",
        "description": "Tokens locked in bridges that back SPX6900 on Solana, Base and other chains.",
        "show_count": True,
    },
    {
        "id": "burned",
        "category": "burn",
        "label": "Burned",
        "description": "Tokens sent to a dead address and permanently out of circulation.",
        "show_count": True,
    },
]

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


def previous_chain(existing: dict, chain_id: str) -> tuple[int, str, str] | None:
    """Return the last good holder count for one chain, or None."""
    if not isinstance(existing, dict):
        return None
    chains = existing.get("chains")
    if not isinstance(chains, list):
        return None
    for row in chains:
        if not isinstance(row, dict) or row.get("id") != chain_id:
            continue
        try:
            count = as_int(row.get("holders"))
        except FetchError:
            return None
        source = row.get("source")
        source_url = row.get("source_url")
        if not isinstance(source, str) or not source.strip():
            return None
        if not isinstance(source_url, str) or not source_url.strip():
            return None
        return count, source, source_url
    return None


def first_ok_or_previous(
    name: str, chain_id: str, fetchers, existing: dict
) -> tuple[int, str, str]:
    """Fetch a chain's holder count, or keep the last good value if sources fail."""
    try:
        return first_ok(name, fetchers)
    except FetchError as e:
        prior = previous_chain(existing, chain_id)
        if prior is None:
            raise
        print(
            "%s: keeping last good value %s holders from %s (%s)"
            % (name, prior[0], prior[1], e)
        )
        return prior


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


def classify_holder(
    address: str,
    *,
    name: str = "",
    tags=None,
    extra_exclude=None,
) -> tuple[str | None, str | None]:
    """Return (category, reason), or (None, None) for an ordinary wallet."""
    addr = (address or "").lower()
    if not re.fullmatch(r"0x[0-9a-f]{40}", addr):
        return None, None
    if addr in ALWAYS_EXCLUDE:
        return ALWAYS_EXCLUDE[addr]
    extra = extra_exclude or {}
    if addr in extra:
        value = extra[addr]
        if isinstance(value, tuple) and len(value) == 2:
            return value[0], value[1]
        return "pool", str(value)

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
    # Safes are contracts, but they count as wallets unless also a venue.
    if has_marker(blob, SAFE_MARKERS):
        pass
    if has_marker(blob, BURN_MARKERS):
        return "burn", "burn/dead address"
    if has_marker(blob, BRIDGE_MARKERS):
        return "bridge", "bridge"
    if has_marker(blob, POOL_MARKERS):
        return "pool", "liquidity pool/DEX pair"
    if has_marker(blob, EXCHANGE_MARKERS):
        return "exchange", "exchange wallet"
    return None, None


def exclusion_reason(
    address: str,
    *,
    name: str = "",
    tags=None,
    extra_exclude=None,
) -> str | None:
    """Return a short reason if this wallet should be left out of concentration."""
    _category, reason = classify_holder(
        address, name=name, tags=tags, extra_exclude=extra_exclude
    )
    return reason


def holder_label(name: str, tags) -> str:
    """Prefer an explorer name tag over a generic contract type name."""
    tag_label = ""
    if isinstance(tags, list):
        for tag in tags:
            if isinstance(tag, dict) and tag.get("name") and tag.get("tagType") == "name":
                tag_label = str(tag.get("name"))
                break
        if not tag_label:
            for tag in tags:
                if not isinstance(tag, dict) or not tag.get("name"):
                    continue
                label = str(tag.get("name"))
                if label not in {"note_0", "Null"} and normalise_label([label]) not in GENERIC_CONTRACT_NAMES:
                    tag_label = label
                    break
    if tag_label:
        return tag_label
    if name and normalise_label([name]) not in GENERIC_CONTRACT_NAMES:
        return name
    return name or ""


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
            category, reason = classify_holder(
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
                "category": category,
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
        category = row.get("category")
        reason = row.get("reason")
        if reason is None and category is None:
            category, reason = classify_holder(
                address,
                name=row.get("name") or "",
                tags=row.get("tags"),
                extra_exclude=extra_exclude,
            )
        share = value / total_supply * 100
        entry = {
            "address": address.lower() if isinstance(address, str) else address,
            "category": category,
            "reason": reason,
            "label": holder_label(row.get("name") or "", row.get("tags")),
            "share_pct": round(share, 4),
            "value": value,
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

    category_balances = {"exchange": 0, "pool": 0, "bridge": 0, "burn": 0, "other_excluded": 0}
    category_counts = {"exchange": 0, "pool": 0, "bridge": 0, "burn": 0, "other_excluded": 0}
    for item in excluded:
        cat = item.get("category") if item.get("category") in category_balances else "other_excluded"
        category_counts[cat] += 1
        # Value is reconstructed from share_pct only if raw value is absent.
        raw = item.get("value")
        if isinstance(raw, int) and not isinstance(raw, bool):
            category_balances[cat] += raw
        else:
            category_balances[cat] += int(round((item.get("share_pct") or 0) / 100 * total_supply))

    top10_pct = top10_value / total_supply * 100
    next90_pct = next90_value / total_supply * 100
    other_pct = other_value / total_supply * 100
    exchange_pct = category_balances["exchange"] / total_supply * 100
    pool_pct = category_balances["pool"] / total_supply * 100
    bridge_pct = category_balances["bridge"] / total_supply * 100
    burn_pct = category_balances["burn"] / total_supply * 100
    other_excluded_pct = category_balances["other_excluded"] / total_supply * 100

    pcts = [top10_pct, next90_pct, other_pct, exchange_pct, pool_pct, bridge_pct, burn_pct]
    specs = list(CONCENTRATION_ROWS)
    counts = {
        "top10": 10,
        "next90": 90,
        "other": None,
        "exchanges": category_counts["exchange"],
        "pools": category_counts["pool"],
        "bridged": category_counts["bridge"],
        "burned": category_counts["burn"],
    }
    if other_excluded_pct > 0 or category_counts["other_excluded"]:
        # Keep the 100% identity honest if a non-bucketed contract appears.
        pcts.append(other_excluded_pct)
        specs.append({
            "id": "other_excluded",
            "label": "Other excluded",
            "description": "Addresses set aside that do not fit the groups above.",
            "show_count": True,
        })
        counts["other_excluded"] = category_counts["other_excluded"]

    display = round_shares_to_pct(pcts)

    other_count = None
    classified = len(excluded)
    if isinstance(holder_count, int) and not isinstance(holder_count, bool) and holder_count >= 100 + classified:
        other_count = holder_count - 100 - classified
    counts["other"] = other_count

    unit = 10 ** decimals
    rows = []
    raw_by_id = {
        "top10": top10_pct,
        "next90": next90_pct,
        "other": other_pct,
        "exchanges": exchange_pct,
        "pools": pool_pct,
        "bridged": bridge_pct,
        "burned": burn_pct,
        "other_excluded": other_excluded_pct,
    }
    for spec, shown in zip(specs, display):
        rows.append({
            "id": spec["id"],
            "label": spec["label"],
            "description": spec["description"],
            "pct": round(raw_by_id[spec["id"]], 4),
            "display_pct": shown,
            "count": counts.get(spec["id"]),
        })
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
        "exchange_pct": round(exchange_pct, 4),
        "pool_pct": round(pool_pct, 4),
        "bridge_pct": round(bridge_pct, 4),
        "burn_pct": round(burn_pct, 4),
        "excluded_count": len(excluded),
        "holders_fetched": len(holders),
        "rows": rows,
        "excluded": [{k: v for k, v in item.items() if k != "value"} for item in excluded],
        "note": CONCENTRATION_NOTE,
    }


def concentration_is_complete(conc) -> bool:
    if not isinstance(conc, dict):
        return False
    rows = conc.get("rows")
    if not isinstance(rows, list) or len(rows) < 7:
        return False
    ids = {row.get("id") for row in rows if isinstance(row, dict)}
    needed = {"top10", "next90", "other", "exchanges", "pools", "bridged", "burned"}
    if not needed.issubset(ids):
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
    shown = ", ".join(
        "%s %s%%" % (row["id"], row["display_pct"]) for row in result["rows"]
    )
    print(
        "Ethereum concentration: %s (classified %s of %s holders, fetched %s)"
        % (
            shown,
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


def _history_chains(value) -> dict | None:
    """Per-chain counts stored on a history row, if they are whole numbers."""
    if not isinstance(value, dict) or not value:
        return None
    out = {}
    for key, count in value.items():
        if not isinstance(key, str) or not isinstance(count, int) or isinstance(count, bool) or count < 0:
            return None
        out[key] = count
    return out


def history_for(today: str, total: int, existing: dict, chains: dict | None = None) -> list:
    """Daily totals, plus each chain's count so weekly chain changes can be read."""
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
            entry = {"date": date, "total": value}
            kept = _history_chains(row.get("chains"))
            if kept:
                entry["chains"] = kept
            history.append(entry)
    entry = {"date": today, "total": total}
    today_chains = _history_chains(chains)
    if today_chains:
        entry["chains"] = today_chains
    history.append(entry)
    return history[-365:]


def main() -> int:
    existing = load_existing()
    eth_n, eth_src, eth_url = first_ok_or_previous(
        "Ethereum",
        "ethereum",
        [
            ethplorer,
            blockscout_eth,
            lambda: geckoterminal(
                "eth",
                ETH,
                "https://www.geckoterminal.com/eth/tokens/%s" % ETH.lower(),
            ),
        ],
        existing,
    )
    time.sleep(0.6)
    base_n, base_src, base_url = first_ok_or_previous(
        "Base",
        "base",
        [
            lambda: geckoterminal(
                "base",
                BASE,
                "https://www.geckoterminal.com/base/tokens/%s" % BASE.lower(),
            ),
        ],
        existing,
    )
    time.sleep(0.6)
    sol_n, sol_src, sol_url = first_ok_or_previous(
        "Solana",
        "solana",
        [
            lambda: geckoterminal(
                "solana",
                SOL,
                "https://www.geckoterminal.com/solana/tokens/%s" % SOL,
            ),
        ],
        existing,
    )

    now = datetime.now(TZ)
    total = eth_n + base_n + sol_n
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
        "history": history_for(
            now.date().isoformat(),
            total,
            existing,
            {"ethereum": eth_n, "base": base_n, "solana": sol_n},
        ),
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
