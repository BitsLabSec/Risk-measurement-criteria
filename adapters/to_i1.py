"""确定性适配器：将 `collectors/offchain_intel.py` 或 `intel-puller` 输出转为 `I1-intelligence.json`。"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import sys
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parents[1] / "工作流" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from schema import INTEL_ITEMS, SUPPLY_ITEMS  # type: ignore  # noqa: E402

AUDIT_STALE_DAYS = 540


def _days_since(date_str: str | None, ref_iso: str | None) -> int | None:
    if not date_str:
        return None
    try:
        d = datetime.fromisoformat(date_str[:10]).replace(tzinfo=timezone.utc)
        ref = datetime.fromisoformat(ref_iso[:10]).replace(tzinfo=timezone.utc) if ref_iso else datetime.now(timezone.utc)
        return (ref - d).days
    except Exception:  # noqa: BLE001
        return None


def _source_url(intel: dict[str, Any], source_id: str) -> str | None:
    for s in intel.get("sources") or []:
        if isinstance(s, dict) and s.get("id") == source_id and s.get("url"):
            return str(s["url"])
    return None


def _valid_ev(urls: list[str | None]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for u in urls:
        s = str(u or "").strip()
        if s and (s.startswith(("http://", "https://", "file:", "cmd:", "tx:"))) and s not in seen:
            seen.add(s)
            out.append(s)
    return out


def convert_intel_to_i1(intel: dict[str, Any]) -> dict[str, Any]:
    """按照盘外情报评级标准 v0.2 固定 17 项顺序输出 schema 合法的 I1-intelligence.json。"""
    fetched_at = intel.get("fetchedAt")
    ident = intel.get("identity") or {}
    tvl = intel.get("tvl") or {}
    token = intel.get("token") or {}
    pools = intel.get("dexPools") or []
    investors = intel.get("investors") or []
    team = intel.get("team") or []
    audits = intel.get("audits") or []
    bounties = intel.get("bounties") or []
    incidents = intel.get("incidents") or []
    repos = ((intel.get("opensource") or {}).get("repos")) or []
    gov = intel.get("governance") or {}
    domains = intel.get("domains") or []

    # 若输入是 intel-puller 自带的 disclosure 评估卡片，优先保留其人工/浏览器核验结论作为补强参考
    pre_cards = {c.get("id"): c for c in ((intel.get("disclosure") or {}).get("cards") or []) if isinstance(c, dict)}

    flags: list[dict[str, str]] = []
    for f in intel.get("riskFlags") or []:
        if isinstance(f, dict) and f.get("code") and f.get("detail"):
            flags.append({"code": str(f["code"]), "detail": str(f["detail"])})

    website = ident.get("website")
    twitter = ident.get("twitter")
    communities = _valid_ev([ident.get("discord"), ident.get("telegram")])

    audit_urls = _valid_ev([a.get("reportUrl") for a in audits if isinstance(a, dict)])
    audit_dates = sorted([str(a["date"]) for a in audits if isinstance(a, dict) and a.get("date")], reverse=True)
    stale = False
    if audit_dates:
        age = _days_since(audit_dates[0], fetched_at)
        if age is not None and age > AUDIT_STALE_DAYS:
            stale = True
            flags.append({"code": "STALE_AUDIT", "detail": f"最近公开审计日期 {audit_dates[0]} 距核验日已超过 {AUDIT_STALE_DAYS} 天（{age} 天）。"})

    bounty_urls = _valid_ev([b.get("url") for b in bounties if isinstance(b, dict)])
    hacks_url = _source_url(intel, "hacks") or "https://defillama.com/hacks"
    if incidents and not any(x.get("code") == "ATTACK_HISTORY" for x in flags):
        flags.append(
            {
                "code": "ATTACK_HISTORY",
                "detail": "; ".join(f"{x.get('date', '?')} {x.get('title', 'Incident')}" for x in incidents[:5]),
            }
        )

    def _from_pre(item_id: str, status: str, reason: str, evidence: list[str]) -> dict[str, Any]:
        pc = pre_cards.get(item_id)
        if pc and pc.get("status") in ("conform", "partial", "nonconform", "not_applicable"):
            ev_list = _valid_ev([*(pc.get("links") or []), *evidence])
            return {
                "item_id": item_id,
                "status": pc["status"],
                "reason": str(pc.get("summary") or reason),
                "evidence": ev_list or evidence,
            }
        return {"item_id": item_id, "status": status, "reason": reason, "evidence": evidence}

    by_id: dict[str, dict[str, Any]] = {}
    by_id["I1"] = _from_pre(
        "I1",
        "conform" if website else "nonconform",
        f"官网可解析：{website}" if website else "未采集到有效官网 URL",
        _valid_ev([website]),
    )
    by_id["I2"] = _from_pre(
        "I2",
        "conform" if twitter else "nonconform",
        f"官方 X/Twitter：{twitter}" if twitter else "未确认官方 X/Twitter 账号",
        _valid_ev([twitter, website]),
    )
    by_id["I3"] = _from_pre(
        "I3",
        "conform" if communities else "nonconform",
        f"已确认社区入口：{', '.join(communities)}" if communities else "未发现已验证的官方 Discord/Telegram 社区入口",
        communities or _valid_ev([website]),
    )

    if audits:
        s1_st = "partial" if stale else "conform"
        s1_rs = (
            f"发现 {len(audits)} 份公开审计记录，但最近日期 {audit_dates[0]} 超过 {AUDIT_STALE_DAYS} 天窗口"
            if stale
            else f"已核验 {len(audits)} 份公开审计记录"
        )
    else:
        s1_st, s1_rs = "nonconform", "未索引到公开审计报告"
    by_id["S1"] = _from_pre("S1", s1_st, s1_rs, audit_urls or _valid_ev([website]))

    by_id["S2"] = _from_pre(
        "S2",
        "conform" if bounties else "nonconform",
        f"发现 {len(bounties)} 个 Bug Bounty / 安全赏金计划" if bounties else "未检索到活跃 Bug Bounty 或审计竞赛",
        bounty_urls or _valid_ev([website]),
    )

    hacks_ok = any(isinstance(s, dict) and s.get("id") == "hacks" and s.get("ok") for s in (intel.get("sources") or []))
    by_id["S3"] = _from_pre(
        "S3",
        "conform" if (hacks_ok or incidents) else "nonconform",
        (f"已检索 DefiLlama Hacks（匹配 {len(incidents)} 条历史事件，事件本身通过 ATTACK_HISTORY 披露，检索完成即符合）"
         if (hacks_ok or incidents)
         else "未完成公开安全事件库检索"),
        _valid_ev([hacks_url, *[x.get("url") for x in incidents if isinstance(x, dict)]]),
    )

    by_id["S4"] = _from_pre(
        "S4",
        "conform" if team else "nonconform",
        f"已识别 {len(team)} 位团队／管理成员" if team else "公开渠道未确认明确责任主体／管理者成员列表",
        _valid_ev([website, *[u for t in team if isinstance(t, dict) for u in (t.get("links") or [])]]),
    )
    by_id["S5"] = _from_pre(
        "S5",
        "conform" if investors else "nonconform",
        f"已核验投资方：{', '.join(str(i.get('name')) for i in investors[:6])}" if investors else "未取得可核验的机构投资方披露",
        _valid_ev([website]),
    )

    tvl_val = tvl.get("usd")
    by_id["M1"] = _from_pre(
        "M1",
        "conform" if tvl_val is not None else "nonconform",
        f"DefiLlama 当前协议 TVL 为 ${tvl_val:,.2f}" if isinstance(tvl_val, (int, float)) else "未读取到协议 TVL 数据",
        _valid_ev([_source_url(intel, "defillama")]),
    )

    px, mcap = token.get("priceUsd"), token.get("marketCapUsd")
    if px is not None and mcap is not None:
        m2_st, m2_rs = "conform", f"已采集代币价格 ${px} 与市值 ${mcap:,.0f}"
    elif px is not None:
        m2_st, m2_rs = "partial", f"已采集代币价格 ${px}，缺少完整市值数据"
    else:
        m2_st, m2_rs = "nonconform", "未采集到代币价格与市值数据"
    by_id["M2"] = _from_pre("M2", m2_st, m2_rs, _valid_ev([_source_url(intel, "coingecko")]))

    by_id["M3"] = _from_pre(
        "M3",
        "conform" if pools else "nonconform",
        f"已确认 {len(pools)} 个主要 DEX 交易对池" if pools else "未发现主要 DEX 流动性池",
        _valid_ev([p.get("url") for p in pools if isinstance(p, dict)] + [_source_url(intel, "dexscreener")]),
    )

    space = gov.get("snapshotSpace")
    gov_ok = any(isinstance(s, dict) and s.get("id") == "governance" and s.get("ok") for s in (intel.get("sources") or []))
    if space:
        g1_st, g1_rs = "conform", f"已核验治理空间：{space}"
    elif gov.get("isDao") is False and gov_ok:
        g1_st, g1_rs = "nonconform", "未定位到公开的 Snapshot／Tally 治理空间"
    else:
        g1_st, g1_rs = "nonconform", "未检索到公开治理空间"
    by_id["G1"] = _from_pre("G1", g1_st, g1_rs, _valid_ev([_source_url(intel, "governance"), website]))

    by_id["A1"] = _from_pre(
        "A1",
        "conform" if domains else "nonconform",
        f"通过证书透明度／被动 DNS 枚举 {len(domains)} 个域名/子域" if domains else "未枚举到子域资产",
        _valid_ev([_source_url(intel, "crtsh"), website]),
    )

    repo_urls = _valid_ev([r.get("url") for r in repos if isinstance(r, dict)])
    by_id["A2"] = _from_pre(
        "A2",
        "conform" if repo_urls else "nonconform",
        f"已识别 {len(repo_urls)} 个公开代码仓库" if repo_urls else "未识别出公开开源仓库",
        repo_urls,
    )

    # supply 是按 SC1–SC3 编号索引的核验结论。只接收有针对性的证据，官网或旧 B1 状态不可补位。
    supply = intel.get("supply") or {}
    supply_ids = {key for key, _, _ in SUPPLY_ITEMS}
    for iid, _, label in SUPPLY_ITEMS:
        row = supply.get(iid) or {}
        evidence = _valid_ev(row.get("evidence") or [])
        reason = str(row.get("reason") or "").strip()
        status = row.get("status", "nonconform")
        if status not in ("conform", "partial", "nonconform", "not_applicable"):
            raise ValueError(f"{iid} 的供应链状态无效")
        if status != "nonconform" and (not evidence or not reason):
            raise ValueError(f"{iid} 必须提供独立依据与证据")
        by_id[iid] = {
            "item_id": iid, "status": status, "evidence": evidence,
            **({"reason_en": row["reason_en"]} if row.get("reason_en") else {}),
            "reason": reason or f"采集结果未提供{label}的可核实资料，技术安全性未知。",
        }

    # 按 schema 排序，缺证的供应链项仍保留在分母。
    ordered = []
    for iid, _, _ in INTEL_ITEMS:
        item = by_id[iid]
        if not item["evidence"] and website and iid not in supply_ids:
            item["evidence"] = [website]
        ordered.append(item)

    dedup_flags: list[dict[str, str]] = []
    seen_codes: set[tuple[str, str]] = set()
    for fl in flags:
        key = (fl["code"], fl["detail"])
        if key not in seen_codes:
            seen_codes.add(key)
            dedup_flags.append(fl)

    return {"items": ordered, "operator_flags": dedup_flags}
