"""盘外情报全维度采集器（DefiLlama / CoinGecko / DexScreener / Snapshot / Hacks / GitHub / crt.sh + Bounty & Audits）。

输出结构兼容 `intel-puller` 的 JSON 格式，可直接交给 `adapters/to_i1.py` 确定性生成 `I1-intelligence.json`。
"""
from __future__ import annotations

import re
from typing import Any
import urllib.parse

from .audit_reports import collect_audit_reports
from .bounty_scope import collect_bounties
from .common import http_get_json, http_post_json, slug_candidates, slugify, utc_now


def _collect_defillama(query: str, slug_hint: str | None) -> tuple[dict[str, Any], dict[str, Any]]:
    candidates = slug_candidates(query, [slug_hint] if slug_hint else None)
    for slug in candidates:
        url = f"https://api.llama.fi/protocol/{urllib.parse.quote(slug)}"
        try:
            data = http_get_json(url, timeout=15, retries=1)
        except Exception:  # noqa: BLE001
            continue
        if isinstance(data, dict) and (data.get("name") or data.get("tvl") is not None):
            current_tvl = None
            if isinstance(data.get("currentChainTvls"), dict):
                vals = [v for k, v in data["currentChainTvls"].items() if isinstance(v, (int, float)) and "-" not in k]
                current_tvl = sum(vals) if vals else None
            if current_tvl is None and isinstance(data.get("tvl"), list) and data["tvl"]:
                last = data["tvl"][-1]
                if isinstance(last, dict):
                    current_tvl = last.get("totalLiquidityUSD")
            return (
                {"id": "defillama", "label": "DefiLlama", "ok": True, "url": f"https://defillama.com/protocol/{slug}", "fetchedAt": utc_now()},
                {
                    "slug": slug,
                    "name": data.get("name"),
                    "website": data.get("url"),
                    "twitter": f"https://x.com/{data['twitter'].lstrip('@')}" if data.get("twitter") else None,
                    "description": data.get("description"),
                    "chains": data.get("chains") or [],
                    "tvl_usd": current_tvl,
                    "audit_links": data.get("audit_links") or [],
                    "github": [f"https://github.com/{g}" if "github.com" not in str(g) else str(g) for g in (data.get("github") or [])],
                    "gecko_id": data.get("gecko_id"),
                    "symbol": data.get("symbol"),
                },
            )
    return {"id": "defillama", "label": "DefiLlama", "ok": False, "error": "No matching protocol slug", "fetchedAt": utc_now()}, {}


def _collect_coingecko(coingecko_id: str | None, query: str) -> tuple[dict[str, Any], dict[str, Any]]:
    cid = coingecko_id
    if not cid:
        try:
            s = http_get_json(f"https://api.coingecko.com/api/v3/search?query={urllib.parse.quote(query)}", timeout=15, retries=1)
            coins = s.get("coins") or []
            if coins:
                cid = coins[0].get("id")
        except Exception:  # noqa: BLE001
            cid = None
    if not cid:
        return {"id": "coingecko", "label": "CoinGecko", "ok": False, "error": "No CoinGecko id found", "fetchedAt": utc_now()}, {}
    url = f"https://api.coingecko.com/api/v3/coins/{urllib.parse.quote(cid)}?localization=false&tickers=false&community_data=true&developer_data=false"
    try:
        data = http_get_json(url, timeout=15, retries=1)
        md = data.get("market_data") or {}
        links = data.get("links") or {}
        return (
            {"id": "coingecko", "label": "CoinGecko", "ok": True, "url": f"https://www.coingecko.com/en/coins/{cid}", "fetchedAt": utc_now()},
            {
                "coingeckoId": cid,
                "symbol": (data.get("symbol") or "").upper(),
                "priceUsd": (md.get("current_price") or {}).get("usd"),
                "marketCapUsd": (md.get("market_cap") or {}).get("usd"),
                "homepage": next((u for u in (links.get("homepage") or []) if u), None),
                "twitter": f"https://x.com/{links['twitter_screen_name']}" if links.get("twitter_screen_name") else None,
                "telegram": f"https://t.me/{links['telegram_channel_identifier']}" if links.get("telegram_channel_identifier") else None,
                "discord": next((u for u in (links.get("chat_url") or []) if "discord" in str(u).lower()), None),
            },
        )
    except Exception as err:  # noqa: BLE001
        return {"id": "coingecko", "label": "CoinGecko", "ok": False, "error": str(err), "fetchedAt": utc_now()}, {}


def _collect_dexscreener(query_term: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    url = f"https://api.dexscreener.com/latest/dex/search?q={urllib.parse.quote(query_term)}"
    try:
        data = http_get_json(url, timeout=15, retries=1)
        pairs = []
        for p in (data.get("pairs") or [])[:10]:
            liq = ((p.get("liquidity") or {}).get("usd"))
            if liq is None:
                continue
            base = (p.get("baseToken") or {}).get("symbol", "")
            quote = (p.get("quoteToken") or {}).get("symbol", "")
            pairs.append(
                {
                    "pair": f"{base}/{quote}".strip("/"),
                    "dex": p.get("dexId") or "",
                    "chain": p.get("chainId") or "",
                    "liquidityUsd": liq,
                    "volume24hUsd": (p.get("volume") or {}).get("h24"),
                    "url": p.get("url"),
                }
            )
        pairs.sort(key=lambda x: x.get("liquidityUsd") or 0, reverse=True)
        return {"id": "dexscreener", "label": "DexScreener", "ok": bool(pairs), "url": url, "fetchedAt": utc_now()}, pairs[:5]
    except Exception as err:  # noqa: BLE001
        return {"id": "dexscreener", "label": "DexScreener", "ok": False, "error": str(err), "fetchedAt": utc_now()}, []


def _collect_hacks(name_hints: list[str]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    url = "https://api.llama.fi/hacks"
    try:
        data = http_get_json(url, timeout=20, retries=1)
        terms = [t.lower() for t in name_hints if t]
        matches = []
        for row in data if isinstance(data, list) else []:
            nm = str(row.get("name", "")).lower()
            if any(re.search(r"\b" + re.escape(t) + r"\b", nm) for t in terms):
                matches.append(
                    {
                        "date": str(row.get("date", "")),
                        "title": f"{row.get('name')} ({row.get('classification') or 'Hack'})",
                        "lossUsd": row.get("amount"),
                        "url": row.get("source") or "https://defillama.com/hacks",
                        "source": "defillama_hacks",
                    }
                )
        return {"id": "hacks", "label": "DefiLlama Hacks", "ok": True, "url": "https://defillama.com/hacks", "fetchedAt": utc_now()}, matches
    except Exception as err:  # noqa: BLE001
        return {"id": "hacks", "label": "DefiLlama Hacks", "ok": False, "error": str(err), "fetchedAt": utc_now()}, []


def _collect_snapshot(query: str, space_hint: str | None) -> tuple[dict[str, Any], dict[str, Any]]:
    gql = "https://hub.snapshot.org/graphql"
    q_spaces = """query($s: String){ spaces(first: 5, where: {id_in: [$s]}) { id name proposalsCount } }"""
    candidates = [c for c in (space_hint, f"{slugify(query)}.eth", f"{slugify(query)}dao.eth") if c]
    try:
        for sid in candidates:
            res = http_post_json(gql, {"query": q_spaces, "variables": {"s": sid}}, timeout=15, retries=1)
            spaces = ((res.get("data") or {}).get("spaces")) or []
            if spaces:
                sp = spaces[0]
                return (
                    {"id": "governance", "label": "Snapshot", "ok": True, "url": f"https://snapshot.org/#/{sp['id']}", "fetchedAt": utc_now()},
                    {"isDao": True, "snapshotSpace": sp["id"], "proposalsCount": sp.get("proposalsCount"), "recentProposals": [], "notes": []},
                )
        return {"id": "governance", "label": "Snapshot", "ok": True, "url": "https://snapshot.org/", "fetchedAt": utc_now()}, {"isDao": False, "recentProposals": [], "notes": ["No matching Snapshot space found"]}
    except Exception as err:  # noqa: BLE001
        return {"id": "governance", "label": "Snapshot", "ok": False, "error": str(err), "fetchedAt": utc_now()}, {"recentProposals": [], "notes": []}


def _collect_crtsh(domain: str | None) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    if not domain:
        return {"id": "crtsh", "label": "crt.sh", "ok": False, "error": "No website host available", "fetchedAt": utc_now()}, []
    url = f"https://crt.sh/?q=%25.{urllib.parse.quote(domain)}&output=json"
    try:
        rows = http_get_json(url, timeout=20, retries=1)
        hosts: set[str] = set()
        for r in rows if isinstance(rows, list) else []:
            for line in str(r.get("name_value", "")).splitlines():
                h = line.strip().lstrip("*.")
                if h.endswith(domain) and " " not in h:
                    hosts.add(h.lower())
        out = [{"host": h, "source": "crtsh"} for h in sorted(hosts)[:200]]
        return {"id": "crtsh", "label": "crt.sh", "ok": True, "url": url, "fetchedAt": utc_now()}, out
    except Exception as err:  # noqa: BLE001
        return {"id": "crtsh", "label": "crt.sh", "ok": False, "error": str(err), "fetchedAt": utc_now()}, []


def collect_offchain_intel(
    query: str,
    *,
    defillama_slug: str | None = None,
    coingecko_id: str | None = None,
    snapshot_space: str | None = None,
    extra_repos: list[str] | None = None,
    extra_bounty_urls: list[str] | None = None,
) -> dict[str, Any]:
    """采集盘外情报、开源仓库审计索引与活跃 Bug Bounty 作用域。"""
    sources: list[dict[str, Any]] = []
    llama_src, llama = _collect_defillama(query, defillama_slug)
    sources.append(llama_src)
    cg_src, cg = _collect_coingecko(coingecko_id or llama.get("gecko_id"), query)
    sources.append(cg_src)

    website = llama.get("website") or cg.get("homepage")
    host = urllib.parse.urlparse(website).hostname if website else None
    if host and host.startswith("www."):
        host = host[4:]

    symbol_or_query = cg.get("symbol") or llama.get("symbol") or query
    dex_src, dex_pools = _collect_dexscreener(symbol_or_query)
    sources.append(dex_src)
    hacks_src, incidents = _collect_hacks([query, llama.get("name") or "", defillama_slug or ""])
    sources.append(hacks_src)
    gov_src, gov = _collect_snapshot(query, snapshot_space)
    sources.append(gov_src)
    crt_src, domains = _collect_crtsh(host)
    sources.append(crt_src)

    repos = list(dict.fromkeys([*(llama.get("github") or []), *(extra_repos or [])]))
    audits_bundle = collect_audit_reports(repos=repos, extra_urls=llama.get("audit_links") or [])
    bounty_bundle = collect_bounties(query, slug_hints=[defillama_slug or "", slugify(query)], extra_urls=extra_bounty_urls)
    sources.append({"id": "bounty_scope", "label": "Bounty Scope Probe", "ok": bool(bounty_bundle["bounties"]), "fetchedAt": utc_now()})
    sources.append({"id": "audit_reports", "label": "GitHub & Link Audits", "ok": bool(audits_bundle["reports"]), "fetchedAt": utc_now()})

    return {
        "query": query,
        "resolvedName": llama.get("name") or query,
        "fetchedAt": utc_now(),
        "identity": {
            "name": llama.get("name") or query,
            "aliases": [x for x in (defillama_slug,) if x],
            "website": website,
            "twitter": llama.get("twitter") or cg.get("twitter"),
            "discord": cg.get("discord"),
            "telegram": cg.get("telegram"),
            "description": llama.get("description"),
            "chains": llama.get("chains") or [],
            "sources": [],
        },
        "tvl": {
            "usd": llama.get("tvl_usd"),
            "chains": llama.get("chains") or [],
            "defillamaSlug": llama.get("slug"),
            "sources": [{"source": "DefiLlama", "url": llama_src.get("url"), "confidence": "high"}] if llama_src["ok"] else [],
        },
        "token": {
            "symbol": cg.get("symbol") or llama.get("symbol"),
            "coingeckoId": cg.get("coingeckoId"),
            "priceUsd": cg.get("priceUsd"),
            "marketCapUsd": cg.get("marketCapUsd"),
            "sources": [{"source": "CoinGecko", "url": cg_src.get("url"), "confidence": "high"}] if cg_src["ok"] else [],
        },
        "dexPools": dex_pools,
        "investors": [],
        "team": [],
        "audits": [
            {
                "firm": r["firm"],
                "date": r.get("date"),
                "reportUrl": r["url"],
                "scope": r.get("title"),
                "source": "audit_reports",
            }
            for r in audits_bundle["reports"]
        ],
        "bounties": bounty_bundle["bounties"],
        "incidents": incidents,
        "opensource": {
            "repos": [{"url": u} for u in repos],
            "notes": [],
            "sources": [],
        },
        "governance": gov,
        "domains": domains,
        "sources": sources,
        "rawAuditDiscovery": audits_bundle["reports"],
    }
