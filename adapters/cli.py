"""Layer 2 确定性适配器统一 CLI（`python -m adapters ...`）。"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys

from .to_b1 import build_b1_operation
from .to_c2 import convert_audits_to_c2
from .to_i1 import convert_intel_to_i1
from .to_onchain import convert_onchain_raw


def _jload(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _jsave(path: str | Path, data: object) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _maybe_validate(eval_dir: str | None, step: str) -> int:
    if not eval_dir:
        return 0
    cli = Path(__file__).resolve().parents[1] / "工作流" / "scripts" / "bitsscore.py"
    proc = subprocess.run([sys.executable, str(cli), "validate", eval_dir, "--step", step], check=False)
    return proc.returncode


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m adapters", description="BitsScore Layer 2 确定性适配器")
    sub = p.add_subparsers(dest="cmd", required=True)

    pi = sub.add_parser("i1", help="原始情报 JSON → I1-intelligence.json")
    pi.add_argument("--input", required=True, help="collectors intel 或 intel-puller 输出 JSON")
    pi.add_argument("--out", required=True, help="输出 I1-intelligence.json 路径")
    pi.add_argument("--validate", help="可选：调用 bitsscore.py validate 的评估目录")

    pb = sub.add_parser("b1", help="渗透报告 / 赏金作用域 / 外部 Web 审计 / 合规鉴证 → B1-operation.json (v0.10)")
    pb.add_argument("--base", help="已有 B1-operation.json 路径")
    pb.add_argument("--risk-run", help="RISK_Inf risk-run.json 路径")
    pb.add_argument("--bounties", help="collectors bounty 输出 JSON 路径")
    pb.add_argument("--audits", help="collectors audits 输出 JSON 路径")
    pb.add_argument("--attestations", help="collectors attestations 输出 JSON 路径")
    pb.add_argument("--date", default="2026-12-03", help="默认核验日期 YYYY-MM-DD")
    pb.add_argument("--out", required=True, help="输出 B1-operation.json 路径")
    pb.add_argument("--validate", help="可选：调用 bitsscore.py validate 的评估目录")

    pc = sub.add_parser("c2", help="审计报告采集 JSON → C2-reports.json 草稿 + gaps.json")
    pc.add_argument("--audits", required=True, help="collectors audits 输出 JSON")
    pc.add_argument("--p2", help="可选：P2-sources.json")
    pc.add_argument("--out-dir", required=True, help="评估输出目录")

    po = sub.add_parser("onchain", help="链上原始快照 JSON → O1/O2/O3")
    po.add_argument("--input", required=True, help="onchain-raw-summary.json")
    po.add_argument("--p1", required=True, help="P1-baseline.json")
    po.add_argument("--p3", required=True, help="P3-business-modules.json")
    po.add_argument("--out-dir", required=True, help="评估输出目录")
    return p


def main(argv: list[str] | None = None) -> int:
    ns = build_parser().parse_args(argv)
    if ns.cmd == "i1":
        i1 = convert_intel_to_i1(_jload(ns.input))
        _jsave(ns.out, i1)
        print(f"已生成 {ns.out}（{len(i1['items'])} 项，{len(i1['operator_flags'])} 个操作员旗标）")
        return _maybe_validate(ns.validate, "I1")

    if ns.cmd == "b1":
        base_b1 = _jload(ns.base) if ns.base else None
        rr = _jload(ns.risk_run) if ns.risk_run else None
        bounties = (_jload(ns.bounties).get("bounties") or []) if ns.bounties else None
        audits = (_jload(ns.audits).get("reports") or []) if ns.audits else None
        atts = (_jload(ns.attestations).get("attestations") or []) if ns.attestations else None
        b1 = build_b1_operation(
            base_b1=base_b1,
            risk_run=rr,
            bounties=bounties,
            external_audits=audits,
            attestations=atts,
            verified_date=ns.date,
        )
        _jsave(ns.out, b1)
        print(f"已生成 {ns.out}（reports={len(b1['reports'])}, bounties={len(b1.get('bounties') or [])}, attestations={len(b1.get('attestations') or [])}）")
        return _maybe_validate(ns.validate, "B1")

    if ns.cmd == "c2":
        p2 = _jload(ns.p2) if ns.p2 else None
        c2, new_gaps = convert_audits_to_c2(_jload(ns.audits), p2_sources=p2)
        out_dir = Path(ns.out_dir)
        _jsave(out_dir / "C2-reports.json", c2)
        gaps_path = out_dir / "gaps.json"
        if gaps_path.exists():
            cur = _jload(gaps_path).get("gaps") or []
            existing_ids = {g.get("id") for g in cur if isinstance(g, dict)}
            merged = cur + [g for g in new_gaps if g["id"] not in existing_ids]
        else:
            merged = new_gaps
        _jsave(gaps_path, {"gaps": merged})
        print(f"已生成 C2-reports.json 草稿（{len(c2['reports'])} 份）与 gaps.json（+{len(new_gaps)} 条缺口）")
        return 0

    if ns.cmd == "onchain":
        o1, o2, o3 = convert_onchain_raw(_jload(ns.input), p1_baseline=_jload(ns.p1), p3_modules=_jload(ns.p3))
        out_dir = Path(ns.out_dir)
        _jsave(out_dir / "O1-scope.json", o1)
        _jsave(out_dir / "O2-targets.json", o2)
        _jsave(out_dir / "O3-readings.json", o3)
        print(f"已生成 O1/O2/O3（targets={len(o2['targets'])}, readings={len(o3['readings'])}）")
        return 0
    return 1
