"""确定性适配器：将 `collectors/audit_reports.py` 输出转为 `C2-reports.json` 草稿与 `gaps.json` 缺口。"""
from __future__ import annotations

from pathlib import Path
import re
import sys
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parents[1] / "工作流" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from schema import BLANK  # type: ignore  # noqa: E402

SHA40_RE = re.compile(r"^[0-9a-f]{40}$")


def convert_audits_to_c2(
    audit_bundle: dict[str, Any],
    *,
    p2_sources: dict[str, Any] | None = None,
    search_date: str = "2026-12-02",
    target_label: str = "全仓库合约",
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """生成 C2-reports.json 草稿；未核验出精确 commit 或范围文件的报告同步生成 gaps.json 条目。"""
    src_list = (p2_sources or {}).get("sources") or []
    default_sid = src_list[0].get("id", "S01") if src_list else "S01"
    raw_reports = audit_bundle.get("reports") or []

    c2_reports: list[dict[str, Any]] = []
    gaps: list[dict[str, Any]] = []
    report_ids: list[str] = []
    channels: list[str] = []

    ar_idx = 1
    gap_idx = 1
    for r in raw_reports:
        if not isinstance(r, dict):
            continue
        # external_web_audit 归入 B1-operation.json，不混入合约代码安全的 C2-reports.json
        if r.get("target_domain") == "web_app" or r.get("type") == "external_web_audit":
            continue
        rid = f"AR{ar_idx:02d}"
        ar_idx += 1
        report_ids.append(rid)
        url = str(r.get("url") or "无")
        if url != "无":
            channels.append(url)

        rtype = r.get("type") if r.get("type") in ("audit", "incremental_audit", "formal_verification") else "audit"
        commits = [c for c in (r.get("commit_candidates") or []) if isinstance(c, str) and SHA40_RE.match(c)]
        if commits and src_list:
            src_kind = "git"
            commit_val = commits[0]
            repo_path = str(src_list[0].get("local_path") or "无")
        else:
            src_kind = "unavailable"
            commit_val = "无"
            repo_path = "无"
            gaps.append(
                {
                    "id": f"G{gap_idx:02d}",
                    "step": "C2",
                    "object_ids": [rid],
                    "missing": f"{rid}（{r.get('title', url)}）缺少报告受审 40 位 commit 与正式 Scope 文件映射，需人工复核 PDF/仓库后补填",
                    "searched": url,
                    "blocks_denominator": False,
                }
            )
            gap_idx += 1

        date_val = str(r.get("date") or "")
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", date_val):
            date_val = f"{BLANK}: YYYY-MM-DD（需从 {url} 原文确认报告日期）"

        c2_reports.append(
            {
                "id": rid,
                "firm": str(r.get("firm") or "未知"),
                "type": rtype,
                "date": date_val,
                "url": url,
                "audited_source": {
                    "kind": src_kind,
                    "repo_path": repo_path,
                    "commit": commit_val,
                    "dir_path": "无",
                },
                "scope_evidence": f"{BLANK}: 报告中列出受审文件列表的位置（来源 {url}）",
                "scope": [
                    {
                        "audited_path": f"{BLANK}: 受审文件路径（如 contracts/Pool.sol）",
                        "production_source_id": default_sid,
                        "production_path": f"{BLANK}: 生产文件路径",
                        "only_line_ranges": [],
                        "excluded_line_ranges": [],
                    }
                ],
            }
        )

    c2 = {
        "reports": c2_reports,
        "search_log": [
            {
                "target": target_label,
                "channels": list(dict.fromkeys(channels)) or ["https://github.com/"],
                "date": search_date,
                "found_report_ids": report_ids,
            }
        ],
    }
    return c2, gaps
