"""确定性适配器：将 `collectors/onchain_rpc.py` 或 `onchain-scanner` 原始采集转换为 O1/O2/O3 工作流文件。"""
from __future__ import annotations

from pathlib import Path
from typing import Any


def _to_file_evidence(raw_path: str) -> str:
    norm = raw_path.replace("\\", "/")
    idx = norm.find("证据/raw/")
    if idx != -1:
        return "file:" + norm[idx:]
    return "file:" + Path(norm).name


def convert_onchain_raw(
    raw_summary: dict[str, Any],
    *,
    p1_baseline: dict[str, Any],
    p3_modules: dict[str, Any],
    rpc_label: str = "Ethereum JSON-RPC",
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """从采集到的 EVM/Sui 原始快照构造 schema 合法的 O1-scope / O2-targets / O3-readings 草稿。"""
    chain_id = str(raw_summary.get("chain_id") or "evm:1")
    snap = raw_summary.get("snapshot") or {}
    blk = str(snap.get("block_number") or "0")
    bhash = str(snap.get("block_hash") or "0x")
    t_utc = str(snap.get("time_utc") or "2026-12-02T00:00:00Z")

    deployments = p1_baseline.get("deployments") or []
    businesses = p3_modules.get("businesses") or []
    modules = p3_modules.get("modules") or []

    # 1. O1-scope.json
    o1_businesses = []
    for bz in businesses:
        entries = bz.get("user_entries") or []
        o1_businesses.append(
            {
                "business_id": bz["id"],
                "necessary_ops": [{"op": bz.get("name", "核心交互"), "entry": entries[0] if entries else "pool::call"}],
                "markets": [],
            }
        )

    module_objects = []
    for mod in modules:
        if mod.get("is_external"):
            continue
        matching_dep = deployments[0] if deployments else None
        addr = str((matching_dep or {}).get("actual_code") or "0x0000000000000000000000000000000000000000").lower()
        module_objects.append(
            {
                "module_id": mod["id"],
                "chain_id": chain_id,
                "object": addr,
                "object_kind": "contract" if chain_id.startswith("evm:") else "package",
                "evidence": f"{rpc_label} block {blk}",
            }
        )

    o1 = {
        "snapshots": [
            {
                "chain_id": chain_id,
                "block_or_checkpoint": blk,
                "block_hash_or_digest": bhash,
                "time_utc": t_utc,
                "evidence": f"{rpc_label} block {blk}",
            }
        ],
        "baseline_check": [
            {
                "deployment_id": dep["id"],
                "unchanged": "yes" if dep.get("status") == "confirmed" else "no",
                "evidence": f"{rpc_label} block {blk}",
            }
            for dep in deployments
        ],
        "businesses": o1_businesses,
        "module_objects": module_objects,
        "out_of_scope": [],
    }

    # 2. O2-targets & O3-readings
    targets: list[dict[str, Any]] = []
    readings: list[dict[str, Any]] = []
    ot_idx = 1
    rd_idx = 1

    for safe in raw_summary.get("safes") or []:
        tid = f"OT{ot_idx:02d}"
        ot_idx += 1
        addr = str(safe["address"]).lower()
        ev_ref = _to_file_evidence(str(safe.get("raw_file") or f"safe-{addr[:10]}-{blk}.json"))
        targets.append(
            {
                "id": tid,
                "chain_id": chain_id,
                "address": addr,
                "kind": "multisig",
                "fields": [
                    {"name": "getThreshold()", "meaning": "Gnosis Safe 签名门限"},
                    {"name": "getOwners()", "meaning": "Gnosis Safe 签名者地址列表"},
                ],
                "serves": ["H1@BZ01", "H3@BZ01"],
                "priority": "required",
                "reason": "核验多签控制者门限与签名者去重集中度",
            }
        )
        readings.append(
            {
                "id": f"RD{rd_idx:02d}",
                "target_id": tid,
                "field": "getThreshold()",
                "status": "read",
                "value": str(safe["threshold"]),
                "unit": "signers",
                "chain_id": chain_id,
                "method": "getter",
                "method_detail": "getThreshold()",
                "at_snapshot": "exact",
                "source": "collector",
                "evidence": ev_ref,
            }
        )
        rd_idx += 1
        readings.append(
            {
                "id": f"RD{rd_idx:02d}",
                "target_id": tid,
                "field": "getOwners()",
                "status": "read",
                "value": ", ".join(safe.get("owners") or []),
                "unit": "addresses",
                "chain_id": chain_id,
                "method": "getter",
                "method_detail": "getOwners()",
                "at_snapshot": "exact",
                "source": "collector",
                "evidence": ev_ref,
            }
        )
        rd_idx += 1

    for px in raw_summary.get("proxies") or []:
        tid = f"OT{ot_idx:02d}"
        ot_idx += 1
        addr = str(px["proxy"]).lower()
        ev_ref = _to_file_evidence(str(px.get("raw_file") or f"proxy-{addr[:10]}-{blk}.json"))
        targets.append(
            {
                "id": tid,
                "chain_id": chain_id,
                "address": addr,
                "kind": "contract",
                "fields": [
                    {"name": "eip1967.implementation", "meaning": "EIP-1967 实现合约地址"},
                    {"name": "eip1967.admin", "meaning": "EIP-1967 ProxyAdmin 地址"},
                ],
                "serves": ["H1@BZ01"],
                "priority": "required",
                "reason": "确认代理合约在快照区块指向的实现地址与升级管理权属",
            }
        )
        readings.append(
            {
                "id": f"RD{rd_idx:02d}",
                "target_id": tid,
                "field": "eip1967.implementation",
                "status": "read",
                "value": str(px["implementation"]),
                "unit": "address",
                "chain_id": chain_id,
                "method": "storage_slot",
                "method_detail": "slot 0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc",
                "at_snapshot": "exact",
                "source": "collector",
                "evidence": ev_ref,
            }
        )
        rd_idx += 1
        readings.append(
            {
                "id": f"RD{rd_idx:02d}",
                "target_id": tid,
                "field": "eip1967.admin",
                "status": "read",
                "value": str(px["admin"]),
                "unit": "address",
                "chain_id": chain_id,
                "method": "storage_slot",
                "method_detail": "slot 0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103",
                "at_snapshot": "exact",
                "source": "collector",
                "evidence": ev_ref,
            }
        )
        rd_idx += 1

    return o1, {"targets": targets}, {"readings": readings}
