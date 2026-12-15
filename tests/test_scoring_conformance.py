"""用冻结标准中的独立算例核对正式计算模块，禁止用前端旧分数作预期值。

执行：python -m unittest discover -s tests -v。
测试不连接链、不修改评估记录；正例和反例分别检查权重、缺项、权限路径、
业务攻防封顶及盘外计分。生产评估仍通过 bitsscore.py 完成校验和导出。
"""
from __future__ import annotations

from decimal import Decimal
from fractions import Fraction
import importlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "工作流" / "scripts"))
code = importlib.import_module("bitsscore")
delivery = importlib.import_module("export")
onchain = importlib.import_module("onchain")
operation = importlib.import_module("operation")

CASES = (
    ("navi", "navi-20261126"),
    ("cetus", "cetus-20261126"),
    ("aave-v3", "aave-v3-20261125"),
    ("fraxlend", "fraxlend-20261125"),
)


def load_case(project: str, assessment: str, filename: str) -> dict:
    """读取被核对批次的原始 JSON；使用固定评估 ID，避免混入其他快照。"""
    return json.loads((ROOT / "评估记录" / project / assessment / filename).read_text(encoding="utf-8"))


def root_dimensions(scores: tuple[int, int, int, int]) -> list[dict]:
    """构造独立四维算例，顺序是代码、链上、业务攻防、盘外，分数单位为百分制。"""
    return [
        {"id": name, "status": "rated", "scoreExact": str(score)}
        for name, score in zip(("code_security", "onchain", "business_security", "intelligence"), scores)
    ]


def operation_case(statuses: tuple[str, ...] = ("covered",)) -> dict:
    """构造单资产行以隔离覆盖公式；未知和 N/A 仍保留原状态，不能算作通过。"""
    return {
        "assets": [{"asset_id": "api", "weight": 5, "weight_basis": "测试算例", "scope": "独立规则算例",
                    "cells": [{"status": status, "sub_covered": 0, "sub_total": 0} for status in statuses]}],
        "critical_checks": [],
        "findings": [],
    }


def eoa(number: int) -> dict:
    """为权限算例生成不同的签名地址，避免把同一密钥在不同多签里重复计数。"""
    return {"id": f"PR{number:02}", "kind": "eoa", "chain_id": "evm:1", "address": f"0x{number:040x}",
            "threshold": 0, "members": [], "delay_seconds": 0}


def multisig(number: int, members: list[dict], threshold: int) -> dict:
    """构造带权多签；门限和成员权重直接交由正式 min_keys 函数处理。"""
    return {**eoa(number), "kind": "multisig", "threshold": threshold,
            "members": [{"principal_id": member["id"], "weight": 1} for member in members]}


def permission_path(consequence: str = "H1") -> dict:
    """构造可达权限路径，默认单签、无延时、可影响全部资产；各测试显式修改条件。"""
    return {"id": "PA01", "business_ids": ["BZ01"], "consequence": consequence, "description": "规则算例",
            "approver_ids": ["PR01"], "initiator_ids": [], "delay_seconds": 0,
            "delay_public": "na", "delay_bypass": "na", "exit_closable_in_delay": "na",
            "h1_rate_limited": "no", "h1_covers_all_assets": "yes", "h3_auto_expire": "no"}


class SkeletonConformance(unittest.TestCase):
    """评分骨架第 4 节：四维汇总、缺项和精确舍入。"""

    def test_fixed_weights(self):
        """100/80/60/40 的独立算例应为 76，顺序变化也不改变维度权重。"""
        dims = root_dimensions((100, 80, 60, 40))
        self.assertEqual(delivery.overall(dims)[0], Fraction(76))
        self.assertEqual(delivery.overall(list(reversed(dims)))[0], Fraction(76))

    def test_missing_dimension_never_redistributes_its_weight(self):
        """逐一缺失每个维度时都必须待定，不能补零、等权或用旧结果回填。"""
        for index in range(4):
            dims = root_dimensions((100, 80, 60, 40))
            dims[index].update(status="not_assessed", scoreExact=None)
            total, result = delivery.overall(dims)
            self.assertIsNone(total)
            self.assertEqual(result["status"], "pending")
            self.assertEqual(result["missingDimensions"], [dims[index]["id"]])

    def test_half_up_rounding(self):
        """最终显示按精确值 half-up，不能用二进制浮点或银行家舍入。"""
        self.assertEqual(delivery.half_up(Fraction(2469, 200)), "12.35")
        self.assertEqual(delivery.half_up(Fraction(24689, 2000)), "12.34")

    def test_all_grade_boundaries(self):
        """冻结表中的全部十五个下界与下界前 0.01 必须落在正确档位。"""
        cases = [(97, "SSS"), (93, "SS"), (90, "S"), (87, "AAA"), (83, "AA"), (80, "A"),
                 (77, "BBB"), (73, "BB"), (70, "B"), (67, "CCC"), (63, "CC"), (60, "C"),
                 (40, "DDD"), (20, "DD"), (0, "D")]
        for index, (score, grade) in enumerate(cases):
            self.assertEqual(delivery.overall(root_dimensions((score,) * 4))[1]["grade"], grade)
            if index + 1 < len(cases):
                below = Fraction(score) - Fraction(1, 100)
                self.assertEqual(delivery.overall(root_dimensions((below,) * 4))[1]["grade"], cases[index + 1][1])


class PermissionConformance(unittest.TestCase):
    """评分骨架第 3 节：最少密钥、延时、可恢复 H3 和致命项候选。"""

    def test_delay_and_key_boundaries(self):
        """单签与多签分别跨过 24/48 小时边界，严格使用冻结的六个档位。"""
        for keys, expected in ((1, (0, 40, 50)), (2, (80, 85, 95))):
            for delay, score in zip((86399, 86400, 172800), expected):
                self.assertEqual(onchain.perm_score(keys, delay), score)

    def test_bypass_and_exit_closure_cancel_delay(self):
        """等待不可公开、可绕过或能提前关闭退出路径时，不能计入有效延时。"""
        path = {**permission_path(), "delay_seconds": 172800, "delay_public": "yes",
                "delay_bypass": "no", "exit_closable_in_delay": "no"}
        self.assertEqual(onchain.effective_delay(path), 172800)
        for key, value in (("delay_public", "no"), ("delay_bypass", "yes"), ("exit_closable_in_delay", "yes")):
            self.assertEqual(onchain.effective_delay({**path, key: value}), 0)

    def test_overlapping_multisigs_count_unique_signers(self):
        """两组 2/2 多签共享一个签名人时，共同批准只需三把不同密钥。"""
        a, b, c = [eoa(i) for i in (1, 2, 3)]
        left, right = multisig(10, [a, b], 2), multisig(11, [b, c], 2)
        principals = {p["id"]: p for p in (a, b, c, left, right)}
        self.assertEqual(onchain.min_keys([left["id"], right["id"]], principals), 3)
        nested = multisig(12, [left, c], 2)
        principals[nested["id"]] = nested
        self.assertEqual(onchain.min_keys([nested["id"]], principals), 3)

    def test_recoverable_h3_uses_recovery_controller(self):
        """一把密钥能临时暂停、两把密钥能恢复并撤权时，发起者不把 H3 降成单签。"""
        a, b, c = [eoa(i) for i in (1, 2, 3)]
        recovery = multisig(10, [b, c], 2)
        path = {**permission_path("H3"), "approver_ids": [recovery["id"]], "initiator_ids": [a["id"]]}
        result = onchain.evaluate_paths({"principals": [a, b, c, recovery], "paths": [path]})[0]
        self.assertEqual((result["keys"], result["initiator_keys"], result["score"]), (2, 1, 80))

    def test_expiring_pause_is_excluded(self):
        """不可续期的自动到期暂停不构成 H3。"""
        path = {**permission_path("H3"), "h3_auto_expire": "yes"}
        result = onchain.evaluate_paths({"principals": [eoa(1)], "paths": [path]})[0]
        self.assertTrue(result["excluded"])
        self.assertNotIn("score", result)

    def test_rate_limited_h1_and_x1_candidate(self):
        """强制出金限速改记 H2；无此限制的单签全资产路径才成为 X1 候选。"""
        path = permission_path()
        direct = onchain.evaluate_paths({"principals": [eoa(1)], "paths": [path]})[0]
        limited = onchain.evaluate_paths({"principals": [eoa(1)], "paths": [{**path, "h1_rate_limited": "yes"}]})[0]
        self.assertTrue(direct["x1_candidate"])
        self.assertEqual(limited["consequence"], "H2")
        self.assertFalse(limited["x1_candidate"])


class DimensionConformance(unittest.TestCase):
    """各维度的事实映射和封顶，不复用历史维度分作输入。"""

    def test_source_paths_are_portable_between_windows_and_posix(self):
        """同一源码在 Windows 检出时仍须使用 JSON 中的 / 路径，才能匹配职责区间。"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "contracts" / "Pool.sol"
            source.parent.mkdir()
            source.write_text("contract Pool {}\n", encoding="utf-8")
            record = {"local_path": str(root), "in_scope_globs": ["contracts/*.sol"], "excluded_globs": []}
            relative = code.os.path.relpath
            # 在所有测试平台模拟 Windows 返回值，不能只等 Windows 用户碰到评分丢失。
            for separator in ("\\", "/"):
                with self.subTest(separator=separator):
                    with mock.patch.object(code.os.path, "relpath", side_effect=lambda path, start: relative(path, start).replace("\\", "/").replace("/", separator)):
                        self.assertEqual(code.scope_files(record), ["contracts/Pool.sol"])

    def test_source_exclusions_use_the_same_portable_paths(self):
        """两种操作系统路径都应用同一排除范围，不把测试合约混入生产分母。"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for filename in ("contracts/Pool.sol", "contracts/tests/PoolTest.sol"):
                source = root / filename
                source.parent.mkdir(parents=True, exist_ok=True)
                source.write_text("contract Pool {}\n", encoding="utf-8")
            record = {"local_path": str(root), "in_scope_globs": ["contracts/**/*.sol"],
                      "excluded_globs": ["contracts/tests/*"]}
            relative = code.os.path.relpath
            for separator in ("\\", "/"):
                with self.subTest(separator=separator):
                    with mock.patch.object(code.os.path, "relpath", side_effect=lambda path, start: relative(path, start).replace("\\", "/").replace("/", separator)):
                        self.assertEqual(code.scope_files(record), ["contracts/Pool.sol"])

    def test_four_onchain_tiers(self):
        """硬失败、警戒、已部署保护弱化与通过分别取 0/60/90/100。"""
        base = {"id": "CK01", "check_id": "L-C3.1", "business_id": "BZ01", "market_id": "ALL",
                "reason": "独立算例", "refers_to": "无", "q_not_applicable": "no",
                "q_aggregate_not_stored": "no", "q_hard": "no", "q_warn": "no", "q_weakened": "no",
                "reading_ids": [], "inputs": []}
        for key, expected in ((None, 100), ("q_weakened", 90), ("q_warn", 60), ("q_hard", 0)):
            check = {**base, **({key: "yes"} if key else {})}
            self.assertEqual(onchain.evaluate_check(check, {"dim": "configuration"}, {})["result"], expected)

    def test_lending_buffer_and_oracle_age(self):
        """独立检查抵押缓冲与价格年龄的明确阈值，不靠人工填最终分。"""
        good = {"b": Decimal("0.7"), "lambda": Decimal("0.8"), "beta": Decimal("1.05"), "same_underlying": "no"}
        self.assertEqual(onchain.run_formula("lending_buffer", good)[:2], (False, False))
        self.assertTrue(onchain.run_formula("lending_buffer", {**good, "beta": Decimal("1.3")})[0])
        for age, warned in ((300, False), (301, True)):
            self.assertEqual(onchain.run_formula("oracle_age", {"oracle_type": "pull", "max_age_s": Decimal(age)})[1], warned)

    def test_code_evaluation_uses_facts_and_caps_bonus(self):
        """总体评价从 5 分出发，加分最多 5 分，并保留独立有据扣分。"""
        c5 = {"a1_multi_firm": "yes", "a1_evidence": "两机构", "a2_incremental_review": "yes",
              "a2_evidence": "增量复核", "a3_formal_verification": "yes", "a3_evidence": "核心验证",
              "b1_human_decision": "not_applicable", "b1_human_reviewer": "无",
              "b3_unaudited_cross_module": "no", "b3_evidence": "无"}
        self.assertEqual(code.overall_score(c5, {"a4_small_changes_only": False}, [])[0], 8)
        self.assertEqual(code.overall_score(c5, {"a4_small_changes_only": True}, [])[0], 10)
        c5.update(b1_human_decision="deduct", b1_human_reviewer="规则算例", b3_unaudited_cross_module="yes")
        self.assertEqual(code.overall_score(c5, {"a4_small_changes_only": True}, ["函数超过限制"])[0], 5)

    def test_operation_unknown_and_na_are_excluded(self):
        """未知项不计分母、不算通过，已知未测仍以零计入覆盖分母。"""
        data = operation_case(("covered", "uncovered", "unknown", "na"))
        result = operation.score_operation(data)
        self.assertEqual(result["coverage"], Fraction(50))
        self.assertEqual((result["counts"]["unknown"], result["counts"]["na"]), (1, 1))

    def test_operation_partial_uses_measured_fraction(self):
        """有子项证据时使用实测比例，无拆分时才取 0.5。"""
        data = operation_case(("partial",))
        self.assertEqual(operation.score_operation(data)["final"], Fraction(50))
        data["assets"][0]["cells"][0].update(sub_covered=3, sub_total=4)
        self.assertEqual(operation.score_operation(data)["final"], Fraction(75))

    def test_operation_gate_and_risk_cap_are_independent(self):
        """关键项未完整验证封 59；保留 High 封 49；纯中心化发现不参与扣分。"""
        data = operation_case()
        data["critical_checks"] = [{"id": "key", "applicable": True, "status": "unknown"}]
        self.assertEqual(operation.score_operation(data)["final"], Fraction(100))
        data["critical_checks"][0]["status"] = "partial"
        self.assertEqual(operation.score_operation(data)["final"], Fraction(59))
        data["findings"] = [{"severity": "high", "retained": True, "centralization_only": False}]
        self.assertEqual(operation.score_operation(data)["final"], Fraction(49))
        data["findings"][0]["centralization_only"] = True
        self.assertEqual(operation.score_operation(data)["final"], Fraction(59))

    def test_intelligence_uses_two_one_zero_and_excludes_na(self):
        """符合/部分/不符合取 2/1/0，N/A 不计分母。"""
        data = {"items": [{"status": s} for s in ("conform", "partial", "nonconform", "not_applicable")]}
        result = operation.score_intelligence(data, version="0.1")
        self.assertEqual((result["earned"], result["max"], result["final"]), (3, 6, Fraction(50)))


class RecordedAssessmentConformance(unittest.TestCase):
    """重新调用正式模块核对已有记录，区分缺输入和公式错误。"""

    def test_all_operation_and_intelligence_records_reproduce(self):
        """四项目的业务攻防与情报维度都必须由事实文件精确复现到交付分数。"""
        for project, assessment in CASES:
            with self.subTest(project=project):
                doc = load_case(project, assessment, "deliverable.json")
                dims = {n["id"]: n for n in doc["tree"]["children"]}
                # 历史评估沿用原分母，不能用当前版本覆盖归档结果。
                versions = doc["ruleVersions"]
                business = operation.score_operation(load_case(project, assessment, "B1-operation.json"),
                                                     version=versions["businessSecurity"])
                intel = operation.score_intelligence(load_case(project, assessment, "I1-intelligence.json"),
                                                      version=versions["intelligence"])
                self.assertEqual(business["final"], Fraction(dims["business_security"]["scoreExact"]))
                self.assertEqual(intel["final"], Fraction(dims["intelligence"]["scoreExact"]))

    def test_delivery_schema_tree_and_overall_are_consistent(self):
        """交付格式、证据引用、树上聚合和缺维度清单同时核验。"""
        for project, assessment in CASES:
            with self.subTest(project=project):
                doc = load_case(project, assessment, "deliverable.json")
                self.assertEqual(delivery.self_check(doc), [])
                score, overall = delivery.overall(doc["tree"]["children"])
                self.assertEqual(overall, doc["tree"]["data"]["overall"])
                self.assertEqual(score, Fraction(doc["tree"]["scoreExact"]) if score is not None else None)

    def test_navi_paused_snapshot_explains_configuration_zero(self):
        """NAVI 的零配置分必须指向同一历史快照的暂停事实，不能冒充当前实时状态。"""
        project, assessment = CASES[0]
        data = {p.name: json.loads(p.read_text(encoding="utf-8"))
                for p in (ROOT / "评估记录" / project / assessment).glob("*.json")}
        result = onchain.score_onchain(data)
        self.assertEqual(result["project_score"], Fraction(62))
        self.assertEqual(result["dimension_view"]["configuration"], 0)
        pause = next(c for c in data["O5-config.json"]["checks"] if c["check_id"] == "L-C3.1")
        self.assertEqual(pause["q_hard"], "yes")
        raw = load_case(project, assessment, "证据/raw/storage-0xbb4e2f4b.json")
        self.assertTrue(raw["response"]["data"]["object"]["asMoveObject"]["contents"]["json"]["paused"])
        self.assertEqual(raw["variables"]["c"], 349261112)


if __name__ == "__main__":
    unittest.main()
