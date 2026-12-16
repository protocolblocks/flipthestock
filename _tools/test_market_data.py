#!/usr/bin/env python3
"""Checks for market-data formatters and HTML baking."""
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import build_market_card as card
import build_market_data as build
import update_comparison as comparison
import update_holders as holders
import update_market as market


class FormatTests(unittest.TestCase):
    def test_price(self):
        self.assertEqual(build.format_price(0.278835), "$0.2788")
        self.assertEqual(build.format_price(1.2346), "$1.235")
        self.assertEqual(build.format_price(-1), "—")

    def test_change(self):
        self.assertEqual(build.format_change(8.67325), "▲ 8.7%")
        self.assertEqual(build.format_change(-3.04), "▼ 3.0%")
        self.assertEqual(build.format_change(0), "– 0.0%")
        self.assertEqual(build.change_class(8.6), "num md-change is-up")
        self.assertEqual(build.change_class(-3), "num md-change is-down")
        self.assertEqual(build.change_class(0), "num md-change")

    def test_compact_and_supply(self):
        self.assertEqual(build.format_usd_compact(259591400), "$259.6m")
        self.assertEqual(build.format_usd_compact(5136224), "$5.14m")
        self.assertEqual(build.format_usd_compact(1_000_000_000), "$1bn")
        self.assertEqual(build.format_usd_full(259591400), "$259,591,400")
        self.assertEqual(build.format_supply(930987178.0065634), "931m")
        self.assertEqual(build.format_supply(1_000_000_000), "1bn")
        self.assertEqual(build.format_supply_full(930987178.0065634), "930,987,178")

    def test_fdv_meaningful(self):
        self.assertFalse(build.fdv_is_meaningful(259591400, 259591400))
        self.assertFalse(build.fdv_is_meaningful(259591400, 260000000))
        self.assertTrue(build.fdv_is_meaningful(259591400, 278835000))

    def test_as_of(self):
        dt = datetime(2026, 11, 26, 6, 50, 53, tzinfo=ZoneInfo("America/Edmonton"))
        self.assertEqual(build.format_as_of(dt), "As of 26 November 2026 6:50 am MT")
        self.assertEqual(build.format_as_of(dt, live=True), "Updated 26 November 2026 6:50 am MT")
        self.assertEqual(build.format_short_date("2026-11-25"), "25 Nov 2026")

    def test_pct(self):
        self.assertEqual(build.format_pct(12.6612), "12.7%")
        self.assertEqual(build.format_pct(40.01), "40.0%")
        self.assertEqual(build.format_pct(-1), "—")
        self.assertEqual(build.format_pct(None), "—")


class ParseTests(unittest.TestCase):
    def test_coingecko_coins(self):
        fetched = datetime(2026, 11, 26, 7, 50, tzinfo=ZoneInfo("America/Edmonton"))
        data = {
            "last_updated": "2026-11-26T13:50:53.000Z",
            "market_data": {
                "current_price": {"usd": 0.278835},
                "price_change_percentage_24h": 8.67325,
                "market_cap": {"usd": 259591400},
                "fully_diluted_valuation": {"usd": 259591400},
                "total_volume": {"usd": 5136224},
                "circulating_supply": 930987178.0065634,
                "total_supply": 930987178.0065634,
                "max_supply": 1000000000.0,
                "last_updated": "2026-11-26T13:50:53.000Z",
            },
        }
        snap = market.from_coingecko_coins(data, fetched)
        self.assertEqual(snap["source"], "CoinGecko")
        self.assertEqual(snap["price_usd"], 0.278835)
        self.assertEqual(snap["market_cap_usd"], 259591400)
        self.assertTrue(snap["as_of"].startswith("2026-11-26T13:50:53"))

    def test_dex_ignores_other_tokens(self):
        fetched = datetime(2026, 11, 26, 7, 50, tzinfo=ZoneInfo("America/Edmonton"))
        data = {
            "pairs": [
                {
                    "baseToken": {"address": "0x72e4f9F808C49A2a61dE9C5896298920Dc4EEEa9"},
                    "priceUsd": "9.99",
                    "liquidity": {"usd": 999999999},
                    "marketCap": 1,
                },
                {
                    "baseToken": {"address": "0xE0f63A424a4439cBE457D80E4f4b51aD25b2c56C"},
                    "priceUsd": "0.2780",
                    "priceChange": {"h24": 9.07},
                    "liquidity": {"usd": 8000000},
                    "marketCap": 258906319,
                    "fdv": 258906319,
                    "volume": {"h24": 570995},
                },
            ]
        }
        snap = market.from_dexscreener(data, fetched)
        self.assertEqual(snap["source"], "DexScreener")
        self.assertEqual(snap["price_usd"], 0.2780)
        self.assertEqual(snap["market_cap_usd"], 258906319)
        self.assertNotIn("volume_24h_usd", snap)


class BakeTests(unittest.TestCase):
    def test_replace_and_render(self):
        holders = {
            "updated_at": "2026-11-26T04:59:55-06:00",
            "total": 242635,
            "label": "Wallets holding SPX",
            "note": "A short method note.",
            "chains": [
                {
                    "id": "ethereum",
                    "name": "Ethereum",
                    "holders": 49756,
                    "source": "Ethplorer",
                    "source_url": "https://ethplorer.io/example",
                },
                {"id": "base", "name": "Base", "holders": 113824, "source": "GeckoTerminal"},
                {"id": "solana", "name": "Solana", "holders": 79055, "source": "GeckoTerminal"},
            ],
            "history": [
                {"date": "2026-11-25", "total": 242667},
                {"date": "2026-11-26", "total": 242635},
            ],
        }
        market_data = {
            "updated_at": "2026-11-26T07:50:00-07:00",
            "as_of": "2026-11-26T13:50:53+00:00",
            "source": "CoinGecko",
            "source_url": "https://www.coingecko.com/en/coins/spx6900",
            "price_usd": 0.278835,
            "change_24h_pct": 8.67325,
            "market_cap_usd": 259591400,
            "fdv_usd": 259591400,
            "volume_24h_usd": 5136224,
            "circulating_supply": 930987178.0065634,
            "total_supply": 930987178.0065634,
            "max_supply": 1000000000.0,
        }
        lead = build.render_holders_lead(holders)
        self.assertIn("242,635", lead)
        self.assertIn("As of 26 November 2026 4:59 am MT.", lead)
        self.assertNotIn("Loading", lead)
        chains = build.render_holders_chains(holders)
        self.assertIn("Ethereum", chains)
        self.assertIn("49,756", chains)
        self.assertIn("46.9%", chains)  # 113824/242635
        history = build.render_history(holders["history"])
        self.assertIn("md-spark", history)
        self.assertIn("25 Nov 2026", history)
        snap = build.render_market_snapshot(market_data)
        self.assertIn('id="snap-price"', snap)
        self.assertIn("figure-value", snap)
        self.assertIn("$0.2788", snap)
        self.assertIn("md-lead-change", snap)
        self.assertIn("num md-change is-up", snap)
        self.assertIn("▲ 8.7%", snap)
        self.assertNotIn("24-hour change", snap)
        self.assertIn("$259.6m", snap)
        self.assertIn("$5.14m", snap)
        self.assertIn("931m", snap)
        self.assertIn("1bn", snap)
        self.assertNotIn("Fully diluted value", snap)
        self.assertIn("CoinGecko", snap)
        self.assertIn("As of 26 November 2026 7:50 am MT", snap)
        self.assertNotIn("md-note", snap)
        self.assertNotIn("Sources and method", snap)
        self.assertNotIn("matches the market cap", snap)
        self.assertIn("matches the market cap", " ".join(build.snapshot_method_paragraphs(market_data)))
        self.assertLess(snap.find("snap-price"), snap.find("snap-cap"))

    def test_return(self):
        self.assertEqual(build.format_return(8.67325), "▲ 8.7%")
        self.assertEqual(build.format_return(-61.105), "▼ 61.1%")
        self.assertEqual(build.format_return(7282.41), "▲ 7,282.4%")
        self.assertEqual(build.format_return(0), "– 0.0%")
        self.assertEqual(build.format_return(None), "—")


class ConcentrationTests(unittest.TestCase):
    def test_excludes_documented_and_labelled_venues(self):
        self.assertEqual(
            holders.exclusion_reason("0x000000000000000000000000000000000000dEaD"),
            "burn address",
        )
        self.assertEqual(
            holders.exclusion_reason("0x3ee18B2214AFF97000D974cf647E7C347E8fa585"),
            "Wormhole Token Bridge",
        )
        self.assertEqual(
            holders.exclusion_reason("0xE0f63A424a4439cBE457D80E4f4b51aD25b2c56C"),
            "SPX6900 token contract",
        )
        self.assertEqual(
            holders.exclusion_reason(
                "0x7DAFbA1d69F6C01AE7567Ffd7b046Ca03B706f83",
                tags=[{"name": "Kraken 245", "slug": "kraken-245"}, {"name": "Exchange", "slug": "exchange"}],
            ),
            "exchange wallet",
        )
        self.assertEqual(
            holders.exclusion_reason(
                "0x52c77b0CB827aFbAD022E6d6CAF2C44452eDbc39",
                name="Uniswap V2",
                tags=[{"name": "Liquidity Pool", "slug": "liquidity-pool"}, {"name": "UniswapV2Pair"}],
            ),
            "liquidity pool/DEX pair",
        )
        self.assertEqual(
            holders.exclusion_reason(
                "0x7C706586679Af2BA6D1A9fC2DA9C6aF59883fdD3",
                name="UniswapV3Pool",
            ),
            "liquidity pool/DEX pair",
        )
        self.assertEqual(
            holders.exclusion_reason(
                "0xaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
                extra_exclude={"0xaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa": "liquidity pool/DEX pair (uniswap SPX/WETH)"},
            ),
            "liquidity pool/DEX pair (uniswap SPX/WETH)",
        )

    def test_keeps_ordinary_wallets_and_safes(self):
        self.assertIsNone(
            holders.exclusion_reason(
                "0xaf06FF6243d166D20438d31B294b421c19994899",
                name="",
                tags=[],
            )
        )
        self.assertIsNone(
            holders.exclusion_reason(
                "0x5e4f52F5F4eeDeCD5596CA4d487A878A818D61FD",
                name="SafeProxy",
                tags=[{"name": "Smart Account by Safe", "slug": "smart-account-by-safe"}],
            )
        )
        # A personal ENS should not be treated as a venue.
        self.assertIsNone(
            holders.exclusion_reason(
                "0x90be4e1Da4BB2F464576749abAc99774148bC9a2",
                name="",
                tags=[],
            )
        )

    def test_largest_remainder_sums_to_100(self):
        self.assertEqual(
            holders.round_shares_to_pct([12.6615, 27.3503, 28.7857, 31.2025]),
            [12.7, 27.3, 28.8, 31.2],
        )
        self.assertEqual(sum(holders.round_shares_to_pct([12.6615, 27.3503, 28.7857, 31.2025])), 100.0)
        # Ordinary rounding of each row would be 33.3 + 33.3 + 33.3 + 0.0 = 99.9.
        self.assertEqual(
            holders.round_shares_to_pct([33.3333, 33.3333, 33.3333, 0.0001]),
            [33.4, 33.3, 33.3, 0.0],
        )
        self.assertEqual(holders.round_shares_to_pct([20.0, 18.0, 45.1, 16.9]), [20.0, 18.0, 45.1, 16.9])

    def test_ambiguous_addresses_stay_exchanges(self):
        # Contract type names are not evidence on their own; tags and public
        # name records are. These four are known exchange wallets.
        kucoin_tags = [
            {"name": "KuCoin 65", "tagType": "name"},
            {"name": "Exchange", "slug": "exchange"},
        ]
        self.assertEqual(
            holders.classify_holder("0xdd276dc5223d0120f9bf1776f38957cc8da23cb0", name="ERC1967Proxy", tags=kucoin_tags),
            ("exchange", "exchange wallet"),
        )
        self.assertEqual(
            holders.holder_label("ERC1967Proxy", kucoin_tags),
            "KuCoin 65",
        )
        self.assertEqual(
            holders.classify_holder(
                "0x446b86a33e2a438f569b15855189e3da28d027ba",
                name="ERC1967Proxy",
                tags=[{"name": "KuCoin: Hot Wallet", "tagType": "name"}, {"name": "Exchange", "slug": "exchange"}, {"name": "KuCoin"}],
            )[0],
            "exchange",
        )
        self.assertEqual(
            holders.classify_holder(
                "0xb8e6d31e7b212b2b7250ee9c26c56cebbfbe6b23",
                name="ERC1967Proxy",
                tags=[{"name": "KuCoin: Hot Wallet", "tagType": "name"}, {"name": "Exchange", "slug": "exchange"}],
            )[0],
            "exchange",
        )
        coinbase_tags = [
            {"name": "Coinbase Exchange: Hot Wallet", "tagType": "name"},
            {"name": "HOT WALLET"},
            {"name": "Coinbase10"},
            {"name": "Coinbase Exchange"},
        ]
        self.assertEqual(
            holders.classify_holder("0xa9d1e08c7793af67e9d92fe308d5697fb81d3e43", name="HotWallet", tags=coinbase_tags),
            ("exchange", "exchange wallet"),
        )
        self.assertEqual(
            holders.holder_label("HotWallet", coinbase_tags),
            "Coinbase Exchange: Hot Wallet",
        )

    def test_compute_and_render(self):
        # 1 billion tokens, 8 decimals, split across wallets, a burn and a bridge.
        unit = 10 ** 8
        total = 1_000_000_000 * unit
        rows = [
            {"address": "0x000000000000000000000000000000000000dEaD", "value": 69_000_000 * unit, "name": "", "tags": [{"name": "Burn"}]},
            {"address": "0x3ee18B2214AFF97000D974cf647E7C347E8fa585", "value": 100_000_000 * unit, "name": "TokenBridge", "tags": [{"name": "Bridge"}]},
        ]
        # 10 wallets of 2% each, then 90 of 0.2% each. The leftover 45.1% is "all other".
        for i in range(10):
            rows.append({"address": "0x%040x" % (i + 1), "value": 20_000_000 * unit, "name": "", "tags": []})
        for i in range(90):
            rows.append({"address": "0x%040x" % (i + 11), "value": 2_000_000 * unit, "name": "", "tags": []})
        conc = holders.compute_concentration(
            rows,
            total_supply=total,
            decimals=8,
            as_of="2026-12-01T08:00:00-06:00",
            holder_count=1000,
        )
        self.assertEqual(conc["chain"], "ethereum")
        self.assertEqual(conc["source"], "Blockscout")
        self.assertEqual(conc["top10_pct"], 20.0)
        self.assertEqual(conc["next90_pct"], 18.0)
        self.assertEqual(conc["other_pct"], 45.1)
        self.assertEqual(conc["exchange_pct"], 0.0)
        self.assertEqual(conc["pool_pct"], 0.0)
        self.assertEqual(conc["bridge_pct"], 10.0)
        self.assertEqual(conc["burn_pct"], 6.9)
        self.assertEqual(conc["excluded_count"], 2)
        self.assertEqual(conc["total_supply"], 1_000_000_000)
        self.assertEqual(conc["holder_count"], 1000)
        by_id = {row["id"]: row for row in conc["rows"]}
        self.assertEqual(
            [by_id[i]["display_pct"] for i in ["top10", "next90", "other", "exchanges", "pools", "bridged", "burned"]],
            [20.0, 18.0, 45.1, 0.0, 0.0, 10.0, 6.9],
        )
        self.assertEqual(sum(row["display_pct"] for row in conc["rows"]), 100.0)
        self.assertEqual(by_id["other"]["count"], 898)  # 1000 - 100 - 2
        self.assertEqual(by_id["bridged"]["count"], 1)
        self.assertEqual(by_id["burned"]["count"], 1)
        self.assertEqual(by_id["exchanges"]["count"], 0)
        self.assertIn("add up to 100%", conc["note"])
        self.assertIn("1 billion total supply", conc["note"])
        self.assertIn("Tokens held on exchanges for customers.", by_id["exchanges"]["description"])
        reasons = {row["reason"] for row in conc["excluded"]}
        self.assertIn("burn address", reasons)
        self.assertIn("Wormhole Token Bridge", reasons)

        html = build.render_holders_concentration({"concentration": conc})
        self.assertIn('id="holders-concentration"', html)
        self.assertNotIn(" hidden", html)
        self.assertIn("Holder concentration (Ethereum)", html)
        self.assertIn("Top 10 wallets", html)
        self.assertIn("20.0%", html)
        self.assertIn("Wallets 11–100", html)
        self.assertIn("18.0%", html)
        self.assertIn("All other wallets (898)", html)
        self.assertIn("45.1%", html)
        self.assertIn("Exchanges (0)", html)
        self.assertIn("Trading pools (0)", html)
        self.assertIn("Bridged to other chains (1)", html)
        self.assertIn("10.0%", html)
        self.assertIn("Burned (1)", html)
        self.assertIn("6.9%", html)
        self.assertIn("Tokens sent to a dead address and permanently out of circulation.", html)
        self.assertIn("md-row-desc", html)
        self.assertIn("md-total", html)
        self.assertIn(">Total</th>", html)
        self.assertIn("100.0%", html)
        self.assertIn("Of the 1 billion total supply on Ethereum.", html)
        self.assertNotIn("Top 100 wallets", html)
        self.assertNotIn("Excluded addresses", html)

        method = "\n".join(build.holders_method_paragraphs({
            "note": "A short method note.",
            "chains": [{"name": "Ethereum", "source": "Ethplorer", "source_url": "https://ethplorer.io/example"}],
            "concentration": conc,
        }))
        self.assertIn("A short method note.", method)
        self.assertIn("Ethereum: ", method)
        self.assertIn("Ethereum concentration:", method)
        self.assertIn("Blockscout", method)
        self.assertIn("eth.blockscout.com/token/", method)
        self.assertIn("add up to 100%", method)
        self.assertIn("Exchanges, trading pools, bridges and burned tokens", method)

        empty = build.render_holders_concentration({})
        self.assertIn("hidden", empty)
        self.assertIn('id="holders-concentration"', empty)


class ComparisonParseTests(unittest.TestCase):
    def test_coingecko_chart(self):
        data = {
            "prices": [
                [1764547200000, 0.6732826754523618],
                [1764633600000, 0.6152832296653128],
                [1764720000000, 0.700069734271499],
            ]
        }
        series = comparison.from_coingecko_chart(data)
        self.assertEqual(list(series), [
            comparison.date(2025, 12, 1),
            comparison.date(2025, 12, 2),
            comparison.date(2025, 12, 3),
        ])
        self.assertAlmostEqual(series[comparison.date(2025, 12, 1)], 0.6732826754523618)

    def test_llama_chart(self):
        data = {
            "coins": {
                "coingecko:spx6900": {
                    "prices": [
                        {"timestamp": 1692841948, "price": 0.00361303},
                        {"timestamp": 1692928348, "price": 0.00259402},
                    ]
                }
            }
        }
        series = comparison.from_llama_chart(data)
        self.assertEqual(min(series), comparison.date(2023, 8, 24))
        self.assertAlmostEqual(series[comparison.date(2023, 8, 24)], 0.00361303)

    def test_fred_skips_blank_and_dot(self):
        text = (
            "observation_date,SP500\n"
            "2026-11-25,7182.78\n"
            "2026-11-26,\n"
            "2026-11-27,7297.49\n"
            "2026-11-28,.\n"
        )
        series = comparison.from_csv_series(text)
        self.assertEqual(list(series), [
            comparison.date(2026, 11, 25),
            comparison.date(2026, 11, 27),
        ])
        self.assertAlmostEqual(series[comparison.date(2026, 11, 27)], 7297.49)

    def test_stooq_header(self):
        text = (
            "Date,Open,High,Low,Close,Volume\n"
            "2026-11-25,7100,7200,7050,7182.78,0\n"
            "2026-11-27,7200,7300,7150,7297.49,0\n"
        )
        series = comparison.from_csv_series(text)
        self.assertAlmostEqual(series[comparison.date(2026, 11, 25)], 7182.78)

    def test_price_on_or_before_and_return(self):
        series = {
            comparison.date(2026, 1, 2): 100.0,
            comparison.date(2026, 1, 5): 110.0,
            comparison.date(2026, 1, 6): 105.0,
        }
        price, day = comparison.price_on_or_before(series, comparison.date(2026, 1, 4))
        self.assertEqual(day, comparison.date(2026, 1, 2))
        self.assertEqual(price, 100.0)
        row = comparison.period_return(series, comparison.date(2026, 1, 2), comparison.date(2026, 1, 6))
        self.assertAlmostEqual(row["return_pct"], 5.0)

    def test_compute_periods_order(self):
        # A year of simple daily prices so every window has a start and end.
        start = comparison.date(2025, 11, 1)
        spx = {}
        sp500 = {}
        d = start
        end = comparison.date(2026, 11, 27)
        i = 0
        while d <= end:
            spx[d] = 1.0 + i * 0.001
            sp500[d] = 5000.0 + i
            d = comparison.date.fromordinal(d.toordinal() + 1)
            i += 1
        rows = comparison.compute_periods(spx, sp500, end)
        self.assertEqual([r["id"] for r in rows], ["1w", "1m", "ytd", "1y", "since"])
        self.assertTrue(all(r["spx6900"] > 0 and r["sp500"] > 0 for r in rows))
        since = next(r for r in rows if r["id"] == "since")
        self.assertTrue(since["label"].startswith("Since "))

    def test_rebase_and_downsample(self):
        series = {
            comparison.date(2026, 1, 1): 50.0,
            comparison.date(2026, 1, 2): 55.0,
            comparison.date(2026, 1, 3): 60.0,
        }
        points = comparison.rebase_line(series, comparison.date(2026, 1, 1), comparison.date(2026, 1, 3))
        self.assertAlmostEqual(points[0]["value"], 100.0)
        self.assertAlmostEqual(points[-1]["value"], 120.0)
        self.assertEqual(len(comparison.downsample(points, 2)), 2)


class ComparisonBakeTests(unittest.TestCase):
    def test_render_comparison(self):
        data = {
            "updated_at": "2026-11-30T16:10:00-07:00",
            "as_of": "2026-11-27",
            "as_of_spx6900": "2026-11-30",
            "as_of_sp500": "2026-11-27",
            "common_start": "2023-08-24",
            "sources": {
                "spx6900": [
                    {"name": "DefiLlama", "url": "https://defillama.com"},
                    {"name": "CoinGecko", "url": "https://www.coingecko.com/en/coins/spx6900"},
                ],
                "sp500": {"name": "FRED", "url": "https://fred.stlouisfed.org/series/SP500"},
            },
            "periods": [
                {"id": "1w", "label": "1 week", "spx6900": -3.5, "sp500": 1.2, "start": "2026-11-20", "end": "2026-11-27"},
                {"id": "1m", "label": "1 month", "spx6900": -23.2, "sp500": 0.4, "start": "2026-10-28", "end": "2026-11-27"},
                {"id": "ytd", "label": "Year to date", "spx6900": -50.0, "sp500": 10.0, "start": "2025-12-31", "end": "2026-11-27"},
                {"id": "1y", "label": "1 year", "spx6900": -61.1, "sp500": 12.5, "start": "2025-11-27", "end": "2026-11-27"},
                {"id": "since", "label": "Since 24 Aug 2023", "spx6900": 7282.4, "sp500": 65.0, "start": "2023-08-24", "end": "2026-11-27"},
            ],
            "chart": {
                "label": "Past 12 months, rebased to 100",
                "start": "2025-11-27",
                "end": "2026-11-27",
                "spx6900": [
                    {"date": "2025-11-27", "value": 100.0},
                    {"date": "2026-05-27", "value": 80.0},
                    {"date": "2026-11-27", "value": 38.9},
                ],
                "sp500": [
                    {"date": "2025-11-27", "value": 100.0},
                    {"date": "2026-05-27", "value": 106.0},
                    {"date": "2026-11-27", "value": 112.5},
                ],
            },
        }
        html = build.render_comparison(data)
        self.assertIn("As of 27 November 2026.", html)
        self.assertIn("1 week", html)
        self.assertIn("Year to date", html)
        self.assertIn("Since 24 Aug 2023", html)
        self.assertIn("▲ 7,282.4%", html)
        self.assertIn("▼ 61.1%", html)
        self.assertIn("num md-change is-down", html)
        self.assertIn("num md-change is-up", html)
        self.assertIn("S&amp;P 500", html)
        self.assertNotIn("md-note", html)
        self.assertNotIn("Sources and method", html)
        self.assertNotIn("do not include dividends", html)
        method = " ".join(build.comparison_method_paragraphs(data))
        self.assertIn("CoinGecko", method)
        self.assertIn("DefiLlama", method)
        self.assertIn("FRED", method)
        self.assertIn("do not include dividends", method)
        self.assertIn("rebased to 100", method)
        self.assertIn("rebased to 100", html)
        self.assertIn("md-compare-svg", html)
        self.assertIn("md-compare-line is-sp500", html)
        self.assertNotIn("Loading", html)

    def test_render_empty(self):
        html = build.render_comparison({})
        self.assertIn("will appear here once the first snapshot is recorded", html)


class MarketCardTests(unittest.TestCase):
    def fixture(self):
        return {
            "as_of": "2026-11-27",
            "sources": {
                "spx6900": [
                    {"name": "DefiLlama", "url": "https://defillama.com"},
                    {"name": "CoinGecko", "url": "https://www.coingecko.com/en/coins/spx6900"},
                ],
                "sp500": {"name": "FRED", "url": "https://fred.stlouisfed.org/series/SP500"},
            },
            "periods": [
                {"id": "1y", "label": "1 year", "spx6900": -61.1, "sp500": 12.5},
            ],
            "chart": {
                "label": "Past 12 months, rebased to 100",
                "start": "2025-11-27",
                "end": "2026-11-27",
                "spx6900": [
                    {"date": "2025-11-27", "value": 100.0},
                    {"date": "2026-05-27", "value": 80.0},
                    {"date": "2026-11-27", "value": 38.9},
                ],
                "sp500": [
                    {"date": "2025-11-27", "value": 100.0},
                    {"date": "2026-05-27", "value": 106.0},
                    {"date": "2026-11-27", "value": 112.5},
                ],
            },
        }

    def test_helpers(self):
        self.assertEqual(card.format_return_number(-61.105), "61.1%")
        self.assertEqual(card.format_return_number(7.117), "7.1%")
        self.assertEqual(card.sources_line(self.fixture()), "Sources: CoinGecko, DefiLlama and FRED.")
        alt = card.share_alt(self.fixture())
        self.assertIn("as of 27 November 2026.", alt)
        self.assertIn("S&P 500", alt)
        self.assertNotIn("a.s of", alt)

    def test_build_stamps_tags(self):
        data = self.fixture()
        stub = """<!DOCTYPE html>
<html><head>
  <meta property="og:image" content="https://www.flipthestock.com/assets/og.jpg?v=3">
  <meta property="og:image:alt" content="old alt">
  <meta name="twitter:image" content="https://www.flipthestock.com/assets/og.jpg?v=3">
  <meta name="twitter:image:alt" content="old alt">
</head><body><!-- generated:comparison -->old<!-- /generated:comparison --></body></html>
"""
        with tempfile.TemporaryDirectory() as raw:
            folder = Path(raw)
            comparison = folder / "comparison.json"
            comparison.write_text(json.dumps(data))
            out = folder / "market-data-card.jpg"
            page = folder / "index.html"
            page.write_text(stub)
            card.build(comparison_path=comparison, out_path=out, page_path=page)
            from PIL import Image
            with Image.open(out) as im:
                self.assertEqual(im.size, (1200, 630))
            self.assertLessEqual(out.stat().st_size, 200_000)
            html = page.read_text()
            self.assertIn("/assets/market-data-card.jpg?v=", html)
            self.assertNotIn("assets/og.jpg", html)
            self.assertIn("as of 27 November 2026.", html)
            self.assertIn("S&amp;P 500", html)

    def test_live_page_uses_market_card(self):
        page = Path(__file__).resolve().parent.parent / "market-data" / "index.html"
        html = page.read_text()
        self.assertIn("/assets/market-data-card.jpg?v=", html)
        self.assertNotIn('property="og:image" content="https://www.flipthestock.com/assets/og.jpg', html)
        self.assertNotIn('name="twitter:image" content="https://www.flipthestock.com/assets/og.jpg', html)
        self.assertIn('property="og:image:alt" content="Chart of 12-month price returns', html)
        self.assertIn('name="twitter:image:alt" content="Chart of 12-month price returns', html)

    def test_bake_does_not_reset_share_tags(self):
        page = Path(__file__).resolve().parent.parent / "market-data" / "index.html"
        before = page.read_text()
        self.assertIn("/assets/market-data-card.jpg?v=", before)
        build.build()
        after = page.read_text()
        self.assertIn("/assets/market-data-card.jpg?v=", after)
        self.assertNotIn('property="og:image" content="https://www.flipthestock.com/assets/og.jpg', after)
        # Restore in case bake rewrote generated blocks only — tags must still match.
        self.assertIn('property="og:image" content="https://www.flipthestock.com/assets/market-data-card.jpg?v=', after)


class HolderFallbackTests(unittest.TestCase):
    def test_previous_chain_returns_last_good(self):
        existing = {
            "chains": [
                {
                    "id": "solana",
                    "holders": 78373,
                    "source": "GeckoTerminal",
                    "source_url": "https://www.geckoterminal.com/solana/tokens/example",
                }
            ]
        }
        self.assertEqual(
            holders.previous_chain(existing, "solana"),
            (
                78373,
                "GeckoTerminal",
                "https://www.geckoterminal.com/solana/tokens/example",
            ),
        )

    def test_previous_chain_rejects_unusable_rows(self):
        self.assertIsNone(holders.previous_chain({}, "solana"))
        self.assertIsNone(
            holders.previous_chain(
                {
                    "chains": [
                        {
                            "id": "base",
                            "holders": 113804,
                            "source": "GeckoTerminal",
                            "source_url": "https://example",
                        }
                    ]
                },
                "solana",
            )
        )
        self.assertIsNone(
            holders.previous_chain(
                {
                    "chains": [
                        {
                            "id": "solana",
                            "holders": 0,
                            "source": "GeckoTerminal",
                            "source_url": "https://example",
                        }
                    ]
                },
                "solana",
            )
        )
        self.assertIsNone(
            holders.previous_chain(
                {"chains": [{"id": "solana", "holders": 78373, "source": "", "source_url": "https://example"}]},
                "solana",
            )
        )

    def test_first_ok_or_previous_uses_fresh_count(self):
        existing = {
            "chains": [
                {
                    "id": "ethereum",
                    "holders": 50,
                    "source": "Old",
                    "source_url": "https://old.example",
                }
            ]
        }
        result = holders.first_ok_or_previous(
            "Ethereum",
            "ethereum",
            [lambda: (49834, "Ethplorer", "https://ethplorer.io/example")],
            existing,
        )
        self.assertEqual(result, (49834, "Ethplorer", "https://ethplorer.io/example"))

    def test_first_ok_or_previous_falls_back_to_last_good(self):
        existing = {
            "chains": [
                {
                    "id": "solana",
                    "holders": 78373,
                    "source": "GeckoTerminal",
                    "source_url": "https://www.geckoterminal.com/solana/tokens/example",
                }
            ]
        }

        def fail():
            raise holders.FetchError("https://api.geckoterminal.com/example returned HTTP 429")

        result = holders.first_ok_or_previous("Solana", "solana", [fail], existing)
        self.assertEqual(
            result,
            (
                78373,
                "GeckoTerminal",
                "https://www.geckoterminal.com/solana/tokens/example",
            ),
        )

    def test_first_ok_or_previous_raises_without_prior(self):
        def fail():
            raise holders.FetchError("https://api.geckoterminal.com/example returned HTTP 429")

        with self.assertRaises(holders.FetchError):
            holders.first_ok_or_previous("Solana", "solana", [fail], {})


class HoldingPeriodTests(unittest.TestCase):
    def snapshot(self):
        return json.loads((build.HOLDING).read_text())

    def test_committed_snapshot_is_valid_and_dated(self):
        data = self.snapshot()
        self.assertTrue(build.valid_holding(data))
        self.assertEqual(data["as_of"], "2026-12-03")
        self.assertEqual([b["pct"] for b in data["bands"]], [31.6, 18.8, 4.7])
        self.assertNotIn("FlipTheStock", json.dumps(data))

    def test_render_shows_headline_bars_and_source(self):
        html = build.render_holding(self.snapshot())
        self.assertIn("About 55%", html)
        self.assertIn("31.6%", html)
        self.assertIn("18.8%", html)
        self.assertIn("4.7%", html)
        self.assertIn("About 6%", html)
        self.assertIn("3 Dec 2026", html)
        self.assertIn("Ethereum only", html)
        self.assertIn("../articles/held-for-a-year/", html)
        self.assertIn('role="img"', html)
        self.assertNotIn("Loading", html)
        self.assertNotIn("gradient", html)

    def test_bar_widths_scale_to_axis(self):
        html = build.render_holding(self.snapshot())
        self.assertIn("width:79.0%", html)  # 31.6 on a 0 to 40 axis

    def test_newer_snapshot_with_larger_value_widens_axis(self):
        data = self.snapshot()
        data["as_of"] = "2026-12-10"
        data["bands"][0]["pct"] = 45.0
        data["bands"][1]["pct"] = 10.0
        html = build.render_holding(data)
        self.assertIn("10 December 2026", html)
        self.assertIn("50%</span>", html)

    def test_invalid_snapshot_is_hidden(self):
        for bad in ({}, {"as_of": "x"}, {"as_of": "2026-12-03", "bands": []}):
            self.assertFalse(build.valid_holding(bad))
            self.assertIn("hidden", build.render_holding(bad))
        data = self.snapshot()
        data["bands"][0]["pct"] = 99
        self.assertFalse(build.valid_holding(data))

    def test_page_has_baked_chart(self):
        page = build.PAGE.read_text()
        self.assertIn('id="holding-headline">About 55%', page)

    def test_page_section_order(self):
        page = build.PAGE.read_text()
        positions = {
            name: page.find('<section class="data-block" id="%s"' % name)
            for name in ("snapshot", "holders", "holding", "comparison")
        }
        self.assertTrue(all(pos >= 0 for pos in positions.values()))
        self.assertEqual(
            sorted(positions, key=positions.get),
            ["snapshot", "holders", "holding", "comparison"],
        )
        if 'id="newsletter"' in page:
            self.assertLess(positions["comparison"], page.find('id="newsletter"'))
        else:
            self.assertLess(positions["comparison"], page.find("<!-- chrome:footer -->"))
        start = page.find('<p class="dek">')
        dek = page[start:page.find("</p>", start)]
        self.assertIn("holder counts by chain", dek)
        self.assertLess(dek.find("holder counts"), dek.find("how long holders have kept"))
        self.assertLess(dek.find("how long holders have kept"), dek.find("S&amp;P 500"))
        if 'class="brand-cta"' in page:
            self.assertIn('href="#newsletter"', page)
        else:
            self.assertNotIn('href="#newsletter"', page)


class ShowsTests(unittest.TestCase):
    """'What this shows' sentences: up, down and flat cases, and JS parity."""

    HOLDERS = json.loads((build.ROOT / "data" / "holders.json").read_text())
    MARKET = json.loads((build.ROOT / "data" / "market.json").read_text())
    COMPARISON = json.loads((build.ROOT / "data" / "comparison.json").read_text())
    HOLDING = json.loads((build.ROOT / "data" / "holding-periods.json").read_text())

    def holders_with(self, total, chains=None, history=None):
        data = json.loads(json.dumps(self.HOLDERS))
        data["total"] = total
        for chain in data["chains"]:
            if chains and chain["id"] in chains:
                chain["holders"] = chains[chain["id"]]
        if history is not None:
            data["history"] = history
        return data

    def comparison_with(self, **periods):
        data = {"periods": []}
        for pid, (spx, sp) in periods.items():
            label = "Since 24 Aug 2023" if pid == "since" else pid
            data["periods"].append({"id": pid, "label": label, "spx6900": spx, "sp500": sp})
        return data

    # Price
    def test_price_up_down_flat(self):
        self.assertEqual(build.price_shows({"change_24h_pct": 3.24}), ["The price rose 3.2% over the past 24 hours."])
        self.assertEqual(build.price_shows({"change_24h_pct": -1.84}), ["The price fell 1.8% over the past 24 hours."])
        self.assertEqual(build.price_shows({"change_24h_pct": 0.3}), ["The price was little changed over the past 24 hours."])
        self.assertEqual(build.price_shows({"change_24h_pct": -0.44}), ["The price was little changed over the past 24 hours."])
        self.assertEqual(build.price_shows({"change_24h_pct": 0.45}), ["The price rose 0.5% over the past 24 hours."])
        self.assertEqual(build.price_shows({}), [])

    # Holders
    def test_holders_current_week(self):
        self.assertEqual(
            build.holders_shows(self.HOLDERS),
            [
                "Holder numbers were little changed over the past week.",
                "Solana dipped slightly, while Ethereum and Base were little changed.",
            ],
        )

    def test_holders_up_and_down(self):
        up = self.holders_with(250000, {"ethereum": 52000, "base": 118000, "solana": 80000})
        self.assertEqual(
            build.holders_shows(up),
            ["Holder numbers rose over the past week.", "Ethereum, Base and Solana rose."],
        )
        down = self.holders_with(230000, {"ethereum": 47000, "base": 110000, "solana": 73000})
        self.assertEqual(
            build.holders_shows(down),
            ["Holder numbers fell over the past week.", "Ethereum, Base and Solana fell."],
        )
        slight = self.holders_with(243000, {"ethereum": 50100, "base": 114000, "solana": 78900})
        self.assertEqual(
            build.holders_shows(slight),
            ["Holder numbers rose slightly over the past week.", "Ethereum, Base and Solana rose slightly."],
        )

    def test_holders_without_chain_history(self):
        history = json.loads(json.dumps(self.HOLDERS["history"]))
        for row in history:
            row.pop("chains", None)
        self.assertEqual(
            build.holders_shows(self.holders_with(self.HOLDERS["total"], history=history)),
            ["Holder numbers were little changed over the past week."],
        )

    def test_holders_lookback_wording(self):
        history = self.HOLDERS["history"]
        # Only a few days of history: name the start date instead of "the past week".
        short = build.holders_shows(self.holders_with(self.HOLDERS["total"], history=history[-3:]))
        self.assertTrue(short[0].startswith("Holder numbers were little changed since "), short)
        self.assertNotIn("past week", short[0])
        # A gap: the newest saved day a week or more back is used, and named if it is older than 8 days.
        gap = build.holders_shows(self.holders_with(self.HOLDERS["total"], history=history[:2] + history[-1:]))
        self.assertIn("since 26 November", gap[0])
        # One saved day only: fall back to the largest chain.
        single = build.holders_shows(self.holders_with(self.HOLDERS["total"], history=history[-1:]))
        self.assertEqual(single, ["Base has the largest share of wallets holding SPX6900, at 47.0%."])

    # Concentration and holding
    def test_concentration_and_holding(self):
        self.assertEqual(
            build.concentration_shows(self.HOLDERS),
            [
                "The 100 largest wallets hold 40.3% of the SPX6900 supply on Ethereum, not counting "
                "exchanges, trading pools, bridges and burned tokens."
            ],
        )
        self.assertEqual(build.concentration_shows({}), [])
        self.assertEqual(
            build.holding_shows(self.HOLDING),
            [
                "About 55% of the SPX6900 supply on Ethereum has stayed in the same wallets for more than a year.",
                "About 6% moved in the past month.",
            ],
        )

    # Comparison
    def test_comparison_directions(self):
        self.assertEqual(
            build.comparison_shows(self.comparison_with(**{"1y": (-59.6, 5.1), "since": (6853.0, 65.0)})),
            [
                "Over the past year, SPX6900 fell while the S&P 500 rose.",
                "Since 24 August 2023, both SPX6900 and the S&P 500 have risen.",
            ],
        )
        self.assertEqual(
            build.comparison_shows(self.comparison_with(**{"1y": (12.0, 8.0)})),
            ["Over the past year, both SPX6900 and the S&P 500 rose."],
        )
        self.assertEqual(
            build.comparison_shows(self.comparison_with(**{"1y": (0.4, -6.0), "since": (-20.0, 0.2)})),
            [
                "Over the past year, SPX6900 was little changed while the S&P 500 fell.",
                "Since 24 August 2023, SPX6900 has fallen while the S&P 500 is little changed.",
            ],
        )
        self.assertEqual(
            build.comparison_shows(self.comparison_with(**{"1y": (-0.2, 0.9)})),
            ["Over the past year, both SPX6900 and the S&P 500 were little changed."],
        )

    def test_no_advice_or_signal_words(self):
        text = " ".join(
            build.price_shows(self.MARKET)
            + build.holders_shows(self.HOLDERS)
            + build.concentration_shows(self.HOLDERS)
            + build.holding_shows(self.HOLDING)
            + build.comparison_shows(self.COMPARISON)
        ).lower()
        for word in ("buy", "sell", "bullish", "bearish", "joke", "should", "will "):
            self.assertNotIn(word, text)

    def test_page_has_five_readings(self):
        page = build.PAGE.read_text()
        for element_id in ("snapshot-shows", "holders-shows", "concentration-shows", "holding-shows", "comparison-shows"):
            self.assertIn('<div class="md-shows" id="%s">' % element_id, page)
        self.assertEqual(page.count("<h3>What this shows</h3>"), 5)

    def test_client_script_matches_python(self):
        import subprocess

        history = self.HOLDERS["history"]
        no_chains = json.loads(json.dumps(history))
        for row in no_chains:
            row.pop("chains", None)
        cases = []
        for change in (1.8, -1.8, 0, -0.3, 0.45, -0.49, 0.5, 1.25, 2.675, -12.34, None):
            cases.append({"fn": "priceShows", "arg": dict(self.MARKET, change_24h_pct=change)})
        for data in (
            self.HOLDERS,
            self.holders_with(250000, {"ethereum": 52000, "base": 118000, "solana": 80000}),
            self.holders_with(230000, {"ethereum": 47000, "base": 110000, "solana": 73000}),
            self.holders_with(243000, {"ethereum": 50100, "base": 114000, "solana": 78900}),
            self.holders_with(self.HOLDERS["total"], history=no_chains),
            self.holders_with(self.HOLDERS["total"], history=history[-1:]),
            self.holders_with(self.HOLDERS["total"], history=history[-3:]),
            self.holders_with(self.HOLDERS["total"], history=history[:2] + history[-1:]),
            {"total": None},
        ):
            cases.append({"fn": "holdersShows", "arg": data})
        bad = json.loads(json.dumps(self.HOLDERS))
        bad["concentration"]["rows"] = []
        cases += [{"fn": "concentrationShows", "arg": self.HOLDERS}, {"fn": "concentrationShows", "arg": bad}]
        funcs = {
            "priceShows": build.price_shows,
            "holdersShows": build.holders_shows,
            "concentrationShows": build.concentration_shows,
        }
        expected = [funcs[c["fn"]](c["arg"]) for c in cases]
        script = (
            "const m=require(%s);const cs=%s;"
            "console.log(JSON.stringify(cs.map(c=>m[c.fn](c.arg))));"
            % (json.dumps(str(build.ROOT / "market-data" / "market-data.js")), json.dumps(cases))
        )
        out = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(out.stdout), expected)


if __name__ == "__main__":
    unittest.main()
