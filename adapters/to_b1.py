"""确定性适配器：合并现有渗透报告／risk-run、活跃 URL/App Bug Bounty、公开外部 Web 审计与 SOC 2/ISO 27001 合规鉴证，生成 v0.10 `B1-operation.json`。"""
from __future__ import annotations

import copy
from pathlib import Path
import re
import sys
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parents[1] / "工作流" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from operation import (  # type: ignore  # noqa: E402
    ATTESTATION_ALLOWED_ASSETS,
    FULL_OPS_ATTESTATION_STANDARDS,
    SOC1_STANDARDS,
    allowed_services_for_attestation,
)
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
            "firm": str(run_doc.get("firm") or "Automated scan"),
            "date": date_raw,
            "url": str(run_doc.get("url") or "无"),
            "environment": str(run_doc.get("environment") or target),
            # 工具回执没有独立复核凭据，不能沿用人工终审类型。
            "report_kind": "automated_scan",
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
        # 供应链范围不再映射成业务资产，其他非法值保留给 schema 报错。
        covered_assets = [aid for aid in dict.fromkeys(b.get("covered_asset_ids") or []) if aid != "dependencies"]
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


def _normalize_attestations(raw_atts: list[dict[str, Any]], verified_date: str) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for idx, at in enumerate(raw_atts):
        if not isinstance(at, dict):
            continue
        std = str(at.get("standard") or "soc2_type1")
        trust_criteria = list(dict.fromkeys(at.get("trust_criteria") or ["security"]))
        opinion = str(at.get("opinion") or "unknown")
        vlevel = str(at.get("verification_level") or "public_disclosure_only")
        vdate = str(at.get("verified_date") or verified_date)[:10]
        if not DATE_RE.match(vdate):
            vdate = verified_date
        if std in SOC1_STANDARDS:
            covered_assets: list[str] = []
            covered_services: list[str] = []
        else:
            raw_assets = list(dict.fromkeys(at.get("covered_asset_ids") or ["ops", "backend"]))
            covered_assets = [x for x in raw_assets if x in ATTESTATION_ALLOWED_ASSETS]
            allowed_union: set[str] = set()
            for aid in covered_assets:
                allowed_union |= allowed_services_for_attestation({"trust_criteria": trust_criteria}, aid)
            raw_svcs = list(dict.fromkeys(at.get("covered_services") or sorted(allowed_union)))
            covered_services = [x for x in raw_svcs if x in allowed_union]
        out.append(
            {
                "id": f"AT{idx + 1:02d}",
                "standard": std,
                "trust_criteria": trust_criteria,
                "issuer": str(at.get("issuer") or "未公开"),
                "entity_scope": str(at.get("entity_scope") or "未公开"),
                "system_scope": str(at.get("system_scope") or "未公开"),
                "period_start": str(at.get("period_start") or "未公开"),
                "period_end": str(at.get("period_end") or "未公开"),
                "active": bool(at.get("active", True)),
                "opinion": opinion,
                "verification_level": vlevel,
                "covered_asset_ids": covered_assets,
                "covered_services": covered_services,
                "verified_date": vdate,
                "url": str(at.get("url") or "无"),
                "evidence": list(at.get("evidence") or ([str(at["url"])] if at.get("url") else ["file:attestations.json"])),
            }
        )
    return out


def _apply_attestation_coverage(b1: dict[str, Any], att: dict[str, Any]) -> None:
    if not att.get("active") or att["standard"] in SOC1_STANDARDS or att["opinion"] in ("adverse", "disclaimer"):
        return
    cov_assets = set(att.get("covered_asset_ids") or []) & ATTESTATION_ALLOWED_ASSETS
    if not cov_assets:
        return
    is_full_ops = (
        att["standard"] in FULL_OPS_ATTESTATION_STANDARDS
        and att["verification_level"] in ("full_report_reviewed", "bridge_or_letter_verified")
        and att["opinion"] == "unqualified"
    )
    criteria_str = "/".join(att.get("trust_criteria") or [])
    for asset in b1["assets"]:
        aid = asset["asset_id"]
        if aid not in cov_assets:
            continue
        allowed = allowed_services_for_attestation(att, aid) & set(att.get("covered_services") or [])
        target_status = "covered" if (aid == "ops" and is_full_ops) else "partial"
        for cell in asset["cells"]:
            svc = cell["service"]
            if svc not in allowed or cell["status"] == "na":
                continue
            if cell["status"] in ("unknown", "uncovered") or (cell["status"] == "partial" and target_status == "covered"):
                cell["status"] = target_status
                cell["sub_covered"] = 0
                cell["sub_total"] = 0
                at_ids = list(cell.get("attestation_ids") or [])
                if att["id"] not in at_ids:
                    at_ids.append(att["id"])
                cell["attestation_ids"] = at_ids
                evs = list(cell.get("evidence") or [])
                if att["url"] != "无" and att["url"] not in evs:
                    evs.append(att["url"])
                cell["evidence"] = evs
                note = f"合规鉴证 {att['id']}（{att['standard']}，{criteria_str}，{att['verification_level']}）覆盖 {aid}/{svc}"
                if cell.get("reason") and not str(cell["reason"]).startswith("待渗透报告"):
                    cell["reason"] = f"{cell['reason']}；{note}"
                else:
                    cell["reason"] = note


def build_b1_operation(
    *,
    base_b1: dict[str, Any] | None = None,
    risk_run: dict[str, Any] | None = None,
    bounties: list[dict[str, Any]] | None = None,
    external_audits: list[dict[str, Any]] | None = None,
    attestations: list[dict[str, Any]] | None = None,
    verified_date: str = "2026-12-03",
) -> dict[str, Any]:
    """合并现有渗透记录、活跃赏金计划、公开 Web 审计与 SOC 2/ISO 27001 鉴证，确定性输出 v0.10 B1-operation.json。"""
    if base_b1 is not None:
        # 仅转换传入的副本。旧覆盖记录无法证明上游版本或保障范围，保留原档供 I1 核查。
        b1 = copy.deepcopy(base_b1)
        b1["assets"] = [a for a in b1["assets"] if a["asset_id"] != "dependencies"]
        for program in b1.get("bounties", []):
            program["covered_asset_ids"] = [
                aid for aid in program.get("covered_asset_ids", []) if aid != "dependencies"
            ]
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

    norm_atts = _normalize_attestations(attestations or [], verified_date)
    if norm_atts:
        b1["attestations"] = norm_atts
        for att in norm_atts:
            _apply_attestation_coverage(b1, att)

    return b1
