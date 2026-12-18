# -*- coding: utf-8 -*-
"""把各步骤的结果汇总成交付 JSON（前端唯一数据源），并按 deliverable.schema.json 自检。

格式说明见 工作流/交付格式.md。这里只做搬运和格式统一，不重新计分。
"""
import datetime
import hashlib
import json
import os
import re
from fractions import Fraction

import glossary
import onchain
import operation
import supply_sync

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA_PATH = os.path.join(HERE, "deliverable.schema.json")
VERSIONS = {"skeleton": "1.2", "codeSecurity": "1.2", "onchain": "1.1", "workflow": "1.0",
            "businessSecurity": operation.OPERATION_VERSION, "intelligence": operation.INTEL_VERSION}
# 骨架第 4 节：总分权重与评级表
OVERALL_WEIGHTS = {"code_security": Fraction(3, 10), "business_security": Fraction(3, 10),
                   "onchain": Fraction(3, 10), "intelligence": Fraction(1, 10)}
GRADES = [(97, "SSS", "S"), (93, "SS", "S"), (90, "S", "S"), (87, "AAA", "A"), (83, "AA", "A"), (80, "A", "A"),
          (77, "BBB", "B"), (73, "BB", "B"), (70, "B", "B"), (67, "CCC", "C"), (63, "CC", "C"), (60, "C", "C"),
          (40, "DDD", "D"), (20, "DD", "D"), (0, "D", "D")]
DIM_KEY = {"permissions": "permissions", "configuration": "configuration", "funds_dependencies": "fundsDependencies"}
VALIDITY = ["权限持有人或门限变更", "合约升级", "核心参数改动"]
VALIDITY_EN = ["Permission holder or threshold changes", "Contract upgrade", "Core parameter change"]

CODE_STATUS = {"已评分": "rated", "无法评分": "incomplete", "待人工确认": "pending_review", "不适用": "not_applicable"}
ONCHAIN_STATUS = {"已评分": "rated", "已评分（致命项）": "rated", "评估未完成": "incomplete", "待人工确认": "pending_review"}
CHECK_STATUS = {"N/A": "not_applicable", "disclosure": "disclosure", "reference": "reference", "incomplete": "incomplete"}


def r2(x):
    return None if x is None else round(float(x), 2)


# ---------------------------------------------------------------- 证据字典

class Evidence:
    def __init__(self):
        self.items = {}

    def add(self, ref):
        ref = str(ref).strip()
        if not ref or ref == "无":
            return None
        eid = "EV-" + hashlib.sha1(ref.encode("utf-8")).hexdigest()[:10]
        if eid not in self.items:
            if re.match(r"^https?://", ref):
                kind, url = "url", ref
            elif ref.startswith("tx:"):
                kind, url = "tx", tx_url(ref)
            elif ref.startswith("cmd:"):
                kind, url = "command", None
            elif ref.startswith("file:"):
                kind, url = "file", None
            else:
                kind, url = "code", None
            self.items[eid] = {"kind": kind, "ref": ref, "url": url}
        return eid

    def ids(self, refs):
        out = []
        for r in refs if isinstance(refs, list) else [refs]:
            e = self.add(r)
            if e and e not in out:
                out.append(e)
        return out


def tx_url(ref):
    m = re.match(r"^tx:sui:(mainnet|testnet):(\S+)$", ref)
    if m:
        return "https://suiscan.xyz/%s/tx/%s" % (m.group(1), m.group(2))
    m = re.match(r"^tx:evm:1:(0x[0-9a-fA-F]{64})$", ref)
    if m:
        return "https://etherscan.io/tx/" + m.group(1)
    return None


# ---------------------------------------------------------------- 专项版本

def specialty_version(specialty):
    stem = onchain.SPECIALTY_FILE.get(specialty)
    if not stem:
        return None
    path = os.path.join(onchain.ONCHAIN_DIR, stem + "-onchain-security-rating-standard.md")
    with open(path, encoding="utf-8") as f:
        m = re.search(r"^- 版本 v(\d+\.\d+)", f.read(), re.M)
    return m.group(1) if m else None


# ---------------------------------------------------------------- 节点

TIER_W = {5: 5, 3: 3, 1: 1}
CATEGORY_LABEL = {
    "lending": ("借贷", "Lending"),
    "oracle": ("预言机", "Oracle & Pricing"),
    "dex_amm": ("DEX (AMM)", "DEX (AMM)"),
    "dex_orderbook": ("链上订单簿", "DEX (Orderbook)"),
    "dex_routing": ("聚合路由与订单", "DEX Routing & Orders"),
    "vault": ("收益金库", "Yield Vault"),
    "staking_incentive": ("质押与激励", "Staking & Incentives"),
    "liquid_staking": ("流动性质押与再质押", "Liquid Staking & Restaking"),
    "bridge": ("跨链桥", "Cross-chain Bridge"),
    "perps": ("永续合约与衍生品", "Perps & Derivatives"),
    "cdp": ("抵押债仓与稳定币", "CDP & Stablecoin"),
    "rwa": ("现实世界资产 (RWA)", "RWA & Custody"),
    "nft": ("NFT 市场与金融", "NFT Market & NFTFi"),
    "token": ("代币与发行", "Token & Launchpad"),
    "prediction_market": ("预测市场", "Prediction Market"),
    "insurance": ("链上保险", "On-chain Insurance"),
    "wallet_aa": ("智能钱包与多签", "Smart Wallet & Multisig"),
    "governance": ("治理与权限控制", "Governance & Access Control"),
}
STATUS_CN = {"rated": "已评分", "incomplete": "评估未完成", "pending_review": "待人工确认",
             "not_applicable": "不适用", "not_assessed": "未评估", "reference": "参见其他检查",
             "disclosure": "只披露", "excluded": "不构成该后果", "info": "事实"}
DIM_CN = {"permissions": "权限管理", "configuration": "参数配置", "funds_dependencies": "资金与外部依赖"}
STATUS_EN = {"rated": "Rated", "incomplete": "Incomplete", "pending_review": "Pending manual review",
             "not_applicable": "Not applicable", "not_assessed": "Not assessed", "reference": "See another check",
             "disclosure": "Disclosure only", "excluded": "Does not lead to this consequence", "info": "Fact"}
GL = None  # 本次导出的 glossary 登记表，build() 里创建


def term(key, zh_label=None):
    """登记节点用到的固定条目（见 glossary.py），返回条目 key。"""
    return GL.use(key, zh_label) if GL is not None else key


def en(label=None, rule=None, summary=None):
    """节点的英文：只给脚本生成的文字；评估人写的事实保持原文，这里为 null。"""
    return {"label": label, "rule": rule, "summary": summary}


def to_q(score, exact=None):
    """分数的精确值：优先用计分脚本给出的分式；整数直接用；浮点按十进制字面值。"""
    if exact is not None:
        return Fraction(exact)
    if isinstance(score, (int, Fraction)):
        return Fraction(score)
    return Fraction(str(score))


def half_up(q, decimals=2):
    """四舍五入（0.5 进位），返回字符串，例如 77.10。"""
    f = 10 ** decimals
    sign = "-" if q < 0 else ""
    v = int(abs(q) * f + Fraction(1, 2))
    return "%s%d.%0*d" % (sign, v // f, decimals, v % f)


def node(nid, kind, label, status, score=None, weight=None, method="none", text="", summary=None,
         data=None, evidence_ids=None, children=None, ref=None, exact=None, term_key=None, en_text=None):
    q = to_q(score, exact) if status == "rated" and score is not None else None
    return {"id": nid, "kind": kind, "label": label, "status": status,
            "score": None if q is None else float(half_up(q)),
            "scoreExact": None if q is None else str(q),
            "scoreText": None if q is None else half_up(q),
            "weight": None if weight is None else round(float(weight), 6),
            "rule": {"method": method, "text": text}, "summary": summary, "refId": ref,
            "term": term_key, "en": en_text or en(),
            "data": data or {}, "evidenceIds": evidence_ids or [], "children": children or []}


def is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def st(x):
    if is_num(x):
        return "rated"
    return {"incomplete": "incomplete", "N/A": "not_applicable", "reference": "reference",
            "disclosure": "disclosure"}.get(x, "incomplete")


def share(items):
    """items: [(key, weight)] -> {key: 归一权重}；全为 0 时等权。"""
    tot = sum(w for _, w in items)
    if not items:
        return {}
    if tot <= 0:
        return {k: 1.0 / len(items) for k, _ in items}
    return {k: w / tot for k, w in items}


def fmt_h(sec):
    return "%.1f" % (sec / 3600.0)


# ---------------------------------------------------------------- 代码安全树

def build_code_tree(c6, data, code_lines, cov, ev):
    status = {"已评分": "rated", "无法评分": "incomplete", "待人工确认": "pending_review", "不适用": "not_applicable"}[c6["status"]]
    reports = (data.get("C2-reports.json") or {}).get("reports", [])
    report_url = {r["id"]: r["url"] for r in reports}
    prod_src = {s_["id"]: s_ for s_ in data["P2-sources.json"]["sources"]}
    audited_path = {}
    for r in reports:
        for sc in r["scope"]:
            audited_path[(r["id"], sc["production_source_id"], sc["production_path"])] = sc["audited_path"]

    def carried_from(sid, f, reps):
        """沿用覆盖：写明受审版本和生产版本，并给出 diff 的链接或命令。"""
        out, refs = [], []
        src = prod_src.get(sid, {})
        for rid in reps:
            r = next((x for x in reports if x["id"] == rid), None)
            if not r:
                continue
            a = r["audited_source"]
            ap = audited_path.get((rid, sid, f), f)
            item = {"reportId": rid, "auditedCommit": a.get("commit"), "auditedPath": ap,
                    "productionCommit": src.get("commit"), "productionPath": f}
            out.append(item)
            repo = str(src.get("repo_url", ""))
            if repo.startswith("https://github.com/") and a.get("kind") == "git":
                refs.append("%s/compare/%s...%s" % (repo.rstrip("/").removesuffix(".git"), a["commit"], src.get("commit")))
            elif a.get("kind") == "git":
                refs.append("cmd:git diff --no-index <(git -C %s show %s:%s) %s/%s" % (
                    a["repo_path"], a["commit"], ap, src.get("local_path", "") if not str(src.get("local_path", "")).startswith("cache") else "<fetch-sources 检出目录>", f))
            else:
                refs.append("cmd:diff -u %s/%s %s/%s" % (a.get("dir_path", ""), ap, src.get("local_path", "") if not str(src.get("local_path", "")).startswith("cache") else "<fetch-sources 检出目录>", f))
        return out, refs
    resp_info = {r["id"]: r for r in data["P4-responsibilities.json"]["responsibilities"]}

    # 每一行的覆盖状态（来自 C3）和归属职责（决定其档位的第一个职责）
    line_state = {}
    for row in cov.get("detail", []):
        for ln in range(row["start"], row["end"] + 1):
            line_state[(row["source_id"], row["file"], ln)] = (row["status"], row["reason"], tuple(row["report_ids"]))
    owned = {}
    for k, e in code_lines.items():
        if e["tier"] is None:
            continue
        owner = next((r for r in e["resps"] if onchain_tier(resp_info[r]) == e["tier"]), e["resps"][0])
        owned.setdefault((e["tier"], owner), []).append(k)

    nxt = {}
    by_file = {}
    for (sid, f, ln) in code_lines:
        by_file.setdefault((sid, f), []).append(ln)
    for key, lns in by_file.items():
        lns.sort()
        for a, b in zip(lns, lns[1:]):
            nxt[(key[0], key[1], a)] = b
    applicable = [t for t in c6["tiers"] if t["status"] == "适用"]
    wsum = sum(TIER_W[t["tier"]] for t in applicable) or 1
    tier_nodes = []
    for t in c6["tiers"]:
        tid = "code/coverage/tier%d" % t["tier"]
        tier_term = term("code.tier.%d" % t["tier"], "%s档" % t["name"])
        if t["status"] != "适用":
            tier_nodes.append(node(tid, "tier", "%s档" % t["name"], "not_applicable",
                                   text="没有这一档的代码", data={"tier": t["tier"]},
                                   term_key=tier_term, en_text=en(rule="No code in this tier")))
            continue
        resp_nodes = []
        keys_by_resp = {r: ks for (tier, r), ks in owned.items() if tier == t["tier"]}
        for rid in sorted(keys_by_resp):
            ks = sorted(keys_by_resp[rid])
            covered = sum(1 for k in ks if line_state.get(k, ("uncovered",))[0].startswith("covered"))
            ranges = []
            for (sid, f, a, b, n), (s_, reason, reps) in group_lines(ks, line_state, nxt):
                loc = "%s:%d-%d" % (f, a, b)
                carried, diff_refs = carried_from(sid, f, reps) if s_ == "covered-carried" else ([], [])
                eids = ev.ids([loc] + [report_url[x] for x in reps if x in report_url] + diff_refs)
                ranges.append(node("%s/%s/%s:%d-%d" % (tid, rid, f, a, b), "code_range", loc, "rated",
                                   score=100 if s_.startswith("covered") else 0, weight=n / len(ks),
                                   method="none", text="覆盖" if s_.startswith("covered") else "未覆盖：%s" % reason,
                                   en_text=en(rule="Covered" if s_.startswith("covered") else "Not covered: %s" % reason),
                                   data={"sourceId": sid, "file": f, "start": a, "end": b, "effectiveLines": n,
                                         "coverage": s_, "uncoveredReason": reason, "reportIds": list(reps),
                                         "carriedFrom": carried},
                                   evidence_ids=eids))
            r = resp_info[rid]
            rdata = {
                "lines": len(ks), "covered": covered,
                "q1": r["q1_assets_or_authority"], "q1Evidence": r["q1_evidence"],
                "q2": r["q2_preconditions_or_availability"], "q2Evidence": r["q2_evidence"],
            }
            if r.get("category"):
                cat = r["category"]
                zh_cat, en_cat = CATEGORY_LABEL.get(cat, (cat, cat))
                rdata["category"] = cat
                rdata["categoryLabel"] = {"zh": zh_cat, "en": en_cat}
            if r.get("sub_module") or r.get("sub_module_en"):
                rdata["subModule"] = {
                    "zh": r.get("sub_module") or r.get("sub_module_en"),
                    "en": r.get("sub_module_en") or r.get("sub_module"),
                }
            if r.get("invariants"):
                rdata["invariants"] = [
                    {
                        "id": inv["id"],
                        "statement": {"zh": inv["statement"], "en": inv.get("statement_en") or inv["statement"]},
                        "status": inv["status"],
                        "locations": list(inv.get("locations") or []),
                        **({"note": {"zh": inv.get("note") or inv.get("note_en"), "en": inv.get("note_en") or inv.get("note")}}
                           if (inv.get("note") or inv.get("note_en")) else {}),
                    }
                    for inv in r["invariants"]
                ]
            resp_en = en(
                label="%s %s" % (rid, r["result_en"]) if r.get("result_en") else None,
                rule="Covered lines %d ÷ effective lines %d" % (covered, len(ks)),
            )
            resp_nodes.append(node("%s/%s" % (tid, rid), "responsibility", "%s %s" % (rid, r["result"]), "rated",
                                   score=Fraction(100 * covered, len(ks)), weight=len(ks) / t["lines"],
                                   method="weighted_mean", text="覆盖行数 %d ÷ 有效行数 %d" % (covered, len(ks)),
                                   en_text=resp_en,
                                   data=rdata,
                                   evidence_ids=ev.ids(["%s:%d-%d" % (g["file"], g["start"], g["end"]) for g in r["ranges"]]
                                                       + r["q1_locations"] + r["q2_locations"]),
                                   children=ranges, ref=rid))
        tier_nodes.append(node(tid, "tier", "%s档" % t["name"], "rated", score=Fraction(100 * t["covered"], t["lines"]),
                               weight=TIER_W[t["tier"]] / wsum, method="weighted_mean",
                               text="覆盖行数 %d ÷ 有效行数 %d（直接 %d，沿用 %d）" % (
                                   t["covered"], t["lines"], t["covered_direct"], t["covered_carried"]),
                               term_key=tier_term,
                               en_text=en(rule="Covered lines %d ÷ effective lines %d (direct %d, carried %d)" % (
                                   t["covered"], t["lines"], t["covered_direct"], t["covered_carried"])),
                               data={"tier": t["tier"], "lines": t["lines"], "covered": t["covered"],
                                     "coveredDirect": t["covered_direct"], "coveredCarried": t["covered_carried"],
                                     "uncoveredByReason": t["uncovered_by_reason"],
                                     "maxPoints": float(half_up(Fraction(t["full"]).limit_denominator())),
                                     "points": float(half_up(Fraction(t["score_exact"]))),
                                     "pointsExact": str(Fraction(t["score_exact"]))},
                               children=resp_nodes))
    coverage = node("code/coverage", "coverage", "审计覆盖", "rated", score=c6["coverage_score"],
                    exact=c6.get("coverage_score_exact"),
                    method="weighted_mean", text="90 × Σ(档权重 × 覆盖率) ÷ Σ档权重，档权重 核心 5、重要 3、辅助 1",
                    data={"max": 90}, children=tier_nodes, term_key=term("code.coverage", "审计覆盖"),
                    en_text=en(rule="90 × Σ(tier weight × coverage rate) ÷ Σ tier weights; tier weights core 5, important 3, auxiliary 1"))
    items = [node("code/overall/base", "adjustment", "基准", "info", text="基准 5 分", data={"points": 5},
                  term_key=term("code.adjust.base", "基准"), en_text=en(rule="Baseline 5 points"))]
    c5 = data.get("C5-overall.json") or {}
    adj_reports = {"A1": c5.get("a1_report_ids", []), "A2": c5.get("a2_report_ids", []), "A3": c5.get("a3_report_ids", [])}
    for it in c6["overall_items"]:
        items.append(node("code/overall/%s" % it["code"], "adjustment", it["code"], "info",
                          text="%+d" % it["points"], term_key=term("code.adjust.%s" % it["code"]),
                          en_text=en(rule="%+d" % it["points"]),
                          data={"code": it["code"], "points": it["points"], "fact": it["fact"],
                                                           "reportIds": adj_reports.get(it["code"], [])},
                          evidence_ids=ev.ids([report_url[x] for x in adj_reports.get(it["code"], []) if x in report_url])))
    judged = bool(c6.get("overall_judged"))
    review = c6.get("overall_review")
    pending_b1 = bool(c6["b1_observations"]) and (status == "pending_review" or (judged and review == "pending"))
    for i, o in enumerate(c6["b1_observations"]):
        items.append(node("code/overall/B1-obs%d" % (i + 1), "observation", "B1 线索：%s" % o["signal"],
                          "pending_review" if pending_b1 else "info", text=o["description"],
                          en_text=en(label="B1 signal: %s" % o["signal"]),
                          data=o, evidence_ids=ev.ids(o["location"])))
    if judged:
        # 代码安全 v1.2：总体评价是评估人建议分（人复核后可改），加减项算出的是参考分
        ref = c6["overall_reference"]
        tag = {"pending": ("评估人建议分，待复核", "assessor's suggested score, pending review"),
               "confirmed": ("评估人建议分，已复核", "assessor's suggested score, reviewed"),
               "adjusted": ("人工改分", "adjusted by a reviewer")}[review]
        why = c6["overall_human_reason"] if review == "adjusted" else c6["overall_suggested_reason"]
        odata = {"max": 10, "reference": ref, "suggested": c6["overall_suggested"], "review": review,
                 "reason": c6["overall_suggested_reason"]}
        if review == "adjusted":
            odata.update({"humanScore": c6["overall_human_score"], "humanReason": c6["overall_human_reason"]})
        if review in ("confirmed", "adjusted"):
            odata["reviewer"] = c6["overall_reviewer"]
        overall = node("code/overall", "overall", "总体评价", "rated", score=c6["overall_score"], method="sum",
                       text="%s；参考分 %d = 5 + min(5, 加分合计) − 扣分合计，限制在 0–10" % (tag[0], ref),
                       summary="%d 分（%s）：%s" % (c6["overall_score"], tag[0], why), data=odata, children=items,
                       term_key=term("code.overall", "总体评价"),
                       en_text=en(rule="%s; reference score %d = 5 + min(5, total additions) − total deductions, clamped to 0–10" % (tag[1], ref)))
    else:
        overall = node("code/overall", "overall", "总体评价", "rated", score=c6["overall_score"], method="sum",
                       text="5 + min(5, 加分合计) − 扣分合计，限制在 0–10", data={"max": 10}, children=items,
                       term_key=term("code.overall", "总体评价"),
                       en_text=en(rule="5 + min(5, total additions) − total deductions, clamped to 0–10"))
    c4 = {(x["report_id"], x["finding_id"]): x for x in (data.get("C4-findings.json") or {}).get("findings", [])}

    def fev(f):
        x = c4.get((f["report_id"], f["finding_id"]), {})
        return ev.ids([report_url.get(f["report_id"], "")] + x.get("applicability_refs", []) + x.get("fix_refs", []))

    def fdata(f, capping):
        x = c4.get((f["report_id"], f["finding_id"]), {})
        return {"reportId": f["report_id"], "findingId": f["finding_id"], "severity": f["severity"],
                "fixStatus": x.get("fix_status"), "capping": capping,
                "productionApplicable": x.get("production_applicable"),
                "applicability": x.get("applicability_evidence"), "fix": x.get("fix_evidence")}
    finds = []
    for f in c6["capping_findings"]:
        finds.append(node("code/cap/%s-%s" % (f["report_id"], f["finding_id"]), "finding", f["title"], "info",
                          text="%s，%s" % (f["severity"], f["fix_status"]),
                          en_text=en(rule="%s, %s" % (f["severity"], f["fix_status"])),
                          data=fdata(f, True), evidence_ids=fev(f)))
    for f in c6["applicability_unknown_findings"]:
        finds.append(node("code/cap/%s-%s" % (f["report_id"], f["finding_id"]), "finding", f["title"], "disclosure",
                          text="生产适用性无法确认，不参与封顶",
                          en_text=en(rule="Production applicability cannot be confirmed; not used for the cap"),
                          data=fdata(f, False), evidence_ids=fev(f)))
    cap = node("code/cap", "cap", "风险封顶", "rated", score=c6["cap"], method="cap",
               text="仍存在且未完成修复复核的发现：严重 0、高 49、中 79、低 94；没有则 100", children=finds,
               term_key=term("code.cap", "风险封顶"),
               en_text=en(rule="Findings still present without a verified fix: critical 0, high 49, medium 79, low 94; otherwise 100"))
    if status == "rated":
        text = "min(覆盖 %.2f + 总体评价 %d, 封顶 %d)" % (c6["coverage_score"], c6["overall_score"], c6["cap"])
        summary = "%.2f 分：审计覆盖 %.2f / 90，总体评价 %d / 10，风险封顶 %d。" % (
            c6["final_score"], c6["coverage_score"], c6["overall_score"], c6["cap"])
        if c6.get("overall_judged") and c6.get("overall_review") == "pending":
            summary += "总体评价为评估人建议分，待复核。"
        text_en = "min(coverage %.2f + overall evaluation %d, cap %d)" % (c6["coverage_score"], c6["overall_score"], c6["cap"])
        summary_en = "%.2f: audit coverage %.2f / 90, overall evaluation %d / 10, risk cap %d." % (
            c6["final_score"], c6["coverage_score"], c6["overall_score"], c6["cap"])
        if c6.get("overall_judged") and c6.get("overall_review") == "pending":
            summary_en += " The overall evaluation is the assessor's suggested score, pending review."
    else:
        text = "min(覆盖分 + 总体评价, 封顶)"
        summary = "%s。%s" % (STATUS_CN[status], "；".join(c6["blockers"][:3]))
        text_en, summary_en = "min(coverage + overall evaluation, cap)", "%s." % STATUS_EN[status]
    return node("code_security", "dimension", "代码安全", status, score=c6["final_score"],
                exact=c6.get("final_score_exact"), weight=0.3, method="cap", text=text,
                summary=summary, data={"blockers": c6["blockers"], "ruleVersion": VERSIONS["codeSecurity"]},
                children=[coverage, overall, cap], term_key=term("dimension.code_security", "代码安全"),
                en_text=en(rule=text_en, summary=summary_en))


def onchain_tier(resp):
    if resp["q1_assets_or_authority"] == "yes":
        return 5
    if resp["q2_preconditions_or_availability"] == "yes":
        return 3
    return 1


def group_lines(keys, line_state, nxt):
    """把同一文件中相邻的有效行（中间只隔空行或注释）、且覆盖状态相同的合成一个区间。"""
    out = []
    for k in sorted(keys):
        sid, f, ln = k
        sv = line_state.get(k, ("uncovered", "no-report", ()))
        if out:
            (psid, pf, a, b, n), psv = out[-1]
            if psid == sid and pf == f and psv == sv and nxt.get((sid, f, b)) == ln:
                out[-1] = ((psid, pf, a, ln, n + 1), psv)
                continue
        out.append(((sid, f, ln, ln, 1), sv))
    return out


# ---------------------------------------------------------------- 链上树

class OnchainTree:
    def __init__(self, o8, data, ev):
        self.o8, self.data, self.ev = o8, data, ev
        self.readings = {r["id"]: r for r in data["O3-readings.json"]["readings"]}
        self.targets = {t["id"]: t for t in data["O2-targets.json"]["targets"]}
        o4 = data["O4-permissions.json"]
        self.principals = {p["id"]: p for p in o4["principals"]}
        self.path_src = {p["id"]: p for p in o4["paths"]}
        self.absent = o4.get("absent", [])
        self.checks_src = {c["id"]: c for n in ("O5-config.json", "O6-funds.json") for c in data[n]["checks"]}
        self.fatal_src = {x["id"]: x for x in data["O7-fatal.json"]["fatal"]}
        self.o1 = {b["business_id"]: b for b in data["O1-scope.json"]["businesses"]}
        self.p3 = {b["id"]: b for b in data["P3-business-modules.json"]["businesses"]}
        self.mtvl = {m["market_id"]: m["tvl_usd"] for m in data["O8-tvl.json"].get("markets", [])}

    def reading(self, pid, rid, label=None, extra=None):
        r = self.readings[rid]
        t = self.targets.get(r["target_id"], {})
        # value 按交付格式原样输出字符串；读不到时 O3 填的是「无」，由节点状态 incomplete 和文字「读不到」标明
        d = {"object": t.get("address", ""), "field": r["field"], "value": r["value"],
             "unit": r["unit"], "method": r["method"], "methodDetail": r["method_detail"],
             "atSnapshot": r["at_snapshot"], "chainId": r["chain_id"]}
        d.update(extra or {})
        return node("%s/%s" % (pid, rid), "reading", label or "%s.%s" % (t.get("id", ""), r["field"]),
                    "info" if r["status"] == "read" else "incomplete",
                    text="%s %s" % (d["value"], r["unit"]) if r["status"] == "read" else "读不到",
                    en_text=en(rule=None if r["status"] == "read" else "Not readable"),
                    data=d, evidence_ids=self.ev.ids(r["evidence"]), ref=rid)

    def controller(self, pid, cid, weight=None, seen=()):
        p = self.principals[cid]
        nid = "%s/%s" % (pid, cid)
        kids = [self.reading(nid, r) for r in p["reading_ids"]]
        if p["kind"] == "multisig" and cid not in seen:
            tw = sum(m["weight"] for m in p["members"])
            for m in p["members"]:
                kids.append(self.controller(nid, m["principal_id"], m["weight"], seen + (cid,)))
            text = "多签，门限 %d / 总权重 %d" % (p["threshold"], tw)
            text_en = "Multisig, threshold %d / total weight %d" % (p["threshold"], tw)
        elif p["kind"] == "eoa":
            text, text_en = "单个密钥", "Single key"
        else:
            text, text_en = "无法归类的控制者", "Unclassified controller"
        return node(nid, "controller", p["address"], "info", text=text, en_text=en(rule=text_en),
                    data={"kind": p["kind"], "address": p["address"], "chainId": p["chain_id"],
                          "threshold": p["threshold"], "memberWeight": weight}, children=kids, ref=cid)

    def path(self, pid, p):
        src = self.path_src[p["path_id"]]
        nid = "%s/%s" % (pid, p["path_id"])
        kids = [self.controller(nid, a) for a in src["approver_ids"]] + [self.reading(nid, r) for r in src["reading_ids"]]
        data = {"description": p["description"], "declaredConsequence": p["declared"], "minKeys": p.get("keys"),
                "effectiveDelaySeconds": p.get("effective_delay_s"), "delaySeconds": src["delay_seconds"],
                "delayPublic": src["delay_public"], "delayBypass": src["delay_bypass"],
                "exitClosableInDelay": src["exit_closable_in_delay"], "note": p.get("note"),
                "initiatorIds": src.get("initiator_ids", []), "initiatorMinKeys": p.get("initiator_keys")}
        if p.get("excluded"):
            return node(nid, "path", p["description"], "excluded", method="none", text=p["note"], data=data,
                        evidence_ids=self.ev.ids(src["evidence"]), children=kids, ref=p["path_id"])
        if "score" not in p:
            return node(nid, "path", p["description"], "incomplete", text=p.get("incomplete", ""), data=data,
                        evidence_ids=self.ev.ids(src["evidence"]), children=kids, ref=p["path_id"])
        text = "最少 %d 把密钥，有效延时 %s 小时 → %d 分" % (p["keys"], fmt_h(p["effective_delay_s"]), p["score"])
        text_en = "At least %d keys, effective delay %s h → %d" % (p["keys"], fmt_h(p["effective_delay_s"]), p["score"])
        if p.get("note"):
            text += "（%s）" % p["note"]
            text_en += " (%s)" % p["note"]
        return node(nid, "path", p["description"], "rated", score=p["score"], method="lookup", text=text, data=data,
                    en_text=en(rule=text_en),
                    evidence_ids=self.ev.ids(src["evidence"]), children=kids, ref=p["path_id"])

    def permissions(self, pid, bid, perm):
        nid = "%s/permissions" % pid
        cons = []
        for c in ("H1", "H2", "H3"):
            cid = "%s/%s" % (nid, c)
            v = perm["by_consequence"][c]
            ps = [self.path(cid, p) for p in perm["paths"]
                  if p["consequence"] == c or (p.get("excluded") and p["declared"] == c)]
            for a in self.absent:
                if a["business_id"] == bid and a["consequence"] == c:
                    ps.append(node("%s/absent" % cid, "absent", "确认不存在", "info" if a["verified"] == "yes" else "incomplete",
                                   text=a["reason"], data={"verified": a["verified"] == "yes"},
                                   en_text=en(label="Confirmed absent"),
                                   evidence_ids=self.ev.ids(a["evidence"])))
            has = any(k["kind"] == "path" and k["status"] == "rated" for k in ps)
            text = "各路径取最低" if has else "没有构成该后果的路径，记 100"
            cons.append(node(cid, "consequence", c, st(v), score=v if is_num(v) else None, method="min",
                             text=text, children=ps, term_key=term("onchain.consequence." + c),
                             en_text=en(rule="Lowest across paths" if has else "No path leads to this consequence; scored 100")))
        s = perm["score"]
        kc = perm.get("key_concentration")
        data = {}
        if kc and kc.get("levels"):
            data["keyConcentration"] = {
                "pathsConsidered": kc["paths_considered"], "allPathsKeys": kc["all_paths_keys"],
                "levels": [{"keys": lv["keys"], "addresses": lv["addresses"], "memberOf": lv["member_of"],
                            "controlledPaths": lv["controlled_paths"], "uncontrolledPaths": lv["uncontrolled_paths"]}
                           for lv in kc["levels"]]}
        tb = perm.get("temporary_block")
        if tb:
            data["temporaryBlock"] = {"minKeys": tb["min_keys"], "pathIds": tb["paths"]}
        return node(nid, "aspect", DIM_CN["permissions"], st(s), score=s if is_num(s) else None, weight=0.4,
                    exact=perm.get("score_exact"),
                    method="min", text="H1、H2、H3 取最低", data=data, children=cons,
                    term_key=term("onchain.aspect.permissions", DIM_CN["permissions"]), en_text=en(rule="Lowest of H1, H2, H3"))

    def check(self, pid, c):
        src = self.checks_src[c["check"]]
        nid = "%s/%s" % (pid, c["check_id"])
        kids, used = [], set()
        for i in src["inputs"]:
            g = i.get("group", "无")
            tag = i["name"] if g == "无" else "%s@%s" % (i["name"], g)
            if i["reading_id"] != "无":
                used.add(i["reading_id"])
                kids.append(self.reading("%s/in-%s" % (nid, tag), i["reading_id"], label="%s ← %s" % (tag, i["reading_id"]),
                                         extra={"input": i["name"], "group": None if g == "无" else g,
                                                "divideBy": i["divide_by"], "note": i["note"]}))
            else:
                kids.append(node("%s/const-%s" % (nid, tag), "constant", "%s = %s" % (tag, i["constant"]),
                                 "info", text=i["note"], data={"input": i["name"], "group": None if g == "无" else g,
                                                               "value": i["constant"]}))
        for rid in src["reading_ids"]:
            if rid not in used:
                kids.append(self.reading(nid, rid))
        res = c["result"]
        if c.get("formula"):
            method = "formula"
            calc = (c.get("calc") or {}).items()
            text = "%s：%s" % (c["formula"], "；".join("%s=%s" % kv for kv in calc))
            text_en = "%s: %s" % (c["formula"], "; ".join("%s=%s" % kv for kv in calc))
        elif res == "reference":
            method, text = "none", "引用 %s，这里不计分" % c.get("refers_to")
            text_en = "Refers to %s; not scored here" % c.get("refers_to")
        elif res in ("N/A", "disclosure", "incomplete"):
            method, text = "none", {"N/A": "机制不存在", "disclosure": "只披露，不计分",
                                    "incomplete": c.get("missing", "")}[res]
            text_en = {"N/A": "Mechanism does not exist", "disclosure": "Disclosure only; not scored", "incomplete": None}[res]
        else:
            method = "answer"
            text = {0: "违反硬约束或必要操作完全受阻", 60: "触发警戒或必要操作部分受阻",
                    90: "次要保护失效，主路径完整", 100: "均未触发"}[res]
            text_en = {0: "Hard limit violated or essential operation fully blocked",
                       60: "Warning triggered or essential operation partly blocked",
                       90: "Secondary protection failed; main path intact", 100: "None triggered"}[res]
        return node(nid, "check", c["check_id"], st(res), score=res if is_num(res) else None, method=method,
                    text=text, term_key=term("onchain.check." + c["check_id"]), en_text=en(rule=text_en), data={"checkId": c["check_id"], "marketId": c["market_id"], "reason": c["reason"]},
                    evidence_ids=self.ev.ids(src["evidence"]), children=kids, ref=c["check"])

    def checks_aspect(self, pid, bid, key, d, weight):
        nid = "%s/%s" % (pid, DIM_KEY[key])
        mks = [m for m in self.o1[bid].get("markets", [])]
        s = d["score"]
        if not mks:
            kids = [self.check(nid, c) for c in d["checks"]]
            return node(nid, "aspect", DIM_CN[key], st(s), score=s if is_num(s) else None, weight=weight,
                        exact=d.get("score_exact"), method="min", text="各检查取最低（N/A、只披露、引用不参与）", children=kids,
                        term_key=term("onchain.aspect." + key, DIM_CN[key]), en_text=en(rule=LOWEST_EN))
        scored = {m["market_id"]: m for m in d["markets"]}
        w = share([(m["market_id"], self.mtvl.get(m["market_id"], 0)) for m in d["markets"] if is_num(m["score"])])
        kids = []
        for m in mks:
            mm = scored.get(m["id"], {"score": "N/A"})
            mid = "%s/%s" % (nid, m["id"])
            cks = [self.check(mid, c) for c in d["checks"] if c["market_id"] in ("ALL", m["id"])]
            kids.append(node(mid, "market", m["name"], st(mm["score"]), score=mm["score"] if is_num(mm["score"]) else None,
                             weight=w.get(m["id"]), method="min", text="各检查取最低（N/A、只披露、引用不参与）",
                             en_text=en(rule=LOWEST_EN),
                             data={"object": m["object"], "tvlUsd": self.mtvl.get(m["id"]), "discoveredBy": m["discovered_by"], "key": None if m.get("key", "无") == "无" else m["key"]},
                             evidence_ids=self.ev.ids(m["discovery_evidence"]), children=cks, ref=m["id"]))
        return node(nid, "aspect", DIM_CN[key], st(s), score=s if is_num(s) else None, weight=weight,
                    exact=d.get("score_exact"), method="weighted_mean", text="各市场按 TVL 加权", children=kids,
                    term_key=term("onchain.aspect." + key, DIM_CN[key]), en_text=en(rule="Markets weighted by TVL"))

    def business(self, br):
        bid = br["business_id"]
        nid = "onchain/%s" % bid
        dims = br["dimensions"]
        aspects = [self.permissions(nid, bid, dims["permissions"]),
                   self.checks_aspect(nid, bid, "configuration", dims["configuration"], 0.3),
                   self.checks_aspect(nid, bid, "funds_dependencies", dims["funds_dependencies"], 0.3)]
        fatal = []
        for x in br["fatal"]:
            fs = self.fatal_src[x["id"]]
            fatal.append(node("%s/%s" % (nid, x["id"]), "fatal", "致命项 %s" % x["kind"],
                              "pending_review" if x["decision"] == "pending" else "info",
                              method="override" if x["decision"] == "confirmed" else "none",
                              text={"confirmed": "已确认，业务分记 0", "rejected": "人工确认不触发",
                                    "pending": "待人工确认"}[x["decision"]],
                              en_text=en(label="Fatal item %s" % x["kind"],
                                         rule={"confirmed": "Confirmed; business score set to 0", "rejected": "Reviewed; not triggered",
                                               "pending": "Pending manual review"}[x["decision"]]),
                              data={"kind": x["kind"], "decision": x["decision"], "fact": x["fact"]},
                              evidence_ids=self.ev.ids(fs["evidence"]), ref=x["id"]))
        status = ONCHAIN_STATUS[br["status"]]
        if any(x["decision"] == "confirmed" for x in br["fatal"]):
            method, text = "override", "致命项已确认，业务分记 0（三个大项照常展示）"
            text_en = "Fatal item confirmed; business score set to 0 (the three aspects are still shown)"
        else:
            method, text = "weighted_mean", "0.4 × 权限 + 0.3 × 配置 + 0.3 × 资金与依赖（N/A 或只有引用的大项去掉后重新归一）"
            text_en = ("0.4 × permissions + 0.3 × configuration + 0.3 × funds & dependencies "
                       "(aspects that are N/A or only references are dropped and the rest renormalized)")
        return node(nid, "business", self.p3[bid]["name"], status, score=br["score"], weight=br["weight"],
                    exact=br.get("score_exact"),
                    method=method, text=text, en_text=en(rule=text_en),
                    data={"specialty": br["specialty"], "specialtyVersion": specialty_version(br["specialty"]),
                          "tvlUsd": br.get("tvl_usd"), "notes": br.get("notes", []),
                          "marketCoverage": None if not br.get("market_coverage") else {
                              "selectedTvlUsd": br["market_coverage"]["selected_tvl_usd"],
                              "businessTvlUsd": br["market_coverage"]["business_tvl_usd"],
                              "ratio": br["market_coverage"]["ratio"],
                              "sameSource": br["market_coverage"]["same_source"]},
                          "incompleteReasons": br["incomplete"],
                          "zeroMarkets": [{"marketId": z["market_id"], "dimension": DIM_KEY[z["dimension"]]}
                                          for z in br["zero_markets"]]},
                    children=aspects + fatal, ref=bid)

    def build(self):
        o8 = self.o8
        status = {"已评分": "rated", "评估未完成": "incomplete", "待人工确认": "pending_review"}[o8["status"]]
        kids = [self.business(br) for br in o8["businesses"]]
        dv = o8["dimension_view"]
        f = lambda x: "—" if x is None else "%.2f" % x  # noqa: E731
        head = "%.2f 分" % o8["project_score"] if status == "rated" else STATUS_CN[status]
        summary = "%s：%d 个业务；权限 %s、配置 %s、资金与依赖 %s（按业务权重加权，仅展示）。" % (
            head, len(kids), f(dv["permissions"]), f(dv["configuration"]), f(dv["funds_dependencies"]))
        summary_en = "%s: %d business(es); permissions %s, configuration %s, funds & dependencies %s (weighted by business, display only)." % (
            "%.2f" % o8["project_score"] if status == "rated" else STATUS_EN[status], len(kids),
            f(dv["permissions"]), f(dv["configuration"]), f(dv["funds_dependencies"]))
        tvl = o8["weight_note"].startswith("max")
        targets = {"%s|%s" % (t["chain_id"], t["address"].lower()) for t in self.targets.values()}
        return node("onchain", "dimension", "链上安全", status, score=o8["project_score"],
                    exact=o8.get("project_score_exact"), weight=0.3, method="weighted_mean",
                    text="Σ 业务分 × 业务权重；业务权重 = %s" % ("max(TVL 占比, 5%) 后归一" if tvl else "等权（拿不到 TVL）"),
                    summary=summary, term_key=term("dimension.onchain", "链上安全"),
                    en_text=en(rule="Σ business score × business weight; business weight = %s" % (
                        "max(TVL share, 5%) then normalized" if tvl else "equal (TVL unavailable)"), summary=summary_en),
                    data={"weighting": "tvl" if tvl else "equal", "budget": {"limit": o8["budget"], "used": len(targets)},
                          "dimensionView": {DIM_KEY[k]: r2(v) for k, v in dv.items()},
                          "blockingGapIds": [g["id"] for g in o8["blocking_gaps"]],
                          "ruleVersion": VERSIONS["onchain"]},
                    children=kids)


# ---------------------------------------------------------------- 汇总

def not_assessed(nid, label):
    return node(nid, "dimension", label, "not_assessed", weight=float(OVERALL_WEIGHTS[nid]), text="本轮未评估",
                summary="本轮未评估。", term_key=term("dimension." + nid, label),
                en_text=en(rule="Not assessed in this round", summary="Not assessed in this round."))


CELL_NODE_STATUS = {"covered": "rated", "partial": "rated", "uncovered": "rated", "unknown": "unknown",
                    "na": "not_applicable"}
CELL_CN = {"covered": "已覆盖", "partial": "部分覆盖", "uncovered": "明确未覆盖", "unknown": "未知（暂按 N/A 计）",
           "na": "不适用"}
CELL_EN = {"covered": "Covered", "partial": "Partly covered", "uncovered": "Explicitly not covered",
           "unknown": "Unknown (treated as N/A for now)", "na": "Not applicable"}
LOWEST_EN = "Lowest across checks (N/A, disclosure-only and references excluded)"


def build_operation_tree(b2, b1, ev):
    rep_url = {r["id"]: r["url"] for r in b1["reports"]}
    bounty_url = {b["id"]: b["url"] for b in (b1.get("bounties") or [])}
    att_url = {at["id"]: at["url"] for at in (b1.get("attestations") or [])}
    report_map = {r["id"]: r for r in b1["reports"]}

    def evs(x):
        refs = ([rep_url[r] for r in x.get("report_ids", []) if rep_url.get(r, "无") != "无"]
                + [bounty_url[b] for b in (x.get("bounty_ids") or []) if bounty_url.get(b, "无") != "无"]
                + [att_url[at] for at in (x.get("attestation_ids") or []) if att_url.get(at, "无") != "无"]
                + x.get("evidence", []))
        return ev.ids(refs)
    rows = []
    for r in b2["rows"]:
        nid = "business_security/coverage/%s" % r["asset_id"]
        cells = []
        for c in r["cells"]:
            v = c["value"]
            text, text_en = CELL_CN[c["status"]], CELL_EN[c["status"]]
            if c["status"] == "partial":
                text += "：%s" % ("%d／%d 子项" % (c["sub_covered"], c["sub_total"]) if c["sub_total"] else "不拆子项，按 0.5 计")
                text_en += ": %s" % ("%d / %d sub-items" % (c["sub_covered"], c["sub_total"]) if c["sub_total"]
                                     else "not split into sub-items; counted as 0.5")
            cell_data = {"service": c["service"], "coverage": c["status"], "reason": c["reason"],
                         "subCovered": c["sub_covered"], "subTotal": c["sub_total"],
                         "reportIds": c["report_ids"]}
            if c.get("bounty_ids"):
                cell_data["bountyIds"] = list(c["bounty_ids"])
            if c.get("attestation_ids"):
                cell_data["attestationIds"] = list(c["attestation_ids"])
            if c.get("coverage_sources"):
                cell_data["coverageSources"] = list(c["coverage_sources"])
            cells.append(node("%s/%s" % (nid, c["service"]), "op_cell", operation.SERVICE_LABEL[c["service"]],
                              CELL_NODE_STATUS[c["status"]], score=None if v is None else 100 * v,
                              weight=None if v is None else 1 / r["applicable"], method="none", text=text,
                              term_key=term("business.service." + c["service"], operation.SERVICE_LABEL[c["service"]]),
                              en_text=en(rule=text_en),
                              data=cell_data,
                              evidence_ids=evs(c)))
        ok = r["rate"] is not None
        rows.append(node(nid, "asset", operation.ASSET_LABEL[r["asset_id"]], "rated" if ok else "not_applicable",
                         score=100 * r["rate"] if ok else None,
                         weight=r["weight"] / b2["total_weight"] if ok else None, method="weighted_mean",
                         text="适用格子等权平均（%d 格适用）" % r["applicable"] if ok else "没有适用格子，不计入",
                         term_key=term("business.asset." + r["asset_id"], operation.ASSET_LABEL[r["asset_id"]]),
                         en_text=en(rule="Equal-weight mean of applicable cells (%d applicable)" % r["applicable"] if ok
                                    else "No applicable cells; excluded"),
                         data={"assetId": r["asset_id"], "assetWeight": r["weight"], "weightBasis": r["weight_basis"],
                               "scope": r["scope"], "applicableCells": r["applicable"]},
                         children=cells))
    cov = b2["coverage"]
    coverage = node("business_security/coverage", "op_coverage", "测试覆盖", "rated" if cov is not None else "incomplete",
                    score=cov, method="weighted_mean",
                    text="100 × Σ(资产权重 × 行覆盖率) ÷ Σ资产权重（只算有适用格子的行；unknown 暂按 N/A）",
                    data={"counts": b2["counts"], "totalWeight": b2["total_weight"]}, children=rows,
                    term_key=term("business.coverage", "测试覆盖"),
                    en_text=en(rule="100 × Σ(asset weight × row coverage) ÷ Σ asset weights "
                                    "(only rows with applicable cells; unknown treated as N/A for now)"))
    checks = []
    for k in b1["critical_checks"]:
        kdata = {"checkId": k["id"], "applicable": k["applicable"], "coverage": k["status"],
                 "reason": k["reason"], "triggers": k["id"] in b2["gate_triggers"],
                 "reportIds": k["report_ids"]}
        if k.get("bounty_ids"):
            kdata["bountyIds"] = list(k["bounty_ids"])
        if k.get("attestation_ids"):
            kdata["attestationIds"] = list(k["attestation_ids"])
        ksources = operation.cell_coverage_sources(k, report_map)
        if ksources:
            kdata["coverageSources"] = ksources
        checks.append(node("business_security/gate/%s" % k["id"], "critical_check", k["label"],
                           "info" if k["applicable"] else "not_applicable",
                           text="%s%s" % (CELL_CN[k["status"]], "，触发 G = 59" if k["id"] in b2["gate_triggers"] else ""),
                           en_text=en(rule="%s%s" % (CELL_EN[k["status"]], ", triggers G = 59" if k["id"] in b2["gate_triggers"] else "")),
                           data=kdata,
                           evidence_ids=evs(k)))
    gate = node("business_security/gate", "gate", "关键验证项", "rated", score=b2["gate"], method="lookup",
                text="适用的关键验证项有明确未覆盖或部分覆盖时 59，否则 100（unknown 暂时跳过）",
                data={"triggers": b2["gate_triggers"], "skippedUnknown": b2["gate_skipped_unknown"]}, children=checks,
                term_key=term("business.gate", "关键验证项"),
                en_text=en(rule="59 if any applicable critical check is explicitly uncovered or partly covered, "
                                "otherwise 100 (unknown skipped for now)"))
    finds = []
    # 自动扫描与终审分开披露。来源等级、实际采用等级、复核方式和依据均随交付物导出。
    for x in b2["capping"] + b2["pending"] + b2["centralization"]:
        cen = x["centralization_only"]
        report = report_map[x["report_id"]]
        automated = report.get("report_kind") == "automated_scan"
        pending = x in b2["pending"]
        review = x.get("review")
        fields = {"reportId": x["report_id"], "findingId": x["finding_id"], "severity": x["severity"],
                  "retained": x["retained"], "capping": not cen and not pending}
        if automated:
            fields.update(sourceSeverity=x.get("source_severity", x["severity"]),
                          reviewBasis="pending" if pending else review["basis"] if review else "scan")
        if cen:
            zh, english = "纯中心化问题，交给链上权限评价", "Centralization only. Assessed under on-chain permissions."
        elif pending:
            zh, english = "扫描等级待复核，暂不参与封顶", "Scan severity awaits review. No cap assigned."
        elif automated and review:
            fields.update(reviewer=review["reviewer"], reviewDate=review["date"])
            zh, english = review["reason"], review["reason_en"]
        elif automated:
            zh, english = "采用扫描记录中的等级，当前整改状态未核验", "Scan rating retained. Current remediation status unverified."
        else:
            zh, english = "%s，终审仍保留" % x["severity"], "%s, still open after final review" % x["severity"]
        refs = evs(dict(x, report_ids=[x["report_id"]], evidence=x.get("evidence", []) +
                        ([review["reference"]] if review else [])))
        finds.append(node("business_security/cap/%s-%s" % (x["report_id"], x["finding_id"]), "finding", x["title"],
                          "disclosure" if cen else "incomplete" if pending else "info",
                          text=zh, en_text=en(rule=english), data=fields, evidence_ids=refs))
    cap = node("business_security/cap", "cap", "保留风险封顶", "incomplete" if b2["pending"] else "rated",
               score=b2["cap"], method="lookup", children=finds, term_key=term("business.cap", "保留风险封顶"),
               text="最高采信等级决定上限。严重 0、高 49、中 79、低 94、无 100。自动扫描的高危和严重等级须经独立复核。",
               en_text=en(rule="Highest accepted risk sets the cap. Critical 0, High 49, Medium 79, Low 94, none 100. "
                               "High and Critical scan ratings require independent review."))
    status = b2["status"]
    if status == "rated":
        summary = "%s 分：测试覆盖 %s，关键验证项 %d，保留风险封顶 %d。" % (
            half_up(b2["final"]), half_up(cov), b2["gate"], b2["cap"])
        text = "min(覆盖 %s, 关键验证项 %d, 封顶 %d)" % (half_up(cov), b2["gate"], b2["cap"])
        summary_en = "%s: test coverage %s, critical checks %d, retained-risk cap %d." % (
            half_up(b2["final"]), half_up(cov), b2["gate"], b2["cap"])
        text_en = "min(coverage %s, critical checks %d, cap %d)" % (half_up(cov), b2["gate"], b2["cap"])
    elif b2["pending"]:
        summary, text = "扫描高危或严重发现尚无复核结论，封顶与分数待定。", "min(C, G, R)"
        summary_en, text_en = "High or Critical scan result awaits review. Cap and score pending.", "min(C, G, R)"
    else:
        summary, text = "评估未完成：没有任何适用格子。", "min(C, G, R)"
        summary_en, text_en = "Incomplete: no applicable cells.", "min(C, G, R)"
    dim_data = {"ruleVersion": VERSIONS["businessSecurity"],
                "reports": [dict(r) for r in b1["reports"]],
                "temporaryRules": ["unknown 格子暂按 N/A 计，不计入分母；未知的关键验证项暂时跳过（标准第 5.3 节）"]}
    if b2["provisional"] and status == "rated":
        summary, summary_en = "文档暂评 · " + summary, "Provisional document review · " + summary_en
        dim_data["provisional"] = True
    if b1.get("bounties"):
        dim_data["bounties"] = [dict(b) for b in b1["bounties"]]
        ev.ids([b["url"] for b in b1["bounties"] if b.get("url")] + [e for b in b1["bounties"] for e in (b.get("evidence") or [])])
    if b1.get("attestations"):
        dim_data["attestations"] = [dict(at) for at in b1["attestations"]]
        ev.ids([at["url"] for at in b1["attestations"] if at.get("url") and at.get("url") != "无"]
               + [e for at in b1["attestations"] for e in (at.get("evidence") or [])])
    return node("business_security", "dimension", "业务攻防", status, score=b2["final"],
                weight=float(OVERALL_WEIGHTS["business_security"]), method="min", text=text, summary=summary,
                term_key=term("dimension.business_security", "业务攻防"), en_text=en(rule=text_en, summary=summary_en),
                data=dim_data,
                children=[coverage, gate, cap])


INTEL_CN = {"conform": "符合（2 分）", "partial": "部分符合（1 分）", "nonconform": "不符合（0 分）",
            "not_applicable": "不适用"}
INTEL_EN = {"conform": "Conforms (2 points)", "partial": "Partly conforms (1 point)", "nonconform": "Does not conform (0 points)",
            "not_applicable": "Not applicable"}


def _export_supply(supply, ev):
    """导出结构化供应链清单和扣分结果，保留双语文本和证据引用。"""
    if not supply:
        return None
    deps = []
    for dep in supply["dependencies"]:
        row = {
            "id": dep["id"],
            "name": {"zh": dep["name"], "en": dep.get("name_en") or dep["name"]},
            "role": {"zh": dep["role"], "en": dep.get("role_en") or dep["role"]},
            "verdict": dep["verdict"],
            "evidenceIds": ev.ids(dep.get("evidence") or []),
        }
        if dep.get("version"):
            row["version"] = dep["version"]
        if dep.get("address"):
            row["address"] = dep["address"]
        if dep.get("url"):
            row["url"] = dep["url"]
        if dep.get("note") or dep.get("note_en"):
            row["note"] = {"zh": dep.get("note") or dep.get("note_en"), "en": dep.get("note_en") or dep.get("note")}
        deps.append(row)
    return {
        "score": supply["score"],
        "max": supply["max"],
        "deduction": supply["deduction"],
        "unsafePenalty": supply["unsafePenalty"],
        "total": supply["total"],
        "counts": supply["counts"],
        "scope": supply["scope"],
        "scopeEn": supply["scopeEn"],
        **({"network": supply["network"]} if supply.get("network") else {}),
        **({"asOf": supply["asOf"]} if supply.get("asOf") else {}),
        "dependencies": deps,
    }


def build_intel_tree(i2, i1, ev):
    n = i2["applicable"]
    supply = i2.get("supply")
    item_weight = (0.5 / n) if (n and supply is not None) else ((1 / n) if n else None)
    children = []
    for x in i1["items"]:
        na = x["status"] == "not_applicable"
        children.append(node("intelligence/%s" % x["item_id"], "intel_item",
                             "%s %s" % (x["item_id"], operation.INTEL_LABEL[x["item_id"]]),
                             "not_applicable" if na else "rated",
                             score=None if na else Fraction(100 * operation.INTEL_POINTS[x["status"]], 2),
                             weight=None if na else item_weight, text=INTEL_CN[x["status"]],
                             term_key=term("intel.item." + x["item_id"], operation.INTEL_LABEL[x["item_id"]]),
                             en_text=en(rule=INTEL_EN[x["status"]]),
                             data={"itemId": x["item_id"], "group": operation.INTEL_GROUP[x["item_id"]],
                                   "conformance": x["status"], "reason": x["reason"],
                                   **({"reasonEn": x["reason_en"]} if x.get("reason_en") else {}),
                                   "points": None if na else operation.INTEL_POINTS[x["status"]]},
                             evidence_ids=ev.ids(x["evidence"]), ref=x["item_id"]))
    exported_supply = _export_supply(supply, ev)
    if supply is not None:
        c = supply["counts"]
        s_rule = "满分 50 − 不安全(%d) − 不够安全(%d) − 已过时(%d) = %d / 50" % (
            supply["unsafePenalty"], c["insufficient"], c["outdated"], supply["score"])
        s_rule_en = "50 − unsafe(%d) − insufficient(%d) − outdated(%d) = %d / 50" % (
            supply["unsafePenalty"], c["insufficient"], c["outdated"], supply["score"])
        s_sum = "共 %d 项依赖：安全 %d · 已过时 %d · 不够安全 %d · 不安全 %d · 未知 %d，得 %d／50。" % (
            supply["total"], c["safe"], c["outdated"], c["insufficient"], c["unsafe"], c["unknown"], supply["score"])
        s_sum_en = "%d dependencies: safe %d · outdated %d · insufficient %d · unsafe %d · unknown %d; %d / 50." % (
            supply["total"], c["safe"], c["outdated"], c["insufficient"], c["unsafe"], c["unknown"], supply["score"])
        all_ev = list(dict.fromkeys(u for dep in supply["dependencies"] for u in (dep.get("evidence") or [])))
        children.append(node("intelligence/supply", "aspect", "供应链", "rated",
                             score=Fraction(2 * supply["score"]), weight=0.5,
                             text=s_rule, summary=s_sum,
                             term_key=term("intel.supply", "供应链"),
                             en_text=en(rule=s_rule_en, summary=s_sum_en),
                             data={}, evidence_ids=ev.ids(all_ev), ref="supply"))
    status = i2["status"]
    if status != "rated":
        rule_zh, rule_en = "无适用小项", "No applicable items"
        summary, summary_en = "没有适用小项，不出分。", "No applicable items; no score."
    elif supply is not None:
        inv_text = half_up(i2["inventory_score"])
        rule_zh = "信息清单 50 × (%d ÷ %d) + 供应链 %d / 50" % (i2["earned"], i2["max"], supply["score"])
        rule_en = "Inventory 50 × (%d ÷ %d) + Supply %d / 50" % (i2["earned"], i2["max"], supply["score"])
        summary = "%s 分：信息清单 %s／50（%d／%d）+ 供应链 %d／50（%d 项依赖）。" % (
            half_up(i2["final"]), inv_text, i2["earned"], i2["max"], supply["score"], supply["total"])
        summary_en = "%s: inventory %s / 50 (%d / %d) + supply chain %d / 50 (%d dependencies)." % (
            half_up(i2["final"]), inv_text, i2["earned"], i2["max"], supply["score"], supply["total"])
    else:
        rule_zh = "得分 %d ÷ (2 × 适用项 %d) × 100" % (i2["earned"], n)
        rule_en = "Points %d ÷ (2 × %d applicable items) × 100" % (i2["earned"], n)
        summary = "%s 分：%d 个适用小项得 %d／%d。" % (half_up(i2["final"]), n, i2["earned"], i2["max"])
        summary_en = "%s: %d applicable items scored %d / %d." % (half_up(i2["final"]), n, i2["earned"], i2["max"])
    dim_data = {
        "ruleVersion": VERSIONS["intelligence"], "counts": i2["counts"],
        "earned": i2["earned"], "max": i2["max"],
        **({"inventoryScore": float(half_up(i2["inventory_score"]))} if i2.get("inventory_score") is not None else {}),
        **({"supply": exported_supply} if exported_supply is not None else {}),
        **({"supplyCheck": i2["supplyCheck"]} if "supplyCheck" in i2 else {}),
        "operatorFlags": i1.get("operator_flags", []),
    }
    return node("intelligence", "dimension", "盘外情报", status, score=i2["final"],
                weight=float(OVERALL_WEIGHTS["intelligence"]), method="weighted_mean",
                text=rule_zh, summary=summary,
                term_key=term("dimension.intelligence", "盘外情报"),
                en_text=en(rule=rule_en, summary=summary_en),
                data=dim_data,
                children=children)


def overall(dims):
    """骨架第 4 节：四个维度都有分才合成总分，否则待定。"""
    missing = [d["id"] for d in dims if d["status"] != "rated"]
    if missing:
        return None, {"status": "pending", "missingDimensions": missing, "grade": None, "band": None}
    total = sum(OVERALL_WEIGHTS[d["id"]] * Fraction(d["scoreExact"]) for d in dims)
    rounded = Fraction(half_up(total))
    grade, band = next((g, b) for m, g, b in GRADES if rounded >= m)
    return total, {"status": "rated", "missingDimensions": [], "grade": grade, "band": band}


def build(data, c6, o8, code_lines=None, cov=None, b2=None, i2=None):
    global GL
    GL = glossary.Glossary()
    ev = Evidence()
    t0 = data["T0-task.json"]
    code = build_code_tree(c6, data, code_lines, cov, ev) if c6 else not_assessed("code_security", "代码安全")
    onc = OnchainTree(o8, data, ev).build() if o8 else not_assessed("onchain", "链上安全")
    biz = build_operation_tree(b2, data["B1-operation.json"], ev) if b2 else not_assessed("business_security", "业务攻防")
    intel = build_intel_tree(i2, data["I1-intelligence.json"], ev) if i2 else not_assessed("intelligence", "盘外情报")
    dims = [code, onc, biz, intel]
    total, ov = overall(dims)
    names = {"code_security": "代码安全", "onchain": "链上安全", "business_security": "业务攻防", "intelligence": "盘外情报"}
    names_en = {"code_security": "code security", "onchain": "on-chain security",
                "business_security": "operation security", "intelligence": "off-chain intelligence"}
    if total is None:
        summary = "总分待定：%s 没有分数。" % "、".join(names[m] for m in ov["missingDimensions"])
        summary_en = "Overall score pending: no score for %s." % ", ".join(names_en[m] for m in ov["missingDimensions"])
    else:
        summary = "总分 %s，评级 %s。" % (half_up(total), ov["grade"])
        summary_en = "Overall score %s, rating %s." % (half_up(total), ov["grade"])
    provisional = bool(total is not None and biz["data"].get("provisional"))
    if provisional:
        summary, summary_en = "暂评 · " + summary, "Provisional · " + summary_en
    root = node("root", "root", t0["project"], "rated" if total is not None else "incomplete", score=total,
                method="weighted_mean", summary=summary,
                text="0.3 × 代码安全 + 0.3 × 业务攻防 + 0.3 × 链上安全 + 0.1 × 盘外情报；任一维度没有分数时总分待定",
                data={"overall": ov, **({"provisional": True} if provisional else {}), "weights": {k: float(v) for k, v in OVERALL_WEIGHTS.items()}},
                children=dims,
                en_text=en(rule="0.3 × code security + 0.3 × operation security + 0.3 × on-chain security + "
                                "0.1 × off-chain intelligence; pending if any dimension has no score", summary=summary_en))
    snapshots = []
    if c6:
        snapshots += [{"dimension": "code_security", "purpose": "部署基线：代码安全评估的是这个时点实际执行的代码",
                       "purposeEn": "Deployment baseline: code security assesses the code actually running at this point",
                       "chainId": s["chain_id"], "blockOrCheckpoint": str(s["block_or_checkpoint"]),
                       "hash": s["block_hash_or_digest"], "timeUtc": s["time_utc"]}
                      for s in data["P1-baseline.json"]["snapshots"]]
    if o8:
        snapshots += [{"dimension": "onchain", "purpose": "链上快照：权限、参数、资金都按这个时点读取",
                       "purposeEn": "On-chain snapshot: permissions, parameters and funds are all read at this point",
                       "chainId": s["chain_id"], "blockOrCheckpoint": str(s["block_or_checkpoint"]),
                       "hash": s["block_hash_or_digest"], "timeUtc": s["time_utc"]}
                      for s in data["O1-scope.json"]["snapshots"]]
    specialties = {}
    if o8:
        for br in o8["businesses"]:
            v = specialty_version(br["specialty"])
            if v:
                specialties[br["specialty"]] = v
    return {
        "schemaVersion": "3.2",
        "assessmentId": t0["assessment_id"],
        "history": {"previousAssessmentId": None if t0["previous_assessment_id"] == "无" else t0["previous_assessment_id"],
                    "reason": t0["reason"]},
        "generatedAt": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "project": {"name": t0["project"], "chains": [{"chainId": c["chain_id"], "name": c["name"]} for c in t0["chains"]]},
        "ruleVersions": {"skeleton": VERSIONS["skeleton"],
                         "codeSecurity": VERSIONS["codeSecurity"] if c6 else None,
                         "onchain": VERSIONS["onchain"] if o8 else None,
                         "businessSecurity": VERSIONS["businessSecurity"] if b2 else None,
                         "intelligence": VERSIONS["intelligence"] if i2 else None,
                         "workflow": VERSIONS["workflow"], "specialties": specialties},
        "snapshots": snapshots,
        "validity": {"invalidatedBy": VALIDITY, "invalidatedByEn": VALIDITY_EN},
        "tree": root,
        "roleGraph": onchain.role_graph(data) if o8 else None,
        "reports": [{"id": r["id"], "firm": r["firm"], "type": r["type"], "date": r["date"], "url": r["url"]}
                    for r in (data.get("C2-reports.json") or {}).get("reports", [])] if c6 else [],
        "gaps": [{"id": g["id"], "step": g["step"], "missing": g["missing"], "blocking": g["blocks_denominator"]}
                 for g in data.get("gaps.json", {}).get("gaps", [])],
        "evidence": dict(sorted(ev.items.items())),
        "glossary": GL.build(),
    }


# ---------------------------------------------------------------- 自检（JSON Schema 子集，不依赖第三方库）

def check_schema(value, schema, root, path="$", errs=None):
    errs = [] if errs is None else errs
    if "$ref" in schema:
        name = schema["$ref"].split("/")[-1]
        return check_schema(value, root["$defs"][name], root, path, errs)
    if "anyOf" in schema:
        for sub in schema["anyOf"]:
            if not check_schema(value, sub, root, path, []):
                return errs
        errs.append("%s：不符合任何一种允许的形式" % path)
        return errs
    for sub in schema.get("allOf", []):
        check_schema(value, sub, root, path, errs)
    if "if" in schema and not check_schema(value, schema["if"], root, path, []):
        if "then" in schema:
            check_schema(value, schema["then"], root, path, errs)
    if "const" in schema and value != schema["const"]:
        errs.append("%s：应为 %r" % (path, schema["const"]))
    if "enum" in schema and value not in schema["enum"]:
        errs.append("%s：只能是 %s 之一，现在是 %r" % (path, schema["enum"], value))
    t = schema.get("type")
    if t:
        types = t if isinstance(t, list) else [t]
        ok = any(type_ok(value, x) for x in types)
        if not ok:
            errs.append("%s：类型应为 %s" % (path, types))
            return errs
    if isinstance(value, dict):
        for k in schema.get("required", []):
            if k not in value:
                errs.append("%s：缺少 %s" % (path, k))
        props = schema.get("properties", {})
        extra = schema.get("additionalProperties", True)
        for k, v in value.items():
            if k in props:
                check_schema(v, props[k], root, "%s.%s" % (path, k), errs)
            elif extra is False:
                errs.append("%s：多余字段 %s" % (path, k))
            elif isinstance(extra, dict):
                check_schema(v, extra, root, "%s.%s" % (path, k), errs)
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            errs.append("%s：至少 %d 项" % (path, schema["minItems"]))
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errs.append("%s：最多 %d 项" % (path, schema["maxItems"]))
        if "items" in schema:
            for i, v in enumerate(value):
                check_schema(v, schema["items"], root, "%s[%d]" % (path, i), errs)
    if isinstance(value, str):
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errs.append("%s：格式不对（%s）" % (path, schema["pattern"]))
        if len(value) < schema.get("minLength", 0):
            errs.append("%s：不能为空" % path)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errs.append("%s：不能小于 %s" % (path, schema["minimum"]))
        if "maximum" in schema and value > schema["maximum"]:
            errs.append("%s：不能大于 %s" % (path, schema["maximum"]))
    return errs


def recompute(n, p, errs, tol=0.02):
    """按节点写明的规则，用子节点复算分数，确认树上的每一步都对得上。"""
    for i, c in enumerate(n["children"]):
        recompute(c, "%s.children[%d]" % (p, i), errs, tol)
    if n["status"] != "rated":
        return
    m = n["rule"]["method"]
    kids = [c for c in n["children"] if c["status"] == "rated" and c["score"] is not None]
    want = None
    if n["kind"] == "dimension" and n["id"] == "code_security":
        k = {c["kind"]: c["score"] for c in n["children"]}
        want = min(k["coverage"] + k["overall"], k["cap"])
    elif m == "override":
        want = 0
    elif m == "min" and kids:
        want = min(c["score"] for c in kids)
    elif m == "weighted_mean" and kids:
        tw = sum(c["weight"] or 0 for c in kids)
        if tw > 0:
            want = sum(c["score"] * (c["weight"] or 0) for c in kids) / tw
            if n["kind"] == "coverage":
                want *= 0.9
    if want is not None and abs(want - n["score"]) > tol:
        errs.append("%s：按规则「%s」复算得 %.4f，节点写的是 %s" % (p, n["rule"]["text"], want, n["score"]))


def type_ok(v, t):
    if t == "null":
        return v is None
    if t == "boolean":
        return isinstance(v, bool)
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    if t == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    if t == "string":
        return isinstance(v, str)
    if t == "array":
        return isinstance(v, list)
    if t == "object":
        return isinstance(v, dict)
    return False


def self_check(doc):
    with open(SCHEMA_PATH, encoding="utf-8") as f:
        schema = json.load(f)
    errs = check_schema(doc, schema, schema)
    ids = set(doc["evidence"])

    def walk(x, p):
        if isinstance(x, dict):
            for k, v in x.items():
                if k == "evidenceIds":
                    for e in v:
                        if e not in ids:
                            errs.append("%s.%s：证据 %s 不在证据字典里" % (p, k, e))
                else:
                    walk(v, p + "." + k)
        elif isinstance(x, list):
            for i, v in enumerate(x):
                walk(v, "%s[%d]" % (p, i))
    walk(doc, "$")
    seen = set()

    def tree(n, p):
        if n["id"] in seen:
            errs.append("%s：节点 ID %s 重复" % (p, n["id"]))
        seen.add(n["id"])
        if (n["score"] is not None) and n["status"] != "rated":
            errs.append("%s：只有 rated 的节点才有分数" % p)
        if n["status"] == "rated" and n["score"] is None:
            errs.append("%s：rated 的节点必须有分数" % p)
        if n["term"] is not None and n["term"] not in doc["glossary"]:
            errs.append("%s：条目 %s 不在 glossary 里" % (p, n["term"]))
        if n["score"] is not None:
            q = Fraction(n["scoreExact"])
            if n["scoreText"] != half_up(q) or n["score"] != float(half_up(q)):
                errs.append("%s：三种分数写法不一致（%s／%s／%s）" % (p, n["score"], n["scoreExact"], n["scoreText"]))
        elif n["scoreExact"] is not None or n["scoreText"] is not None:
            errs.append("%s：没有分数时 scoreExact、scoreText 也要为 null" % p)
        for i, c in enumerate(n["children"]):
            tree(c, "%s.children[%d]" % (p, i))
    tree(doc["tree"], "$.tree")
    recompute(doc["tree"], "$.tree", errs)
    dims = [c["id"] for c in doc["tree"]["children"]]
    if dims != ["code_security", "onchain", "business_security", "intelligence"]:
        errs.append("$.tree.children：必须依次是四个维度，现在是 %s" % dims)
    else:
        # 分组是展示信息。只核对现行版本，归档报告仍按其原始维度与分母读取。
        business, intel = doc["tree"]["children"][2:]
        versions = doc["ruleVersions"]
        if versions.get("businessSecurity") in {"0.10", operation.OPERATION_VERSION}:
            rows = [r["data"].get("assetId") for n in business["children"]
                    if n["kind"] == "op_coverage" for r in n["children"]]
            if rows != list(operation.ASSET_LABEL):
                errs.append("业务攻防资产顺序或数量不符")
        if versions.get("businessSecurity") == operation.OPERATION_VERSION:
            # 风险上限取所有采信记录的最小值。防止展示层把文档暂评当成独立核验。
            cap = next((child for child in business["children"] if child["kind"] == "cap"), None)
            if cap:
                records = [item["data"] for item in cap["children"]]
                pending = any(r.get("reviewBasis") == "pending" for r in records)
                provisional = any(r.get("reviewBasis") == "document" and r["capping"] for r in records)
                expected = min((operation.SEVERITY_CAP.get(r["severity"], 100)
                                for r in records if r["capping"]), default=100)
                if cap["score"] != (None if pending else expected):
                    errs.append("保留风险上限与采信记录不符")
                for item in records:
                    if (item["capping"] and item.get("sourceSeverity") in {"critical", "high"}
                            and item.get("reviewBasis") != "independent"
                            and not (item.get("reviewBasis") == "document" and item["severity"] == "medium")):
                        errs.append("自动扫描高危项缺少有效的复核结论")
                for section in (business, doc["tree"]):
                    if bool(section["data"].get("provisional")) != (provisional and section["status"] == "rated"):
                        errs.append("文档暂评标志与复核记录不符")
        if versions.get("intelligence") == operation.INTEL_VERSION:
            items = [x["data"] for x in intel["children"] if x["kind"] == "intel_item"]
            if [(x.get("itemId"), x.get("group")) for x in items] != list(operation.INTEL_GROUP.items()):
                errs.append("情报小项或分组与现行标准不符")
            sup = intel["data"].get("supply")
            if sup is not None:
                deps = sup.get("dependencies") or []
                c = {v: sum(1 for d in deps if d.get("verdict") == v) for v in operation.SUPPLY_VERDICTS}
                unsafe_pen = operation.SUPPLY_UNSAFE_PENALTY if c["unsafe"] > 0 else 0
                ded = unsafe_pen + c["insufficient"] + c["outdated"]
                want_score = max(0, operation.SUPPLY_MAX - ded)
                if (sup.get("counts") != c or sup.get("total") != len(deps) or sup.get("unsafePenalty") != unsafe_pen
                        or sup.get("deduction") != ded or sup.get("score") != want_score or sup.get("max") != operation.SUPPLY_MAX):
                    errs.append("供应链扣分或统计与依赖清单不一致")
                sup_node = next((x for x in intel["children"] if x["id"] == "intelligence/supply"), None)
                if not sup_node or sup_node.get("score") != 2 * want_score:
                    errs.append("供应链节点分数与供应链得分不一致")
            if "supplyCheck" in intel["data"]:
                try:
                    expected = supply_sync.to_supply(intel["data"]["supplyCheck"], doc["tree"]["label"])
                    actual_deps = (sup or {}).get("dependencies") or []
                    if [(d["id"], d["verdict"]) for d in actual_deps] != [(d["id"], d["verdict"]) for d in expected["dependencies"]]:
                        errs.append("供应链回执与导出依赖清单不一致")
                except (KeyError, TypeError, ValueError, AttributeError):
                    errs.append("供应链回执不完整")
    return errs
