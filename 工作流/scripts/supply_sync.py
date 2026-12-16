"""Sui 供应链检查回执接入 I1。同步阶段联网，评估导出和历史复算只读固定回执。"""
from datetime import datetime
import json
import re
from urllib.request import urlopen

# 入口按已登记的主网原始地址校验，避免混入同名项目或漏查整个入口。
PROJECTS = {
    "navi": ("NAVI Protocol", {
        "0xd899cf7d2b5db716bd2cf55599fb0d5ee38a3061e7b6bb6eebf73fa5bc4c81ca",
        "0xca441b44943c16be0e6e23c5a955bb971537ea3289ae8016fbf33fffe1fd210f",
        "0x634511c660964940915acb37dde75963e35f2d1b0a034b41e2da8f3e9d1491ae",
    }),
    "cetus": ("Cetus Protocol", {
        "0x1eabed72c53feb3805120a081dc15963c204dc8d091542592abaf7a35689b2fb",
    }),
}
API = "https://tool-supply-preview.vercel.app/api/sui/reviews?view=inventory&project="
POSITIVE = {"reviewed_scope", "module_backed", "module_partial", "upstream"}


def outdated_evidence(sources):
    """核对新版回执的过时标记，只有受审源码与公开仓库直接比较才有效。缺少基线不计作变化。"""
    audits = [s["audit"] for s in sources if s.get("audit")]
    for audit in audits:
        diff = audit.get("sourceDiff") or {}
        if (audit.get("deploymentMatched") is not False or (audit.get("releaseGapDays") or 0) <= 0
                or diff.get("basis") != "audit_to_repository"
                or not any(diff.get(key, 0) > 0 for key in ("changed", "added", "removed"))):
            return False
    return bool(audits)


def validate_receipt(receipt, project_name):
    """核验 Sui 主网供应链回执的入口、地址、版本和结论一致性。"""
    slug = receipt["project"]
    if (slug not in PROJECTS or project_name != PROJECTS[slug][0] or receipt["schema"] != 1
            or receipt["network"] != "sui:mainnet" or type(receipt["checkpoint"]) is not int
            or receipt["checkpoint"] <= 0 or datetime.fromisoformat(receipt["checkedAt"]).tzinfo is None):
        raise ValueError("供应链项目、网络或检查点错误")
    rows = receipt["packages"]
    roots = {p["address"] for p in rows if p["entry"]}
    addresses = {p["address"] for p in rows}
    if (len(addresses) != len(rows) or len(roots) != len(PROJECTS[slug][1])
            or {p["original"] for p in rows if p["entry"]} != PROJECTS[slug][1]):
        raise ValueError("供应链地址重复或入口不符")
    for p in rows:
        if (not re.fullmatch(r"0x[0-9a-f]{64}", p["address"]) or p["state"] != "verified"
                or type(p["version"]) is not int or p["version"] < 1 or not set(p["parents"]) <= roots
                or not (p["entry"] or p["parents"])):
            raise ValueError("主网数据不完整，本次不替换已验证的供应链快照")
        if p.get("verdict") == "unsafe":
            verdict = "unsafe"
        else:
            verdict = "safe" if p["level"] in POSITIVE else "insufficient" if p["level"] == "audit_pending" else "unknown"
            # 保留原证据层级。历史审计过时的包单列，不能同时算入安全或精确版本覆盖。
            if verdict == "safe" and p["level"] != "reviewed_scope" and outdated_evidence(p["sources"]):
                verdict = "outdated"
        if p["verdict"] != verdict or (verdict != "unknown" and not p["sources"]):
            raise ValueError("供应链结论与证据不符")
    return rows


def _pkg_note(p):
    audits = [s["audit"] for s in p["sources"] if s.get("audit")]
    if p["verdict"] == "unsafe":
        return "存在明确安全风险或严重漏洞记录。", "Confirmed security risk or critical vulnerability recorded."
    if p["level"] == "reviewed_scope":
        return "当前主网部署版本与审计范围一致。", "Deployed version matches audited scope."
    if p["level"] == "audit_pending":
        return "适配器审计待完成，暂属不够安全。", "Adapter audit pending; marked insufficient."
    if p["verdict"] == "outdated":
        return "审计早于当前主网发布，且公开源码已有变化。", "Audits predate mainnet release and public source changed."
    if audits:
        return "存在历史审计报告，当前部署版本待核实。", "Audited; current deployed version unconfirmed."
    if p["verdict"] == "safe":
        return "有上游提供方安全依据，具体包版本待核实。", "Provider-level assurance available; package version unconfirmed."
    return "缺少公开可核验的安全依据。", "Verifiable security evidence unavailable."


# 归属按主网原始包系列确定。旧回执没有 relationship，按与供应链站相同的规则重放。
RELATED = {"navi": {"0x634511c660964940915acb37dde75963e35f2d1b0a034b41e2da8f3e9d1491ae"}}
INTERNAL_LIBS = {"cetus": {
    "0x714a63a0dba6da4f017b42d5d0fb78867f18bcde904868e51d951a5a6f5b7f57",  # IntegerMate
    "0xbe21a06129308e0495431d12286127897aff07a8ade3970495a4404d97f9eaaa",  # MoveSTL
}}


def linked_dependencies(slug, rows):
    """从已核验的全量回执选出项目直接使用的上游包。多入口共享一项，内部互引不计分。"""
    related = RELATED.get(slug, set())
    owned = (PROJECTS[slug][1] - related) | INTERNAL_LIBS.get(slug, set())
    parents = {p["address"] for p in rows if p["entry"] and p["original"] in owned}
    for p in rows:
        if p["original"] in owned:
            role = "project"
        elif not parents.intersection(p["parents"]):
            role = "context"
        else:
            role = "related" if p["original"] in related else "dependency"
        if p.get("relationship", role) != role:
            raise ValueError("供应链归属与项目入口及引用关系不一致")
        if role in {"related", "dependency"}:
            yield p


def to_supply(receipt, project_name):
    """按 v0.4 从 Sui 主网回执生成统一的供应链依赖清单。"""
    rows = validate_receipt(receipt, project_name)
    slug = receipt["project"]
    api_url = API + slug
    deps = []
    for p in linked_dependencies(slug, rows):
        note_zh, note_en = _pkg_note(p)
        ev = list(dict.fromkeys([
            "https://suiscan.xyz/mainnet/object/" + p["address"],
            *[s["url"] for s in p["sources"] if s.get("url")],
            api_url,
        ]))
        deps.append({
            "id": p["address"],
            "name": p["name"]["zh"],
            "name_en": p["name"]["en"],
            "role": p["role"]["zh"],
            "role_en": p["role"]["en"],
            "verdict": p["verdict"],
            "version": f"v{p['version']}",
            "address": p["address"],
            "url": "https://suiscan.xyz/mainnet/object/" + p["address"],
            "note": note_zh,
            "note_en": note_en,
            "evidence": ev,
        })
    checked = receipt["checkedAt"][:19].replace("T", " ") + " UTC"
    return {
        "scope": f"Sui 主网直接引用的上游依赖共 {len(deps)} 个，按地址去重。排除项目自身模块、链下 RPC 与托管服务。",
        "scope_en": f"{len(deps)} unique upstream packages linked on Sui Mainnet. Project components, off-chain RPC and hosting are excluded.",
        "network": receipt["network"],
        "as_of": f"Checkpoint #{receipt['checkpoint']} · {checked}",
        "dependencies": deps,
    }


def fetch(project):
    """仅访问登记的生产检查接口，超时、截断、未完成或来源错误时保留原批次。"""
    if project not in PROJECTS:
        raise ValueError("供应链项目未登记")
    with urlopen(API + project, timeout=105) as response:
        if response.geturl() != API + project:
            raise ValueError("供应链项目接口跳转")
        payload = json.loads(response.read(3_000_000))
    if payload.get("status") != "done" or payload["result"].get("project") != project:
        raise ValueError("供应链查询未完成或项目不匹配")
    receipt = payload["result"]
    validate_receipt(receipt, PROJECTS[project][0])
    return receipt
