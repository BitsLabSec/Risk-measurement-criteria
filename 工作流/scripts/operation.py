# -*- coding: utf-8 -*-
"""业务攻防（B1）和盘外情报（I1）的校验与计分。

规则依据：
- 业务攻防评级标准 v0.11：八类资产 × 六项安全服务；S = min(C, G, R)；unknown 暂按 N/A（第 5.3 节，临时规则）；
  支持活跃且范围明确覆盖对应资产/服务的 Bug Bounty 计划与公开第三方 Web/应用安全审计（第 5.4 节），
  以及经核验标准变体、AICPA Trust Services Criteria 与核验深度的第三方合规鉴证（第 5.5 节：SOC 2 各变体 / ISO 27001）。
- 盘外情报评级标准 v0.3：17 个固定小项，O = 得分 ÷ (2 × 适用项数) × 100。
所有分数按精确分数（Fraction）计算。
"""
from datetime import date
from fractions import Fraction
import re

from schema import CELL_STATUS, INTEL_ITEMS, OPERATION_ASSETS, OPERATION_SERVICES

OPERATION_VERSION = "0.11"
INTEL_VERSION = "0.3"
SEVERITY_CAP = {"critical": 0, "high": 49, "medium": 79, "low": 94}
CRITICAL_CAP = 59
INTEL_POINTS = {"conform": 2, "partial": 1, "nonconform": 0}
NON_CONTRACT_ASSETS = {"api", "app", "plugin", "frontend", "hardware", "backend", "ops"}
CANONICAL_COVERAGE_SOURCES = ("pentest", "automated_scan", "external_audit", "bug_bounty", "compliance_attestation")

ATTESTATION_ALLOWED_ASSETS = {"ops", "backend"}
SOC1_STANDARDS = {"soc1_type1", "soc1_type2"}
PARTIAL_ONLY_ATTESTATION_STANDARDS = {"soc2_type1", "soc2_plus_type1", "soc3"}
FULL_OPS_ATTESTATION_STANDARDS = {"soc2_type2", "soc2_plus_type2", "iso27001"}
TSC_SERVICE_MAP = {
    "security": {"auth", "privileged"},
    "availability": {"resilience"},
    "processing_integrity": {"business"},
    "confidentiality": set(),
    "privacy": set(),
}
CRITICAL_ATTESTATION_RE = re.compile(r"privileged|production-control|deploy", re.I)


def allowed_services_for_attestation(att, asset_id):
    """按鉴证的 Trust Services Criteria 与资产类型返回可合法映射的安全服务集合。"""
    if asset_id not in ATTESTATION_ALLOWED_ASSETS:
        return set()
    allowed = set()
    for tc in (att.get("trust_criteria") or []):
        allowed |= TSC_SERVICE_MAP.get(tc, set())
    if asset_id != "backend":
        allowed.discard("business")
    return allowed


def _can_support_full_covered(att, asset_id):
    return (
        asset_id == "ops"
        and att.get("active") is True
        and att.get("standard") in FULL_OPS_ATTESTATION_STANDARDS
        and att.get("verification_level") in ("full_report_reviewed", "bridge_or_letter_verified")
        and att.get("opinion") == "unqualified"
    )


def _validate_attestation_refs(ctx, f, path, item, asset_id, service, att_map, report_map):
    aids = item.get("attestation_ids") or []
    if not aids:
        return
    if asset_id not in ATTESTATION_ALLOWED_ASSETS:
        ctx.err(f, path + ".attestation_ids",
                "第三方合规鉴证（SOC 2 / ISO 27001）仅允许用于 ops 或 backend，禁止跨界用于 %s" % asset_id)
        return
    if service in ("signing", "transaction"):
        ctx.err(f, path + ".attestation_ids",
                "第三方合规鉴证不可用于 %s（Web3 签名绑定与交易提交仍需实测或专项审计）" % service)
        return
    can_full = False
    for aid in aids:
        att = att_map.get(aid)
        if not att:
            continue
        std = att.get("standard")
        if std in SOC1_STANDARDS:
            ctx.err(f, path + ".attestation_ids",
                    "鉴证 %s 为 %s（ICFR 财务报告内控），严禁用于业务攻防矩阵" % (aid, std))
            continue
        if att.get("active") is not True:
            ctx.err(f, path + ".attestation_ids", "引用的鉴证 %s 已失效，不能作为覆盖依据" % aid)
        opinion = att.get("opinion")
        if opinion in ("adverse", "disclaimer"):
            ctx.err(f, path + ".attestation_ids",
                    "鉴证 %s 结论意见为 %s，不能作为正面覆盖依据" % (aid, opinion))
        if asset_id not in (att.get("covered_asset_ids") or []):
            ctx.err(f, path + ".attestation_ids", "鉴证 %s 未声明覆盖资产 %s" % (aid, asset_id))
        if service not in (att.get("covered_services") or []):
            ctx.err(f, path + ".attestation_ids", "鉴证 %s 未声明覆盖服务 %s" % (aid, service))
        allowed_svcs = allowed_services_for_attestation(att, asset_id)
        if service not in allowed_svcs:
            ctx.err(f, path + ".attestation_ids",
                    "鉴证 %s 的 Trust Services Criteria（%s）不支持 %s/%s"
                    % (aid, ", ".join(att.get("trust_criteria") or []), asset_id, service))
        if _can_support_full_covered(att, asset_id) and service in allowed_svcs:
            can_full = True
    has_independent_covered = bool(item.get("bounty_ids")) or any(
        (report_map.get(r) or {}).get("report_kind") == "external_web_audit"
        for r in (item.get("report_ids") or [])
    )
    if item.get("status") == "covered" and not has_independent_covered and not can_full:
        ctx.err(f, path + ".status",
                "该处仅依赖合规鉴证，因属 %s、Type I / SOC 3、非无保留意见或仅公开披露，最高封顶为 partial" % asset_id)

ASSET_LABEL = {a: l for a, l, _ in OPERATION_ASSETS}
SERVICE_LABEL = dict(OPERATION_SERVICES)
INTEL_LABEL = {i: l for i, _, l in INTEL_ITEMS}
INTEL_GROUP = {i: g for i, g, _ in INTEL_ITEMS}
SUPPLY_IDS = {i for i, group in INTEL_GROUP.items() if group == "supply"}


def exact(x):
    return None if x is None else str(Fraction(x))


# ---------------------------------------------------------------- 校验

def validate(data, ctx, is_blank):
    b1 = data.get("B1-operation.json")
    if isinstance(b1, dict):
        f = "B1-operation.json"
        bounty_map = {}
        for bi, b in enumerate(b1.get("bounties", []) or []):
            if not isinstance(b, dict):
                continue
            bid = b.get("id")
            if isinstance(bid, str):
                bounty_map[bid] = b
            if b.get("scope_kind") == "smart_contract_only":
                bad = [aid for aid in (b.get("covered_asset_ids") or []) if aid in NON_CONTRACT_ASSETS]
                if bad:
                    ctx.err(f, "$.bounties[%d].covered_asset_ids" % bi,
                            "smart_contract_only 赏金不可声明覆盖非合约业务资产：%s" % ", ".join(bad))
        report_map = {r["id"]: r for r in (b1.get("reports") or []) if isinstance(r, dict) and isinstance(r.get("id"), str)}
        for i, finding in enumerate(b1.get("findings") or []):
            if not isinstance(finding, dict):
                continue
            try:
                scan_decision(finding, report_map.get(finding.get("report_id"), {}))
            except ValueError as exc:
                ctx.err(f, "$.findings[%d].review" % i, str(exc))
        att_map = {}
        for ai, at in enumerate(b1.get("attestations", []) or []):
            if not isinstance(at, dict):
                continue
            aid = at.get("id")
            if isinstance(aid, str):
                att_map[aid] = at
            std = at.get("standard")
            cov_assets = at.get("covered_asset_ids") or []
            cov_svcs = at.get("covered_services") or []
            if std in SOC1_STANDARDS and (cov_assets or cov_svcs):
                ctx.err(f, "$.attestations[%d].covered_asset_ids" % ai,
                        "%s 为 ICFR 财务报告内控鉴证，不可声明覆盖业务攻防资产或服务" % std)
            bad_assets = [x for x in cov_assets if x not in ATTESTATION_ALLOWED_ASSETS]
            if bad_assets:
                ctx.err(f, "$.attestations[%d].covered_asset_ids" % ai,
                        "合规鉴证仅允许覆盖 ops 或 backend，禁止覆盖：%s" % ", ".join(bad_assets))
            bad_svcs = [x for x in cov_svcs if x in ("signing", "transaction")]
            if bad_svcs:
                ctx.err(f, "$.attestations[%d].covered_services" % ai,
                        "合规鉴证禁止声明覆盖：%s" % ", ".join(bad_svcs))
            if "business" in cov_svcs and "backend" not in cov_assets:
                ctx.err(f, "$.attestations[%d].covered_services" % ai,
                        "仅 backend + processing_integrity 可映射 business 服务")
        want = [a for a, _, _ in OPERATION_ASSETS]
        got = [a.get("asset_id") for a in b1.get("assets", []) if isinstance(a, dict)]
        if got != want:
            ctx.err(f, "$.assets", "八类资产必须按固定顺序列全：%s（现在是 %s）" % (want, got))
        svcs = [x for x, _ in OPERATION_SERVICES]
        for i, a in enumerate(b1.get("assets", [])):
            if not isinstance(a, dict):
                continue
            cs = [c.get("service") for c in a.get("cells", []) if isinstance(c, dict)]
            if cs != svcs:
                ctx.err(f, "$.assets[%d].cells" % i, "六项安全服务必须按固定顺序列全：%s（现在是 %s）" % (svcs, cs))
            if a.get("weight") != dict((x, w) for x, _, w in OPERATION_ASSETS).get(a.get("asset_id")) \
                    and str(a.get("weight_basis", "")).strip() in ("", "默认"):
                ctx.err(f, "$.assets[%d].weight_basis" % i, "改了默认权重，要写依据")
            for j, c in enumerate(a.get("cells", [])):
                if not isinstance(c, dict):
                    continue
                p = "$.assets[%d].cells[%d]" % (i, j)
                sc, st_ = c.get("sub_covered"), c.get("sub_total")
                if isinstance(sc, int) and isinstance(st_, int):
                    if st_ == 0 and sc != 0:
                        ctx.err(f, p, "不拆子项时 sub_covered 和 sub_total 都填 0")
                    if st_ > 0 and (c.get("status") != "partial" or sc > st_):
                        ctx.err(f, p, "只有 partial 才拆子项，且 sub_covered 不能大于 sub_total")
                has_reports = bool(c.get("report_ids"))
                has_bounties = bool(c.get("bounty_ids"))
                has_atts = bool(c.get("attestation_ids"))
                if c.get("status") in ("covered", "partial") and not (has_reports or has_bounties or has_atts):
                    ctx.err(f, p + ".report_ids", "covered／partial 要写依据的报告 ID、活跃赏金 ID 或合规鉴证 ID")
                _validate_attestation_refs(
                    ctx, f, p, c, a.get("asset_id"), c.get("service"),
                    att_map, report_map,
                )
                for bid in (c.get("bounty_ids") or []):
                    b = bounty_map.get(bid)
                    if not b:
                        continue
                    if b.get("active") is not True:
                        ctx.err(f, p + ".bounty_ids", "引用的赏金 %s 非活跃状态，不能作为覆盖依据" % bid)
                    if b.get("scope_kind") == "smart_contract_only":
                        ctx.err(f, p + ".bounty_ids", "引用的赏金 %s 仅覆盖智能合约，不能用于业务攻防格子" % bid)
                    if a.get("asset_id") not in (b.get("covered_asset_ids") or []):
                        ctx.err(f, p + ".bounty_ids", "赏金 %s 未覆盖资产 %s" % (bid, a.get("asset_id")))
                    if c.get("service") not in (b.get("covered_services") or []):
                        ctx.err(f, p + ".bounty_ids", "赏金 %s 未覆盖服务 %s" % (bid, c.get("service")))
        seen = set()
        for ki, k in enumerate(b1.get("critical_checks", [])):
            if isinstance(k, dict):
                kp = "$.critical_checks[%d]" % ki
                if k.get("id") in seen:
                    ctx.err(f, kp + ".id", "关键验证项 ID 重复")
                seen.add(k.get("id"))
                if k.get("applicable") is False and k.get("status") != "na":
                    ctx.err(f, kp + ".status", "不适用的关键验证项，status 填 na")
                if k.get("applicable") is True and k.get("status") in ("covered", "partial") \
                        and not (k.get("report_ids") or k.get("bounty_ids") or k.get("attestation_ids")):
                    ctx.err(f, kp + ".report_ids", "已覆盖的关键验证项要写依据的报告 ID、活跃赏金 ID 或合规鉴证 ID")
                if k.get("attestation_ids"):
                    kid = str(k.get("id") or "")
                    if not CRITICAL_ATTESTATION_RE.search(kid):
                        ctx.err(f, kp + ".attestation_ids",
                                "关键验证项 %s 涉及客户端/交易/业务口径，禁止使用合规鉴证支撑" % kid)
                    else:
                        _validate_attestation_refs(
                            ctx, f, kp, k, "ops", "privileged", att_map,
                            report_map,
                        )
                for bid in (k.get("bounty_ids") or []):
                    b = bounty_map.get(bid)
                    if not b:
                        continue
                    if b.get("active") is not True:
                        ctx.err(f, kp + ".bounty_ids", "引用的赏金 %s 非活跃状态，不能作为覆盖依据" % bid)
                    if b.get("scope_kind") == "smart_contract_only":
                        ctx.err(f, kp + ".bounty_ids", "引用的赏金 %s 仅覆盖智能合约，不能用于关键验证项" % bid)
    i1 = data.get("I1-intelligence.json")
    if isinstance(i1, dict):
        want = [i for i, _, _ in INTEL_ITEMS]
        got = [x.get("item_id") for x in i1.get("items", []) if isinstance(x, dict)]
        if got != want:
            ctx.err("I1-intelligence.json", "$.items", "17 个小项必须按固定顺序列全：%s（现在是 %s）" % (want, got))

        for message in supply_issues(i1.get("items", [])):
            ctx.err("I1-intelligence.json", "$.items", message)


def supply_issues(items):
    """对 I1 录入和直接计分统一检查依据，禁止只把缺证项从供应链分母中剔除。"""
    rows = [x for x in items if isinstance(x, dict) and str(x.get("item_id")) in SUPPLY_IDS]
    excluded = sum(x.get("status") == "not_applicable" for x in rows)
    if 0 < excluded < len(rows):
        yield "供应链三项必须同时适用或同时有据不适用"
    for item in rows:
        sid = item["item_id"]
        if not str(item.get("reason") or "").strip():
            yield "%s 必须说明依据或缺口" % sid
        if item.get("status") != "nonconform" and not item.get("evidence"):
            yield "%s 的符合、部分符合或不适用判定必须附证据" % sid


# ---------------------------------------------------------------- 业务攻防计分

def cell_value(c):
    if c["status"] == "covered":
        return Fraction(1)
    if c["status"] == "uncovered":
        return Fraction(0)
    if c["status"] == "partial":
        return Fraction(c["sub_covered"], c["sub_total"]) if c["sub_total"] > 0 else Fraction(1, 2)
    return None  # unknown、na：不计入分母


def cell_coverage_sources(item, report_map):
    found = set()
    for rid in (item.get("report_ids") or []):
        rep = report_map.get(rid) or {}
        if rep.get("report_kind") == "automated_scan":
            found.add("automated_scan")
        elif rep.get("report_kind") == "external_web_audit":
            found.add("external_audit")
        else:
            found.add("pentest")
    if item.get("bounty_ids"):
        found.add("bug_bounty")
    if item.get("attestation_ids"):
        found.add("compliance_attestation")
    return [src for src in CANONICAL_COVERAGE_SOURCES if src in found]


def scan_decision(finding, report):
    """核验自动扫描 High/Critical 的计分依据，返回原始、暂评或独立复核等级。

    缺少结论返回 None，不能将缺证视为无风险。文档审阅只允许明确暂评 Medium，
    不提供自动降档。独立复核必须另附可定位的材料，原始等级保留在输入中。
    """
    severity = finding.get("severity")
    review = finding.get("review")
    if report.get("report_kind") != "automated_scan" or severity not in ("high", "critical"):
        if review is not None:
            raise ValueError("仅自动扫描的 High/Critical 可以填写扫描复核记录")
        return severity
    if review is None:
        return None
    fields = ("reviewer", "date", "reference", "reason", "reason_en", "basis", "severity")
    if not isinstance(review, dict) or not all(isinstance(review.get(k), str) and review[k].strip() for k in fields):
        raise ValueError("扫描复核缺少人员、日期、证据、等级或双语判定理由")
    if date.fromisoformat(review["date"]) < date.fromisoformat(report["date"]):
        raise ValueError("复核日期早于扫描日期")
    basis, effective = review["basis"], review["severity"]
    ref = review["reference"].strip().split("#")[0]
    if not ref.startswith(("https://", "file:")) or ref in {"file:", "https://"}:
        raise ValueError("复核须引用可定位的文件或 HTTPS 记录")
    if basis == "independent":
        if ref == report.get("url", "").split("#")[0] or effective not in SEVERITY_CAP:
            raise ValueError("独立复核必须引用独立证据并确认计分等级")
    elif basis != "document" or effective != "medium":
        raise ValueError("仅凭文档无法确认高危或严重，暂评 Medium 必须明确说明依据")
    return effective


def score_operation(b1, *, version=OPERATION_VERSION):
    """按经校验的资产行计分。历史复算须显式给出原版本，防止旧行在新分母中被重复使用。"""
    if version not in {OPERATION_VERSION, "0.10", "0.7", "0.8", "0.9"}:
        raise ValueError("不支持的业务攻防规则版本")
    if version in {OPERATION_VERSION, "0.10"} and any(a["asset_id"] == "dependencies" for a in b1["assets"]):
        raise ValueError("当前 B1 不接收 dependencies 行，请先按现行标准迁移并单独评估 Supply")
    report_map = {r["id"]: r for r in (b1.get("reports") or []) if isinstance(r, dict) and "id" in r}
    counts = {k: 0 for k in CELL_STATUS}
    rows, total_w, acc = [], 0, Fraction(0)
    for a in b1["assets"]:
        vals = []
        cells = []
        for c in a["cells"]:
            counts[c["status"]] += 1
            v = cell_value(c)
            cells.append(dict(c, value=v, coverage_sources=cell_coverage_sources(c, report_map)))
            if v is not None:
                vals.append(v)
        rate = sum(vals) / len(vals) if vals else None
        if rate is not None:
            total_w += a["weight"]
            acc += a["weight"] * rate
        rows.append({"asset_id": a["asset_id"], "weight": a["weight"], "weight_basis": a["weight_basis"],
                     "scope": a["scope"], "applicable": len(vals), "rate": rate, "cells": cells})
    coverage = 100 * acc / total_w if total_w else None

    triggers, skipped = [], []
    for k in b1["critical_checks"]:
        if not k["applicable"] or k["status"] == "na":
            continue
        if k["status"] == "unknown":
            skipped.append(k["id"])  # 临时规则：未知的关键项跳过
        elif k["status"] in ("uncovered", "partial"):
            triggers.append(k["id"])
    gate = CRITICAL_CAP if triggers else 100

    cap, capping, central, pending = 100, [], [], []
    provisional = False
    for x in b1["findings"]:
        if not x["retained"]:
            continue
        if x["centralization_only"]:
            central.append(x)
            continue
        report = report_map.get(x.get("report_id"), {})
        effective = scan_decision(x, report) if version == OPERATION_VERSION else x["severity"]
        if effective is None:
            pending.append(x)
            continue
        if report.get("report_kind") == "automated_scan" and version == OPERATION_VERSION:
            # 保留来源等级，以独立字段输出暂评结论，禁止覆盖原发现或推断已整改。
            x = dict(x, source_severity=x["severity"], severity=effective)
            provisional |= (x.get("review") or {}).get("basis") == "document"
        c = SEVERITY_CAP.get(effective, 100)
        if c < 100:
            capping.append(x)
            cap = min(cap, c)
    if pending:
        cap = None
    if coverage is None or pending:
        status, final = "incomplete", None
    else:
        status, final = "rated", min(coverage, Fraction(gate), Fraction(cap))
    return {"rule_version": version, "status": status, "final": final, "coverage": coverage,
            "gate": gate, "gate_triggers": triggers, "gate_skipped_unknown": skipped,
            "cap": cap, "capping": capping, "centralization": central,
            "pending": pending, "provisional": provisional,
            "bounties": list(b1.get("bounties") or []),
            "attestations": list(b1.get("attestations") or []),
            "counts": counts, "total_weight": total_w, "rows": rows}


# ---------------------------------------------------------------- 盘外情报计分

def score_intelligence(i1, *, version=INTEL_VERSION):
    """按小项一次累计整数分。供应链小计仅供展示，N/A 不占任一分母。"""
    if version not in {INTEL_VERSION, "0.2", "0.1"}:
        raise ValueError("不支持的盘外情报规则版本")
    if version in {INTEL_VERSION, "0.2"} and [x.get("item_id") for x in i1["items"]] != list(INTEL_GROUP):
        raise ValueError("当前 Intel 必须按顺序包含全部小项（含 SC1–SC3）")
    if version in {INTEL_VERSION, "0.2"}:
        issue = next(supply_issues(i1["items"]), None)
        if issue:
            raise ValueError(issue)
    supply = {"earned": 0, "max": 0}
    earned, n, counts = 0, 0, {"conform": 0, "partial": 0, "nonconform": 0, "not_applicable": 0}
    for x in i1["items"]:
        counts[x["status"]] += 1
        if x["status"] != "not_applicable":
            n += 1
            earned += INTEL_POINTS[x["status"]]
            if x.get("item_id") in SUPPLY_IDS:
                supply["earned"] += INTEL_POINTS[x["status"]]
                supply["max"] += 2
    final = Fraction(100 * earned, 2 * n) if n else None
    return {"rule_version": version, "supply": supply, "status": "rated" if n else "incomplete", "final": final,
            "earned": earned, "max": 2 * n, "applicable": n, "counts": counts}
