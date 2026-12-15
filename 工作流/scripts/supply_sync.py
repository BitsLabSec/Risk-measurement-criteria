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
    items(receipt, PROJECTS[project][0])
    return receipt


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


def items(receipt, project_name):
    """按 v0.3 生成三项事实及双语说明。只评价声明的 Sui 链上范围，不代替托管与 RPC 清单。

    SC1 统计已识别用途，SC2 核对实际部署，SC3 的满分必须有逐包版本依据。
    仅有历史审计、上游目录或未对齐代码时保留部分分，不设任意天数与文件数阈值。
    """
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
        verdict = "safe" if p["level"] in POSITIVE else "insufficient" if p["level"] == "audit_pending" else "unknown"
        # 保留原证据层级。历史审计过时的包单列，不能同时算入安全或精确版本覆盖。
        if verdict == "safe" and p["level"] != "reviewed_scope" and outdated_evidence(p["sources"]):
            verdict = "outdated"
        if p["verdict"] != verdict or (verdict != "unknown" and not p["sources"]):
            raise ValueError("供应链结论与证据不符")
    total = len(rows)
    known = sum(bool(p["identified"] and p["role"]["zh"] and p["role"]["en"]) for p in rows)
    safe = sum(p["verdict"] == "safe" for p in rows)
    outdated = sum(p["verdict"] == "outdated" for p in rows)
    pending = sum(p["verdict"] == "insufficient" for p in rows)
    unknown = total - safe - outdated - pending
    exact = sum(p["level"] == "reviewed_scope" for p in rows)
    links = [API + slug]
    packages = ["https://suiscan.xyz/mainnet/object/" + p["address"] for p in rows if p["entry"]]
    security = list(dict.fromkeys(s["url"] for p in rows for s in p["sources"]
                                  if s["kind"] in {"audit", "bounty", "reference"} or s["detail"]["zh"].startswith("提供方级")))
    return [
        {"item_id": "SC1", "status": "conform" if known == total else "partial" if known else "nonconform",
         "reason": f"按链上地址去重，{known}/{total} 个包可核实来源和用途。范围为 Sui 主网入口及其链接包，不含链下 RPC 和托管服务。",
         "reason_en": f"Identified the purpose and origin of {known}/{total} unique Sui entry and linked packages. Off-chain RPC and hosting services are outside this scope.",
         "evidence": links + packages},
        {"item_id": "SC2", "status": "conform",
         "reason": f"检查点 {receipt['checkpoint']} 上已逐项核实 {total} 个包的实际部署地址和版本。仓库声明与部署差异另列。",
         "reason_en": f"Verified all {total} package addresses and versions at checkpoint {receipt['checkpoint']}. Manifest differences are shown separately.",
         "evidence": links + packages},
        {"item_id": "SC3", "status": "conform" if exact == total else "partial" if safe or outdated else "nonconform",
         "reason": f"{total} 个包中，安全 {safe} 个，审计依据已过时 {outdated} 个，审计待完成 {pending} 个，待核实 {unknown} 个。精确版本证据覆盖 {exact}/{total} 个。上游资料或历史报告仅支持部分得分。",
         "reason_en": f"{total} packages · safe {safe} · outdated {outdated} · pending audit {pending} · unverified {unknown}. Evidence matches {exact}/{total} deployed versions. Historical or provider evidence earns partial credit only.",
         "evidence": links + security},
    ]
