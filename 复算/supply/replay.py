"""只在临时目录复算四份 12 月 2 日快照，保留历史批次与原始证据。

从 criteria 根目录运行 python 复算/supply/replay.py。需要原批次的 P2 源码缓存。
每个项目的 supply.json 是本次独立核查的事实输入，分值均由正式工作流导出。
"""
from pathlib import Path
import json
import os
import shutil
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "工作流" / "scripts"), str(ROOT)]

import bitsscore
import supply_sync
from adapters.to_b1 import build_b1_operation


def read(path):
    """读取原始批次或复算输入，缺失时直接停止，避免用其他批次补位。"""
    return json.loads(path.read_text(encoding="utf-8"))


def operation_input(source, folder):
    """按报告与发现编号叠加本批次的文档评审，不覆盖历史输入或修改扫描原始等级。"""
    b1 = build_b1_operation(base_b1=read(source / "B1-operation.json"))
    path = folder / "operation-review.json"
    if path.exists():
        patch = read(path)
        reports = {r["id"]: r for r in b1["reports"]}
        findings = {(f["report_id"], f["finding_id"]): f for f in b1["findings"]}
        for rid, fields in patch["reports"].items():
            reports[rid].update(fields)
        for item in patch["reviews"]:
            finding = findings[item["report_id"], item["finding_id"]]
            if finding["severity"] != item["original"]:
                raise ValueError("原始等级变化，需重新评审")
            finding["review"] = item["review"]
            finding["title"] = item["title"]
    return b1


def replay(folder, refresh=False):
    """以项目名及日期定位原批次，载入本批次的 B1 文档复核及 I1 供应链证据。"""
    slug = folder.name.removesuffix("-20261215")
    source = ROOT / "评估记录" / slug / (slug + "-20261202")
    old = read(source / "deliverable.json")
    task = read(source / "T0-task.json")
    task.update(assessment_id=folder.name, previous_assessment_id=source.name,
                reason="rule_change", date="2026-12-15",
                scope_statement="按新规则复算 2026-12-02 归档材料，沿用原快照。原范围为" + task["scope_statement"])
    b1 = operation_input(source, folder)
    i1 = read(source / "I1-intelligence.json")
    # 显式同步才联网。默认按归档回执离线重放，其他链使用经审核的依赖清单。
    receipt = None
    if slug in supply_sync.PROJECTS:
        receipt = supply_sync.fetch(slug) if refresh else read(folder / "supply-check.json")
        supply = supply_sync.to_supply(receipt, task["project"])
        task["scope_statement"] += "。供应链独立检查点 %s（%s），仅计入 Sui 项目直接引用的上游包，排除项目自身模块。" % (
            receipt["checkpoint"], receipt["checkedAt"])
    else:
        supply = read(folder / "supply.json")
    i1["supply"] = supply

    # 工作流使用相邻目录核对上一批次。真实输入保留在原目录，两个副本仅存在于本次复算期间。
    with TemporaryDirectory() as scratch:
        previous = Path(scratch) / source.name
        shutil.copytree(source, previous)
        target = Path(scratch) / folder.name
        shutil.copytree(previous, target)
        for name, data in (("T0-task.json", task), ("B1-operation.json", b1), ("I1-intelligence.json", i1)):
            bitsscore.jsave(target / name, data)
        # 若本复算目录提供了按大类/子模块/不变量细化拆分后的 P4，替换进本次复算并校验代码安全分完全不变。
        refined_p4 = folder / "P4-responsibilities.json"
        if refined_p4.exists():
            bitsscore.jsave(target / "P4-responsibilities.json", read(refined_p4))
        if receipt:
            bitsscore.jsave(target / "supply-check.json", receipt)
        bitsscore.cmd_export(str(target))
        new = read(target / "deliverable.json")
        if new["snapshots"] != old["snapshots"]:
            raise ValueError(f"{slug} 快照发生变化，停止导出")
        old_code, old_onchain = old["tree"]["children"][:2]
        new_code, new_onchain = new["tree"]["children"][:2]
        if new_onchain != old_onchain:
            raise ValueError(f"{slug} 的 onchain 评分树发生变化，需复核")
        if new_code["scoreExact"] != old_code["scoreExact"]:
            raise ValueError(f"{slug} 的 code_security 分数发生变化（{old_code['scoreExact']} → {new_code['scoreExact']}），细化拆分不得改分")
        # 避免重复存储源码、原始证据和未变的输入。输出保留前端溯源所需的任务单和交付物。
        if receipt:
            bitsscore.jsave(folder / "supply-check.json", receipt)
            bitsscore.jsave(folder / "supply.json", supply)
        for name in ("T0-task.json", "deliverable.json"):
            shutil.copyfile(target / name, folder / name)
        print(slug, old["tree"]["scoreText"], "→", new["tree"]["scoreText"])


if __name__ == "__main__":
    os.chdir(ROOT)
    for source_file in sorted(HERE.glob("*-20261215/supply.json")):
        replay(source_file.parent, refresh="--sync" in sys.argv)
