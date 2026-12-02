"""确定性适配器：合并现有渗透报告／risk-run、活跃 URL/App Bug Bounty 与公开外部 Web 审计，生成 v0.8 `B1-operation.json`。"""
from __future__ import annotations

import copy
from pathlib import Path
import re
import sys
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parents[1] / "工作流" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from schema import BLANK, OPERATION_ASSETS, OPERATION_SERVICES  # type: ignore  # noqa: E402

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# 关键验证项 ID 模式与所需赏金资产/服务权限映射；privileged/ops 不因赏金存在自动通过
CRITICAL_CHECK_REQUIREMENTS = [
    (re.compile(r"wallet|intent|sign", re.I), {"frontend", "plugin", "app", "sdk"}, "signing"),
    (re.compile(r"submit|tx|transaction", re.I), {"frontend", "plugin", "app", "api", "sdk"}, "transaction"),
    (re.compile(r"account|auth|session", re.I), {"frontend", "api", "backend", "app", "plugin"}, "auth"),
    (re.compile(r"served-state|consistency|reconcil", re.I), {"frontend", "api"}, "business"),
    (re.compile(r"privileged|production-control|deploy", re.I), {"ops"}, "privileged"),
]


def _empty_b1_skeleton() -> dict[str, Any]:
    assets = []
    for asset_id, _, default_w in OPERATION_ASSETS:
        cells = [
            {
                "service": svc_id,
                "status": "unknown",
                "sub_covered": 0,
                "sub_total": 0,
                "reason": "待渗透报告或已核验赏金映射",
                "report_ids": [],
                "evidence": [],
            }
            for svc_id, _ in OPERATION_SERVICES
        ]
        assets.append(
            {
                "asset_id": asset_id,
                "weight": default_w,
                "weight_basis": "默认",
                "scope": "无",
                "cells": cells,
            }
        )
    return {
        "reports": [],
        "bounties": [],
        "assets": assets,
        "critical_checks": [],
        "findings": [],
    }


def _from_risk_run(run_doc: dict[str, Any], verified_date: str) -> dict[str, Any]:
    """把 `RISK_Inf/risk-pentest-toolkit` 的 risk-run.json 转化为基础 B1 结构，保留真实发现与未覆盖状态。"""
    b1 = _empty_b1_skeleton()
    target = str(run_doc.get("target") or run_doc.get("project") or "External Web/API Target")
    date_raw = str(run_doc.get("date") or verified_date)[:10]
    if not DATE_RE.match(date_raw):
        date_raw = verified_date
    b1["reports"].append(
        {
            "id": "PT01",
            "title": str(run_doc.get("title") or f"{target} Penetration Test Run"),
            "firm": str(run_doc.get("firm") or "BitsLab Security"),
            "date": date_raw,
            "url": str(run_doc.get("url") or "无"),
            "environment": str(run_doc.get("environment") or target),
            "report_kind": "internal_pentest",
        }
    )
    for idx, f in enumerate(run_doc.get("findings") or []):
        if not isinstance(f, dict):
            continue
        sev = str(f.get("severity") or "informational").lower()
        if sev not in ("critical", "high", "medium", "low", "informational"):
            sev = "informational"
        b1["findings"].append(
            {
                "report_id": "PT01",
                "finding_id": str(f.get("id") or f"F-{idx + 1}"),
                "title": str(f.get("title") or f"Finding {idx + 1}"),
                "severity": sev,
                "retained": bool(f.get("retained", True)),
                "centralization_only": bool(f.get("centralization_only", False)),
                "evidence": [str(e) for e in (f.get("evidence") or []) if isinstance(e, str) and not e.startswith(BLANK)],
            }
        )
    if not b1["critical_checks"]:
        b1["critical_checks"].append(
            {
                "id": "wallet-intent",
                "label": "签名/交易与业务意图绑定",
                "applicable": True,
                "status": "unknown",
                "reason": "risk-run 未包含签名交易阶段记录",
                "report_ids": [],
                "evidence": [],
            }
        )
    return b1


def _normalize_bounties(raw_bounties: list[dict[str, Any]], verified_date: str) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for idx, b in enumerate(raw_bounties):
        if not isinstance(b, dict):
            continue
        bid = f"BB{idx + 1:02d}"
        scope_kind = str(b.get("scope_kind") or "smart_contract_only")
        covered_assets = list(dict.fromkeys(b.get("covered_asset_ids") or []))
        covered_services = list(dict.fromkeys(b.get("covered_services") or []))
        if scope_kind == "smart_contract_only":
            covered_assets = [x for x in covered_assets if x not in ("api", "app", "plugin", "frontend", "hardware", "backend", "ops")]
            if not covered_assets:
                covered_services = []
        vdate = str(b.get("verified_date") or verified_date)[:10]
        if not DATE_RE.match(vdate):
            vdate = verified_date
        out.append(
            {
                "id": bid,
                "platform": str(b.get("platform") or "Official"),
                "title": str(b.get("title") or f"{b.get('platform', 'Bounty')} Program"),
                "url": str(b.get("url") or "无"),
                "active": bool(b.get("active", True)),
                "scope_kind": scope_kind,
                "max_reward_usd": float(b.get("max_reward_usd") or 0),
                "in_scope_targets": list(b.get("in_scope_targets") or [str(b.get("url") or "未披露")]),
                "out_of_scope": list(b.get("out_of_scope") or []),
                "covered_asset_ids": covered_assets,
                "covered_services": covered_services,
                "verified_date": vdate,
                "evidence": list(b.get("evidence") or ([str(b["url"])] if b.get("url") else ["file:bounty-scope.json"])),
            }
        )
    return out


def _matches_critical_check(check_id: str, bounty: dict[str, Any]) -> bool:
    if not bounty.get("active") or bounty.get("scope_kind") == "smart_contract_only":
        return False
    b_assets = set(bounty.get("covered_asset_ids") or [])
    b_services = set(bounty.get("covered_services") or [])
    for pat, req_assets, req_service in CRITICAL_CHECK_REQUIREMENTS:
        if pat.search(check_id):
            return bool(b_assets & req_assets) and req_service in b_services
    return False


def _merge_external_web_audits(
    b1: dict[str, Any],
    audits: list[dict[str, Any]],
    verified_date: str,
) -> None:
    existing_urls = {r.get("url") for r in b1["reports"]}
    next_idx = len(b1["reports"]) + 1
    for a in audits:
        if not isinstance(a, dict):
            continue
        rkind = a.get("report_kind") or a.get("type")
        if rkind not in ("external_web_audit", "external_pentest"):
            continue
        url = str(a.get("url") or a.get("reportUrl") or "无")
        if url != "无" and url in existing_urls:
            continue
        rid = f"PT{next_idx:02d}"
        next_idx += 1
        existing_urls.add(url)
        dt = str(a.get("date") or verified_date)[:10]
        if not DATE_RE.match(dt):
            dt = verified_date
        b1["reports"].append(
            {
                "id": rid,
                "title": str(a.get("title") or a.get("scope") or "External Web/App Audit"),
                "firm": str(a.get("firm") or "External Auditor"),
                "date": dt,
                "url": url,
                "environment": str(a.get("environment") or a.get("scope_hint") or "Published Web/App scope"),
                "report_kind": "external_web_audit" if rkind == "external_web_audit" else "external_pentest",
            }
        )
        cov_assets = set(a.get("covered_asset_ids") or [])
        cov_services = set(a.get("covered_services") or [])
        if not (cov_assets and cov_services):
            continue
        for asset in b1["assets"]:
            if asset["asset_id"] not in cov_assets:
                continue
            for cell in asset["cells"]:
                if cell["service"] not in cov_services:
                    continue
                if cell["status"] in ("uncovered", "partial"):
                    cell["status"] = "covered"
                    cell["sub_covered"] = 0
                    cell["sub_total"] = 0
                    rids = list(cell.get("report_ids") or [])
                    if rid not in rids:
                        rids.append(rid)
                    cell["report_ids"] = rids
                    evs = list(cell.get("evidence") or [])
                    if url != "无" and url not in evs:
                        evs.append(url)
                    cell["evidence"] = evs
                    cell["reason"] = f"{cell['reason']}；并经外部 Web/应用审计 {rid}（{a.get('firm', '')}）明确覆盖"


def build_b1_operation(
    *,
    base_b1: dict[str, Any] | None = None,
    risk_run: dict[str, Any] | None = None,
    bounties: list[dict[str, Any]] | None = None,
    external_audits: list[dict[str, Any]] | None = None,
    verified_date: str = "2026-12-02",
) -> dict[str, Any]:
    """合并现有渗透记录、活跃赏金计划与公开 Web 审计，确定性输出 v0.8 B1-operation.json。"""
    if base_b1 is not None:
        b1 = copy.deepcopy(base_b1)
    elif risk_run is not None:
        b1 = _from_risk_run(risk_run, verified_date)
    else:
        b1 = _empty_b1_skeleton()

    if external_audits:
        _merge_external_web_audits(b1, external_audits, verified_date)

    norm_bounties = _normalize_bounties(bounties or [], verified_date)
    if norm_bounties:
        b1["bounties"] = norm_bounties
        for bounty in norm_bounties:
            if not bounty["active"] or bounty["scope_kind"] == "smart_contract_only":
                continue
            b_assets = set(bounty["covered_asset_ids"])
            b_services = set(bounty["covered_services"])
            if not (b_assets and b_services):
                continue
            targets_preview = ", ".join(bounty["in_scope_targets"][:3])
            for asset in b1["assets"]:
                if asset["asset_id"] not in b_assets:
                    continue
                for cell in asset["cells"]:
                    if cell["service"] not in b_services:
                        continue
                    # 仅提升先前因未测试而为 uncovered/partial 的适用格子；不改写 na 与 unknown
                    if cell["status"] in ("uncovered", "partial"):
                        cell["status"] = "covered"
                        cell["sub_covered"] = 0
                        cell["sub_total"] = 0
                        bids = list(cell.get("bounty_ids") or [])
                        if bounty["id"] not in bids:
                            bids.append(bounty["id"])
                        cell["bounty_ids"] = bids
                        evs = list(cell.get("evidence") or [])
                        if bounty["url"] != "无" and bounty["url"] not in evs:
                            evs.append(bounty["url"])
                        cell["evidence"] = evs
                        note = f"活跃赏金 {bounty['id']}（{bounty['platform']}）明确将 {targets_preview} 纳入 {asset['asset_id']}/{cell['service']} 赏金范围"
                        cell["reason"] = f"{cell['reason']}；{note}" if cell.get("reason") else note

            for kc in b1.get("critical_checks", []):
                if kc.get("applicable") and kc.get("status") in ("uncovered", "partial") and _matches_critical_check(kc["id"], bounty):
                    kc["status"] = "covered"
                    bids = list(kc.get("bounty_ids") or [])
                    if bounty["id"] not in bids:
                        bids.append(bounty["id"])
                    kc["bounty_ids"] = bids
                    evs = list(kc.get("evidence") or [])
                    if bounty["url"] != "无" and bounty["url"] not in evs:
                        evs.append(bounty["url"])
                    kc["evidence"] = evs
                    kc["reason"] = f"{kc.get('reason', '')}；活跃赏金 {bounty['id']}（{bounty['platform']}）明确覆盖相关交互域名与奖励范围".lstrip("；")

    return b1
