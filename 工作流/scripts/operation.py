# -*- coding: utf-8 -*-
"""业务攻防（B1）和盘外情报（I1）的校验与计分。

规则依据：
- 业务攻防评级标准 v0.8：九类资产 × 六项安全服务；S = min(C, G, R)；unknown 暂按 N/A（第 5.3 节，临时规则）；
  支持活跃且范围明确覆盖对应资产/服务的 Bug Bounty 计划与公开第三方 Web/应用安全审计作为确定性覆盖依据（第 5.4 节）。
- 盘外情报评级标准 v0.1：14 个固定小项，O = 得分 ÷ (2 × 适用项数) × 100。
所有分数按精确分数（Fraction）计算。
"""
from fractions import Fraction

from schema import CELL_STATUS, INTEL_ITEMS, OPERATION_ASSETS, OPERATION_SERVICES

OPERATION_VERSION = "0.8"
INTEL_VERSION = "0.1"
SEVERITY_CAP = {"critical": 0, "high": 49, "medium": 79, "low": 94}
CRITICAL_CAP = 59
INTEL_POINTS = {"conform": 2, "partial": 1, "nonconform": 0}
NON_CONTRACT_ASSETS = {"api", "app", "plugin", "frontend", "hardware", "backend", "ops"}
CANONICAL_COVERAGE_SOURCES = ("pentest", "external_audit", "bug_bounty")

ASSET_LABEL = {a: l for a, l, _ in OPERATION_ASSETS}
SERVICE_LABEL = dict(OPERATION_SERVICES)
INTEL_LABEL = {i: l for i, _, l in INTEL_ITEMS}
INTEL_GROUP = {i: g for i, g, _ in INTEL_ITEMS}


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
        want = [a for a, _, _ in OPERATION_ASSETS]
        got = [a.get("asset_id") for a in b1.get("assets", []) if isinstance(a, dict)]
        if got != want:
            ctx.err(f, "$.assets", "九类资产必须按固定顺序列全：%s（现在是 %s）" % (want, got))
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
                if c.get("status") in ("covered", "partial") and not (has_reports or has_bounties):
                    ctx.err(f, p + ".report_ids", "covered／partial 要写依据的报告 ID 或活跃赏金 ID")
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
                        and not (k.get("report_ids") or k.get("bounty_ids")):
                    ctx.err(f, kp + ".report_ids", "已覆盖的关键验证项要写依据的报告 ID 或活跃赏金 ID")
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
            ctx.err("I1-intelligence.json", "$.items", "14 个小项必须按固定顺序列全：%s（现在是 %s）" % (want, got))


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
        if rep.get("report_kind") == "external_web_audit":
            found.add("external_audit")
        else:
            found.add("pentest")
    if item.get("bounty_ids"):
        found.add("bug_bounty")
    return [src for src in CANONICAL_COVERAGE_SOURCES if src in found]


def score_operation(b1):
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

    cap, capping, central = 100, [], []
    for x in b1["findings"]:
        if not x["retained"]:
            continue
        if x["centralization_only"]:
            central.append(x)
            continue
        c = SEVERITY_CAP.get(x["severity"], 100)
        if c < 100:
            capping.append(x)
            cap = min(cap, c)
    if coverage is None:
        status, final = "incomplete", None
    else:
        status, final = "rated", min(coverage, Fraction(gate), Fraction(cap))
    return {"rule_version": OPERATION_VERSION, "status": status, "final": final, "coverage": coverage,
            "gate": gate, "gate_triggers": triggers, "gate_skipped_unknown": skipped,
            "cap": cap, "capping": capping, "centralization": central,
            "bounties": list(b1.get("bounties") or []),
            "counts": counts, "total_weight": total_w, "rows": rows}


# ---------------------------------------------------------------- 盘外情报计分

def score_intelligence(i1):
    earned, n, counts = 0, 0, {"conform": 0, "partial": 0, "nonconform": 0, "not_applicable": 0}
    for x in i1["items"]:
        counts[x["status"]] += 1
        if x["status"] != "not_applicable":
            n += 1
            earned += INTEL_POINTS[x["status"]]
    final = Fraction(100 * earned, 2 * n) if n else None
    return {"rule_version": INTEL_VERSION, "status": "rated" if n else "incomplete", "final": final,
            "earned": earned, "max": 2 * n, "applicable": n, "counts": counts}
