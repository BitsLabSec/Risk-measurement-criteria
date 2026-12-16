"""测试 B1 v0.8 赏金/外部审计规则、Layer 0 Collectors 与 Layer 2 Adapters。"""
from __future__ import annotations

import copy
from fractions import Fraction
import importlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "工作流" / "scripts"))

from 复算.supply.replay import operation_input
import supply_sync

code = importlib.import_module("bitsscore")
delivery = importlib.import_module("export")
operation = importlib.import_module("operation")

from collectors.audit_reports import parse_audit_entry, parse_github_tree_html  # noqa: E402
from collectors.attestations import parse_attestation_html  # noqa: E402
from collectors.bounty_scope import parse_bounty_document  # noqa: E402
from adapters.to_b1 import build_b1_operation  # noqa: E402
from adapters.to_c2 import convert_audits_to_c2  # noqa: E402
from adapters.to_i1 import convert_intel_to_i1  # noqa: E402
from adapters.to_onchain import convert_onchain_raw  # noqa: E402


def _load_cetus_b1() -> dict:
    """用适配器迁移真实旧批次的资产行，保留原档供历史测试复算。"""
    source = ROOT / "评估记录" / "cetus" / "cetus-20261126" / "B1-operation.json"
    return build_b1_operation(base_b1=json.loads(source.read_text(encoding="utf-8")))


def _write_minimal_case(tmp_dir: Path, b1: dict, i1: dict | None = None) -> Path:
    case = tmp_dir / "cetus-20261202"
    case.mkdir(parents=True, exist_ok=True)
    t0 = {
        "project": "Cetus Protocol",
        "assessment_id": "cetus-20261202",
        "previous_assessment_id": "无",
        "reason": "first",
        "dimensions": ["business_security", "intelligence"] if i1 else ["business_security"],
        "chains": [{"chain_id": "sui:mainnet", "name": "Sui Mainnet"}],
        "scope_statement": "测试边界校验",
        "known_entries": [],
        "known_repos": ["https://github.com/CetusProtocol/cetus-contracts"],
        "out_of_scope": [],
        "assessor": "UnitTest",
        "date": "2026-12-02",
    }
    (case / "T0-task.json").write_text(json.dumps(t0, ensure_ascii=False, indent=2), encoding="utf-8")
    (case / "B1-operation.json").write_text(json.dumps(b1, ensure_ascii=False, indent=2), encoding="utf-8")
    if i1 is not None:
        (case / "I1-intelligence.json").write_text(json.dumps(i1, ensure_ascii=False, indent=2), encoding="utf-8")
    (case / "gaps.json").write_text(json.dumps({"gaps": []}, ensure_ascii=False), encoding="utf-8")
    return case


class SupplyIntelTests(unittest.TestCase):
    """固定真实评估批次，验证新旧分母、缺证和分组导出。"""

    def test_migration_does_not_overwrite_history(self):
        """旧资产只在历史版本计入，适配器迁移副本和赏金引用。"""
        raw = json.loads((ROOT / "评估记录/cetus/cetus-20261202/B1-operation.json").read_text(encoding="utf-8"))
        raw["bounties"][0]["covered_asset_ids"].append("dependencies")
        migrated = build_b1_operation(base_b1=raw)
        self.assertEqual(len(migrated["assets"]), 8)
        self.assertEqual(len(raw["assets"]), 9)
        self.assertNotIn("dependencies", migrated["bounties"][0]["covered_asset_ids"])
        with self.assertRaises(ValueError):
            operation.score_operation(raw)
        self.assertGreater(operation.score_operation(migrated)["coverage"],
                           operation.score_operation(raw, version="0.9")["coverage"])

    def test_supply_scoring_rules(self):
        """验证 v0.4 50/50 计分规则：存在不安全一次性扣 2，不够安全/已过时各扣 1，未知不扣分。"""
        i1 = convert_intel_to_i1({"identity": {"website": "https://www.cetus.zone/"}})
        self.assertEqual(len(i1["items"]), 14)
        self.assertIsNone(operation.score_intelligence(i1)["supply"])

        deps = [
            {"id": "d1", "name": "安全包", "role": "核心库", "verdict": "safe", "evidence": ["https://example.com/1"]},
            {"id": "d2", "name": "过时包", "role": "预言机", "verdict": "outdated", "evidence": ["https://example.com/2"]},
            {"id": "d3", "name": "不够安全包", "role": "适配器", "verdict": "insufficient", "evidence": ["https://example.com/3"]},
            {"id": "d4", "name": "未知服务", "role": "RPC", "verdict": "unknown", "evidence": ["https://example.com/4"]},
        ]
        i1["supply"] = {"scope": "单元测试", "dependencies": deps}
        res = operation.score_intelligence(i1)
        self.assertEqual(res["supply"]["score"], 48)
        self.assertEqual(res["supply"]["deduction"], 2)
        self.assertEqual(res["supply"]["unsafePenalty"], 0)

        # 存在不安全依赖（无论 1 个还是多个）均一次性扣 2 分。
        i1["supply"]["dependencies"].append(
            {"id": "d5", "name": "不安全包 A", "role": "外链", "verdict": "unsafe", "evidence": ["https://example.com/5"]}
        )
        res_u1 = operation.score_intelligence(i1)
        self.assertEqual(res_u1["supply"]["score"], 46)
        self.assertEqual(res_u1["supply"]["unsafePenalty"], 2)

        i1["supply"]["dependencies"].append(
            {"id": "d6", "name": "不安全包 B", "role": "外链", "verdict": "unsafe", "evidence": ["https://example.com/6"]}
        )
        res_u2 = operation.score_intelligence(i1)
        self.assertEqual(res_u2["supply"]["score"], 46)
        self.assertEqual(res_u2["supply"]["unsafePenalty"], 2)

        # 重复 ID 在校验阶段报错
        with tempfile.TemporaryDirectory() as tmp:
            bad = copy.deepcopy(i1)
            bad["supply"]["dependencies"].append(dict(deps[0]))
            case = _write_minimal_case(Path(tmp), _load_cetus_b1(), bad)
            errors, _ = code.validate(str(case), upto="I1", quiet=True)
            self.assertTrue(any("重复" in x for x in errors), errors)

    def test_automated_review(self):
        """用归档 NAVI 输入核验未复核、文档暂评和独立复核三个分支，不修改原始记录。"""
        src = ROOT / "评估记录/navi/navi-20261202"
        b1 = operation_input(src, ROOT / "复算/supply/navi-20261215")
        finding = b1["findings"][0]
        original = copy.deepcopy(b1)
        result = operation.score_operation(b1)
        self.assertEqual((result["cap"], result["provisional"]), (79, True))
        self.assertEqual(b1, original)
        self.assertEqual(operation.score_operation(b1, version="0.10")["cap"], 49)
        review = finding.pop("review")
        for severity, expected in [("high", 49), ("critical", 0)]:
            finding["severity"] = severity
            unresolved = operation.score_operation(b1)
            self.assertIsNone(unresolved["cap"])
            self.assertIsNone(unresolved["final"])
            finding["review"] = dict(review, severity=severity)
            with self.assertRaises(ValueError):
                operation.score_operation(b1)
            finding["review"]["basis"] = "independent"
            with self.assertRaises(ValueError):
                operation.score_operation(b1)
            # 仅单元测试验证独立材料的处理，复算数据从未写入这条引用。
            finding["review"]["reference"] = "file:tests/independent-review"
            self.assertEqual(operation.score_operation(b1)["cap"], expected)
            del finding["review"]
        finding["centralization_only"] = True
        self.assertEqual(operation.score_operation(b1)["cap"], 79)

    def test_supply_receipts(self):
        """检查真实归档回执可复现依赖清单与计分，拒收其他网络、重复包、缺少版本或混入其他项目。"""
        for slug, (name, _) in supply_sync.PROJECTS.items():
            folder = ROOT / "复算/supply" / (slug + "-20261215")
            receipt = code.jload(folder / "supply-check.json")
            supply = supply_sync.to_supply(receipt, name)
            self.assertEqual(supply, code.jload(folder / "supply.json"))
            # 历史检查点的内部入口不能通过父子引用再次混入供应链，关联产品保留一次。
            names = [p["name_en"] for p in supply["dependencies"]]
            if slug == "navi":
                self.assertFalse({"NAVI Lending", "NAVI Oracle"}.intersection(names))
                self.assertEqual(names.count("Volo liquid staking"), 1)
            elif slug == "cetus":
                self.assertFalse({"Cetus CLMM", "Cetus IntegerMate", "Cetus MoveSTL"}.intersection(names))
            invalid = copy.deepcopy(receipt)
            invalid["packages"][0]["relationship"] = "dependency"
            with self.assertRaises(ValueError):
                supply_sync.to_supply(invalid, name)
            self.assertEqual(receipt, code.jload(folder / "deliverable.json")["tree"]["children"][3]["data"]["supplyCheck"])
            for field, value in (("network", "sui:testnet"), ("project", "other"),
                                 ("packages", receipt["packages"] * 2)):
                with self.assertRaises(ValueError):
                    supply_sync.to_supply({**receipt, field: value}, name)
            # 从真实回执移除比较基线后，必须拒绝继续使用原来的已过时结论。
            for package in receipt["packages"]:
                if package["verdict"] == "outdated":
                    invalid = copy.deepcopy(receipt)
                    row = next(p for p in invalid["packages"] if p["address"] == package["address"])
                    for source in row["sources"]:
                        if source.get("audit"):
                            source["audit"].pop("sourceDiff", None)
                    with self.assertRaises(ValueError):
                        supply_sync.to_supply(invalid, name)
            receipt["packages"][0]["version"] = None
            with self.assertRaises(ValueError):
                supply_sync.to_supply(receipt, name)

    def test_recorded_supply_replays(self):
        """逐项目核对原快照、非改动维度、归档证据和新交付供应链扣分。"""
        for slug in ("navi", "aave-v3", "cetus", "fraxlend"):
            with self.subTest(project=slug):
                folder = ROOT / "复算/supply" / (slug + "-20261215")
                src = ROOT / "评估记录" / slug / (slug + "-20261202")
                old = code.jload(src / "deliverable.json")
                doc = code.jload(folder / "deliverable.json")
                self.assertEqual(doc["snapshots"], old["snapshots"])
                self.assertEqual(doc["tree"]["children"][1], old["tree"]["children"][1])
                self.assertEqual(doc["tree"]["children"][0]["scoreExact"], old["tree"]["children"][0]["scoreExact"])
                # 细化后的代码职责必须携带大类与子模块分类（不变量当前留空）
                resps = [r for t in doc["tree"]["children"][0]["children"][0]["children"] for r in t["children"]]
                self.assertTrue(resps and all(r["data"].get("category") and r["data"].get("subModule") for r in resps))
                self.assertTrue(all(not r["data"].get("invariants") for r in resps))
                business, intel = doc["tree"]["children"][2:]
                b1 = operation_input(src, folder)
                i1 = code.jload(src / "I1-intelligence.json")
                i1["supply"] = code.jload(folder / "supply.json")
                self.assertEqual(operation.score_operation(b1)["final"], Fraction(business["scoreExact"]))
                self.assertEqual(operation.score_intelligence(i1)["final"], Fraction(intel["scoreExact"]))
                self.assertEqual(delivery.self_check(doc), [])
                intel["data"]["supply"]["score"] -= 1
                self.assertTrue(any("供应链" in e for e in delivery.self_check(doc)))


class B1V08EngineTests(unittest.TestCase):
    """验证 B1 v0.8 对活跃 Web Bounty 与外部 Web 审计的确定性支持及安全拦截。"""

    def test_web_app_bounty_raises_score_and_exports_valid_deliverable(self):
        base = _load_cetus_b1()
        old_score = operation.score_operation(base)["final"]
        web_bounty = {
            "platform": "HackenProof",
            "title": "Cetus Web App Program",
            "url": "https://hackenproof.com/programs/cetus-web",
            "active": True,
            "scope_kind": "web_app",
            "max_reward_usd": 10000.0,
            "in_scope_targets": ["https://app.cetus.zone", "*.cetus.zone"],
            "out_of_scope": [],
            "covered_asset_ids": ["frontend", "api"],
            "covered_services": ["auth", "signing", "transaction", "business", "resilience"],
            "verified_date": "2026-12-02",
            "evidence": ["https://hackenproof.com/programs/cetus-web"],
        }
        upgraded = build_b1_operation(base_b1=base, bounties=[web_bounty], verified_date="2026-12-02")
        new_res = operation.score_operation(upgraded)
        self.assertGreater(new_res["final"], old_score)
        self.assertEqual(new_res["gate"], 100)

        with tempfile.TemporaryDirectory() as tmp:
            case = _write_minimal_case(Path(tmp), upgraded)
            errs, _ = code.validate(str(case), quiet=True)
            self.assertEqual(errs, [])
            b1 = upgraded
            data = {
                "T0-task.json": json.loads((case / "T0-task.json").read_text(encoding="utf-8")),
                "B1-operation.json": b1,
                "I1-intelligence.json": {},
                "gaps.json": {"gaps": []},
            }
            doc = delivery.build(data, None, None, b2=new_res, i2=None)
            self.assertEqual(delivery.self_check(doc), [])
            biz_dim = next(d for d in doc["tree"]["children"] if d["id"] == "business_security")
            self.assertEqual(biz_dim["data"]["ruleVersion"], "0.11")
            self.assertEqual(len(biz_dim["data"]["bounties"]), 1)
            fe_sign = next(
                c for r in biz_dim["children"][0]["children"] if r["id"].endswith("/frontend")
                for c in r["children"] if c["data"]["service"] == "signing"
            )
            self.assertEqual(fe_sign["data"]["bountyIds"], ["BB01"])
            self.assertIn("bug_bounty", fe_sign["data"]["coverageSources"])

    def test_smart_contract_only_bounty_rejected_for_non_contract_assets(self):
        base = _load_cetus_b1()
        bad = copy.deepcopy(base)
        bad["bounties"] = [
            {
                "id": "BB01",
                "platform": "Immunefi",
                "title": "Smart Contract Only Bounty",
                "url": "https://immunefi.com/bug-bounty/example/",
                "active": True,
                "scope_kind": "smart_contract_only",
                "max_reward_usd": 1000000.0,
                "in_scope_targets": ["https://github.com/example/core"],
                "out_of_scope": ["Websites and frontend excluded"],
                "covered_asset_ids": ["frontend"],
                "covered_services": ["signing"],
                "verified_date": "2026-12-02",
                "evidence": ["https://immunefi.com/bug-bounty/example/"],
            }
        ]
        bad["assets"][4]["cells"][1]["status"] = "covered"
        bad["assets"][4]["cells"][1]["bounty_ids"] = ["BB01"]
        with tempfile.TemporaryDirectory() as tmp:
            case = _write_minimal_case(Path(tmp), bad)
            errs, _ = code.validate(str(case), quiet=True)
            self.assertTrue(any("smart_contract_only" in e for e in errs), errs)

    def test_inactive_bounty_rejected_by_validate(self):
        base = _load_cetus_b1()
        bad = copy.deepcopy(base)
        bad["bounties"] = [
            {
                "id": "BB01",
                "platform": "HackenProof",
                "title": "Paused Web Bounty",
                "url": "https://hackenproof.com/programs/paused",
                "active": False,
                "scope_kind": "web_app",
                "max_reward_usd": 5000.0,
                "in_scope_targets": ["https://app.example.com"],
                "out_of_scope": [],
                "covered_asset_ids": ["frontend"],
                "covered_services": ["signing"],
                "verified_date": "2026-12-02",
                "evidence": ["https://hackenproof.com/programs/paused"],
            }
        ]
        bad["assets"][4]["cells"][1]["status"] = "covered"
        bad["assets"][4]["cells"][1]["bounty_ids"] = ["BB01"]
        with tempfile.TemporaryDirectory() as tmp:
            case = _write_minimal_case(Path(tmp), bad)
            errs, _ = code.validate(str(case), quiet=True)
            self.assertTrue(any("非活跃状态" in e for e in errs), errs)

    def test_external_web_audit_maps_to_external_audit_source(self):
        base = _load_cetus_b1()
        ext_audit = {
            "title": "Aave Accounts & App Security Assessment",
            "firm": "Zellic",
            "date": "2026-09-15",
            "type": "external_web_audit",
            "target_domain": "web_app",
            "url": "https://aave.com/security",
            "covered_asset_ids": ["frontend"],
            "covered_services": ["signing"],
        }
        upgraded = build_b1_operation(base_b1=base, external_audits=[ext_audit], verified_date="2026-12-02")
        res = operation.score_operation(upgraded)
        fe_row = next(r for r in res["rows"] if r["asset_id"] == "frontend")
        sign_cell = next(c for c in fe_row["cells"] if c["service"] == "signing")
        self.assertEqual(sign_cell["status"], "covered")
        self.assertIn("external_audit", sign_cell["coverage_sources"])


class CollectorsAndAdaptersTests(unittest.TestCase):
    """验证 Layer 0 解析器与 Layer 2 转换器的确定性行为与端到端校验。"""

    def test_bounty_parsers_distinguish_contract_only_vs_web_app(self):
        immunefi_html = """
        <html><head><title>Aave Bug Bounties | Immunefi</title></head>
        <body>
          <h1>Maximum Bounty $5,000,000</h1>
          <div>Assets in Scope: github.com/aave-dao/aave-v3-origin Smart Contracts</div>
          <div>Out of Scope: Websites and applications, DNS, servers of websites are excluded.</div>
        </body></html>
        """
        aave_b = parse_bounty_document("Immunefi", "https://immunefi.com/bug-bounty/aave/", immunefi_html, verified_date="2026-12-02")
        self.assertEqual(aave_b["scope_kind"], "smart_contract_only")
        self.assertEqual(aave_b["covered_asset_ids"], [])
        self.assertTrue(aave_b["out_of_scope"])

        hp_html = """
        <html><head><title>Cetus Web | HackenProof</title></head>
        <body>
          <div>Web Application Bug Bounty Program Rewards up to $10,000</div>
          <div>In Scope: https://app.cetus.zone *.cetus.zone XSS CSRF API authentication</div>
        </body></html>
        """
        cetus_b = parse_bounty_document("HackenProof", "https://hackenproof.com/programs/cetus-web", hp_html, verified_date="2026-12-02")
        self.assertIn(cetus_b["scope_kind"], ("web_app", "full_stack"))
        self.assertIn("frontend", cetus_b["covered_asset_ids"])
        self.assertIn("https://app.cetus.zone", cetus_b["in_scope_urls"])

        frax_html = """
        <html><head><title>Frax Bug Bounty | Frax Docs</title></head>
        <body>
          <div>Max reward $10,000,000 Smart contracts Fraxlend in scope.</div>
          <div>Frontend UI bugs and server-side backend code are out of scope.</div>
        </body></html>
        """
        frax_b = parse_bounty_document("Official", "https://docs.frax.finance/smart-contracts/bug-bounty", frax_html, verified_date="2026-12-02")
        self.assertEqual(frax_b["scope_kind"], "smart_contract_only")
        self.assertEqual(frax_b["covered_asset_ids"], [])

    def test_audit_report_parser_extracts_firm_date_and_commit(self):
        sha = "4e6147ed5584" + "a" * 28
        e1 = parse_audit_entry(
            "OtterSec_NAVI_Audit_2024-03-15.pdf",
            "https://github.com/naviprotocol/navi-smart-contracts/blob/main/audits/OtterSec_NAVI_Audit_2024-03-15.pdf",
            f"Target commit: {sha}",
        )
        self.assertEqual(e1["firm"], "OtterSec")
        self.assertEqual(e1["date"], "2024-03-15")
        self.assertEqual(e1["commit_candidates"], [sha])
        self.assertEqual(e1["target_domain"], "smart_contract")

        e2 = parse_audit_entry("Zellic Aave Accounts Frontend Review Nov 2025", "https://aave.com/security")
        self.assertEqual(e2["firm"], "Zellic")
        self.assertEqual(e2["date"], "2025-11-01")
        self.assertEqual(e2["type"], "external_web_audit")

    def test_to_i1_converts_both_collector_and_intel_puller_inputs(self):
        collector_intel = {
            "query": "DemoProtocol",
            "fetchedAt": "2026-12-02T00:00:00Z",
            "identity": {
                "website": "https://demo.fi",
                "twitter": "https://x.com/demofi",
                "discord": "https://discord.gg/demo",
            },
            "tvl": {"usd": 1234567.89},
            "token": {"priceUsd": 1.25, "marketCapUsd": 50000000},
            "dexPools": [{"pair": "DEMO/USDC", "dex": "uniswap", "chain": "ethereum", "url": "https://dexscreener.com/eth/1"}],
            "audits": [{"firm": "OtterSec", "date": "2024-01-01", "reportUrl": "https://demo.fi/audit.pdf"}],
            "bounties": [{"platform": "Immunefi", "url": "https://immunefi.com/bug-bounty/demo/"}],
            "incidents": [{"date": "2025-05-01", "title": "Flash Hack", "url": "https://defillama.com/hacks"}],
            "opensource": {"repos": [{"url": "https://github.com/demo/core"}]},
            "governance": {"snapshotSpace": "demo.eth"},
            "domains": [{"host": "app.demo.fi", "source": "crtsh"}],
            "sources": [
                {"id": "defillama", "ok": True, "url": "https://defillama.com/protocol/demo"},
                {"id": "coingecko", "ok": True, "url": "https://www.coingecko.com/en/coins/demo"},
                {"id": "dexscreener", "ok": True, "url": "https://dexscreener.com/eth/1"},
                {"id": "hacks", "ok": True, "url": "https://defillama.com/hacks"},
                {"id": "governance", "ok": True, "url": "https://snapshot.org/#/demo.eth"},
                {"id": "crtsh", "ok": True, "url": "https://crt.sh/?q=%25.demo.fi"},
            ],
        }
        i1 = convert_intel_to_i1(collector_intel)
        self.assertEqual(len(i1["items"]), 14)
        self.assertTrue(any(f["code"] == "STALE_AUDIT" for f in i1["operator_flags"]))
        self.assertTrue(any(f["code"] == "ATTACK_HISTORY" for f in i1["operator_flags"]))
        with tempfile.TemporaryDirectory() as tmp:
            case = _write_minimal_case(Path(tmp), _load_cetus_b1(), i1=i1)
            errs, _ = code.validate(str(case), quiet=True)
            self.assertEqual(errs, [])

    def test_to_c2_and_to_onchain_generate_structured_outputs(self):
        audits = {
            "reports": [
                {"title": "V1 Audit", "firm": "Trail of Bits", "date": "2023-01-10", "type": "audit", "target_domain": "smart_contract", "url": "https://example.com/v1.pdf", "commit_candidates": []},
                {"title": "Web Security", "firm": "Zellic", "date": "2025-08-01", "type": "external_web_audit", "target_domain": "web_app", "url": "https://example.com/web.pdf", "commit_candidates": []},
            ]
        }
        c2, gaps = convert_audits_to_c2(audits, p2_sources={"sources": [{"id": "S01", "local_path": "cache"}]})
        self.assertEqual(len(c2["reports"]), 1)
        self.assertEqual(c2["reports"][0]["id"], "AR01")
        self.assertEqual(len(gaps), 1)
        self.assertEqual(gaps[0]["step"], "C2")

        p1 = {"deployments": [{"id": "I01", "actual_code": "0x1111111111111111111111111111111111111111", "status": "confirmed"}]}
        p3 = {"businesses": [{"id": "BZ01", "name": "Lending", "user_entries": ["Pool::supply"]}], "modules": [{"id": "M01", "is_external": False}]}
        raw_sum = {
            "chain_id": "evm:1",
            "snapshot": {"block_number": 26482961, "block_hash": "0xabc", "time_utc": "2026-11-24T05:36:23Z"},
            "safes": [{"address": "0x2222222222222222222222222222222222222222", "threshold": 4, "owners": ["0x3333333333333333333333333333333333333333"], "raw_file": "证据/raw/safe-0x2222.json"}],
            "proxies": [],
        }
        o1, o2, o3 = convert_onchain_raw(raw_sum, p1_baseline=p1, p3_modules=p3)
        self.assertEqual(o1["snapshots"][0]["block_or_checkpoint"], "26482961")
        self.assertEqual(len(o2["targets"]), 1)
        self.assertEqual(o3["readings"][0]["evidence"], "file:证据/raw/safe-0x2222.json")

        # 验证 smart_contract_only 赏金不会被 to_b1 提升到 frontend
        contract_bounty = {
            "platform": "Frax Docs",
            "title": "Frax Contract Bounty",
            "url": "https://docs.frax.finance/smart-contracts/bug-bounty",
            "active": True,
            "scope_kind": "smart_contract_only",
            "max_reward_usd": 10000000.0,
            "in_scope_targets": ["https://github.com/FraxFinance/fraxlend"],
            "out_of_scope": ["Frontend UI excluded"],
            "covered_asset_ids": ["frontend"],
            "covered_services": ["signing"],
            "verified_date": "2026-12-02",
            "evidence": ["https://docs.frax.finance/smart-contracts/bug-bounty"],
        }
        base = _load_cetus_b1()
        merged = build_b1_operation(base_b1=base, bounties=[contract_bounty])
        self.assertEqual(operation.score_operation(merged)["final"], operation.score_operation(base)["final"])

    def test_hackenproof_chrome_filtered_and_github_tree_html_parsed(self):
        sc_html = """
        <html><head><title>Cetus Smart Contracts: Program Info | HackenProof</title></head>
        <body>
          <header><a href="https://www.forbes.com/sites/press/">Forbes</a></header>
          <section>In scope Target Type Severity https://github.com/hackenproof-public/cetus-contract-bounty Smart Contract Critical
          Focus Area OUT OF SCOPE VULNERABILITIES: Smart Contracts Theoretical bugs</section>
          <footer><a href="https://www.facebook.com/hackenproof">FB</a></footer>
        </body></html>
        """
        sc = parse_bounty_document("HackenProof", "https://hackenproof.com/programs/cetus-smart-contracts", sc_html, verified_date="2026-12-02")
        self.assertEqual(sc["scope_kind"], "smart_contract_only")
        self.assertEqual(sc["covered_asset_ids"], [])
        self.assertEqual(sc["in_scope_urls"], [])

        web_html = """
        <html><head><title>Cetus Web: Program Info | HackenProof</title></head>
        <body>
          <header><a href="https://www.forbes.com/sites/press/">Forbes</a></header>
          <section>In scope Target Type Severity https://app.cetus.zone Web Critical *.cetus.zone Web Medium
          Focus Area IN SCOPE VULNERABILITIES: WEB, MOBILE XSS</section>
          <footer><a href="https://www.facebook.com/hackenproof">FB</a></footer>
        </body></html>
        """
        web = parse_bounty_document("HackenProof", "https://hackenproof.com/programs/cetus-web", web_html, verified_date="2026-12-02")
        self.assertIn("frontend", web["covered_asset_ids"])
        self.assertEqual(web["in_scope_urls"], ["https://app.cetus.zone"])
        self.assertIn("*.cetus.zone", web["in_scope_domains"])

        gh_html = """
        <div>
          <a href="/CetusProtocol/Audit/blob/main/OtterSec_Cetus_CLMM_2023-05-01.pdf">pdf</a>
          <a href="/OtherOrg/Other/blob/main/ignore.pdf">ignore</a>
        </div>
        """
        entries = parse_github_tree_html(gh_html, "CetusProtocol", "Audit", "main")
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["firm"], "OtterSec")
        self.assertEqual(entries[0]["date"], "2023-05-01")

    def test_dao_governance_principal_behind_timelock_scores_deterministically(self):
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "工作流" / "scripts"))
        import onchain

        o4 = {
            "principals": [
                {"id": "PR05", "chain_id": "evm:1", "address": "0xdabad81af85554e9ae636395611c58f7ec1aaec5", "kind": "dao_governance", "threshold": 0, "members": [], "reading_ids": [], "delay_seconds": 0},
                {"id": "PR01", "chain_id": "evm:1", "address": "0x5300a1a15135ea4dc7ad5a167152c01efc9b192a", "kind": "timelock", "threshold": 1, "members": [{"principal_id": "PR05", "weight": 1}], "reading_ids": [], "delay_seconds": 86400},
            ],
            "paths": [
                {"id": "PA01", "business_ids": ["BZ01"], "consequence": "H1", "control_ids": ["K01"], "description": "DAO + 24h Timelock", "approver_ids": ["PR01"], "initiator_ids": [], "delay_seconds": 86400, "delay_public": "yes", "delay_bypass": "no", "exit_closable_in_delay": "no", "h1_rate_limited": "no", "h1_covers_all_assets": "yes", "h3_auto_expire": "na", "reading_ids": [], "evidence": []},
            ],
            "absent": [],
        }
        res = onchain.evaluate_paths(o4)
        self.assertEqual(res[0]["keys"], 2)
        self.assertEqual(res[0]["effective_delay_s"], 86400)
        self.assertEqual(res[0]["score"], 85)

    def test_soc2_variants_tsc_caps_and_collector_adapter_export(self):
        base = _load_cetus_b1()

        # 1. Full SOC 2 Type II + Security/Availability/ProcessingIntegrity -> ops covered, backend partial
        att_full = {
            "standard": "soc2_type2",
            "trust_criteria": ["security", "availability", "processing_integrity"],
            "issuer": "BigFour CPA LLP",
            "entity_scope": "Protocol Labs Inc.",
            "system_scope": "Production Web & Backend Infrastructure",
            "period_start": "2026-01-01",
            "period_end": "2026-11-30",
            "active": True,
            "opinion": "unqualified",
            "verification_level": "full_report_reviewed",
            "covered_asset_ids": ["ops", "backend"],
            "covered_services": ["auth", "privileged", "resilience", "business"],
            "verified_date": "2026-12-03",
            "url": "https://example.org/trust",
            "evidence": ["https://example.org/trust"],
        }
        b1_full = build_b1_operation(base_b1=base, attestations=[att_full], verified_date="2026-12-03")
        with tempfile.TemporaryDirectory() as tmp:
            case = _write_minimal_case(Path(tmp), b1_full)
            errs, _ = code.validate(str(case), quiet=True)
            self.assertEqual(errs, [])
            b2_full = operation.score_operation(b1_full)
            ops_row = next(r for r in b2_full["rows"] if r["asset_id"] == "ops")
            be_row = next(r for r in b2_full["rows"] if r["asset_id"] == "backend")
            ops_priv = next(c for c in ops_row["cells"] if c["service"] == "privileged")
            be_biz = next(c for c in be_row["cells"] if c["service"] == "business")
            self.assertEqual(ops_priv["status"], "covered")
            self.assertIn("compliance_attestation", ops_priv["coverage_sources"])
            self.assertEqual(be_biz["status"], "partial")
            data = {
                "T0-task.json": json.loads((case / "T0-task.json").read_text(encoding="utf-8")),
                "B1-operation.json": b1_full,
                "I1-intelligence.json": {},
                "gaps.json": {"gaps": []},
            }
            doc = delivery.build(data, None, None, b2=b2_full, i2=None)
            self.assertEqual(delivery.self_check(doc), [])
            biz_dim = next(d for d in doc["tree"]["children"] if d["id"] == "business_security")
            self.assertEqual(len(biz_dim["data"]["attestations"]), 1)

            # backend 不能因为 SOC 2 被强行记为 covered
            bad_be = copy.deepcopy(b1_full)
            for row in bad_be["assets"]:
                if row["asset_id"] == "backend":
                    row["cells"][0]["status"] = "covered"
            (case / "B1-operation.json").write_text(json.dumps(bad_be, ensure_ascii=False, indent=2), encoding="utf-8")
            errs_be, _ = code.validate(str(case), quiet=True)
            self.assertTrue(any("partial" in e for e in errs_be), errs_be)

        # 2. Type I / SOC 3 / public_disclosure_only / qualified opinion 都必须封顶 partial
        for std, vlevel, opinion in [
            ("soc2_type1", "full_report_reviewed", "unqualified"),
            ("soc2_plus_type1", "full_report_reviewed", "unqualified"),
            ("soc3", "full_report_reviewed", "unqualified"),
            ("soc2_type2", "public_disclosure_only", "unqualified"),
            ("soc2_plus_type2", "full_report_reviewed", "qualified"),
            ("iso27001", "public_disclosure_only", "unqualified"),
        ]:
            merged = build_b1_operation(
                base_b1=base,
                attestations=[{
                    "standard": std,
                    "trust_criteria": ["security", "availability"],
                    "active": True,
                    "opinion": opinion,
                    "verification_level": vlevel,
                    "covered_asset_ids": ["ops"],
                    "covered_services": ["auth", "privileged", "resilience"],
                    "url": "https://example.org/trust",
                }],
            )
            b2_var = operation.score_operation(merged)
            ops_auth = next(c for r in b2_var["rows"] if r["asset_id"] == "ops" for c in r["cells"] if c["service"] == "auth")
            self.assertEqual(ops_auth["status"], "partial", (std, vlevel, opinion))

            bad_var = copy.deepcopy(merged)
            for row in bad_var["assets"]:
                if row["asset_id"] == "ops":
                    row["cells"][0]["status"] = "covered"
            with tempfile.TemporaryDirectory() as tmp:
                case = _write_minimal_case(Path(tmp), bad_var)
                errs_v, _ = code.validate(str(case), quiet=True)
                self.assertTrue(any("partial" in e for e in errs_v), (std, vlevel, opinion, errs_v))

        # 3. 缺 availability 时拒绝 resilience；SOC 1 与跨界 frontend/signing 严格拦截
        with tempfile.TemporaryDirectory() as tmp:
            no_avail = build_b1_operation(
                base_b1=base,
                attestations=[{
                    "standard": "soc2_type2",
                    "trust_criteria": ["security"],
                    "active": True,
                    "opinion": "unqualified",
                    "verification_level": "full_report_reviewed",
                    "covered_asset_ids": ["ops"],
                    "covered_services": ["auth", "privileged"],
                    "url": "https://example.org/trust",
                }],
            )
            no_avail["attestations"][0]["covered_services"].append("resilience")
            no_avail["assets"][7]["cells"][5]["status"] = "covered"
            no_avail["assets"][7]["cells"][5]["attestation_ids"] = ["AT01"]
            case = _write_minimal_case(Path(tmp), no_avail)
            errs_av, _ = code.validate(str(case), quiet=True)
            self.assertTrue(any("Trust Services Criteria" in e for e in errs_av), errs_av)

            soc1 = copy.deepcopy(base)
            soc1["attestations"] = [{
                "id": "AT01",
                "standard": "soc1_type2",
                "trust_criteria": ["security"],
                "issuer": "CPA",
                "entity_scope": "Entity",
                "system_scope": "Financial Controls",
                "period_start": "2026-01-01",
                "period_end": "2026-11-01",
                "active": True,
                "opinion": "unqualified",
                "verification_level": "full_report_reviewed",
                "covered_asset_ids": ["ops"],
                "covered_services": ["auth"],
                "verified_date": "2026-12-03",
                "url": "https://example.org/soc1",
                "evidence": ["https://example.org/soc1"],
            }]
            soc1["assets"][7]["cells"][0]["status"] = "partial"
            soc1["assets"][7]["cells"][0]["attestation_ids"] = ["AT01"]
            (case / "B1-operation.json").write_text(json.dumps(soc1, ensure_ascii=False, indent=2), encoding="utf-8")
            errs_s1, _ = code.validate(str(case), quiet=True)
            self.assertTrue(any("soc1_type2" in e for e in errs_s1), errs_s1)

        # 4. Collector 解析 HTML 提取多个 SOC 2 / ISO 27001 变体与 TSC
        html = """
        <html><body>
          <p>Aave Labs maintains SOC 2 Type II attestation covering Security, Availability, and Confidentiality.</p>
          <p>Also certified under ISO/IEC 27001:2022 and publishes SOC 3 summary.</p>
        </body></html>
        """
        parsed = parse_attestation_html(html, source_url="https://aave.com/security", entity_scope="Aave Labs")
        stds = {x["standard"] for x in parsed}
        self.assertIn("soc2_type2", stds)
        self.assertIn("iso27001", stds)
        self.assertIn("soc3", stds)
        soc2 = next(x for x in parsed if x["standard"] == "soc2_type2")
        self.assertEqual(soc2["trust_criteria"], ["security", "availability", "confidentiality"])
        self.assertEqual(soc2["verification_level"], "public_disclosure_only")

    def test_c3_forbidden_identifier_rejected_by_validate(self):
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            case = Path(tmp) / "cetus-20261202"
            shutil.copytree(ROOT / "评估记录" / "cetus" / "cetus-20261202", case)
            c3 = json.loads((case / "C3-semantic-changes.json").read_text(encoding="utf-8"))
            c3["changes"].append({
                "change_id": "CH-deadbeef01",
                "report_id": "AR01",
                "production_path": "sources/pool.move",
                "audited_lines": "1-1",
                "production_lines": "1-1",
                "enclosing_symbol": "dummy",
                "diff_preview": "+ mapping(address => uint256)",
                "semantic_change": "yes",
                "identifiers": ["sol", "mapping"],
                "reason": "test forbidden C3 identifiers",
            })
            (case / "C3-semantic-changes.json").write_text(json.dumps(c3, ensure_ascii=False, indent=2), encoding="utf-8")
            errs, _ = code.validate(str(case), quiet=True)
            self.assertTrue(any("C3-semantic-changes.json" in e and "sol, mapping" in e for e in errs), errs)


if __name__ == "__main__":
    unittest.main()
