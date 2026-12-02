"""轻量确定性链上原始状态采集器（EVM JSON-RPC + Sourcify + Sui `sui_read.py` 封装）。"""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
from typing import Any

from .common import http_get_json, http_post_json, save_raw_artifact, utc_now

EIP1967_IMPL_SLOT = "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"
EIP1967_ADMIN_SLOT = "0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103"
SEL_SAFE_OWNERS = "0xa0e67e2b"
SEL_SAFE_THRESHOLD = "0xe75235b8"
SEL_OWNER = "0x8da5cb5b"


def decode_uint256(hex_str: str) -> int:
    s = (hex_str or "0x0").removeprefix("0x") or "0"
    return int(s, 16)


def decode_address_from_slot(hex_str: str) -> str:
    s = (hex_str or "0x").removeprefix("0x").rjust(64, "0")
    return "0x" + s[-40:].lower()


def decode_address_array(hex_str: str) -> list[str]:
    """解码 ABI 编码的 address[] 返回值（用于 Gnosis Safe getOwners）。"""
    s = (hex_str or "").removeprefix("0x")
    if len(s) < 128:
        return []
    offset_words = int(s[0:64], 16) // 32
    length_idx = offset_words * 64
    if length_idx + 64 > len(s):
        return []
    count = int(s[length_idx:length_idx + 64], 16)
    out = []
    pos = length_idx + 64
    for _ in range(count):
        if pos + 64 > len(s):
            break
        out.append("0x" + s[pos + 24:pos + 64].lower())
        pos += 64
    return out


def evm_rpc_call(rpc_url: str, method: str, params: list[Any], *, timeout: int = 20) -> Any:
    payload = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    resp = http_post_json(rpc_url, payload, timeout=timeout, retries=2)
    if "error" in resp:
        raise RuntimeError(f"RPC {method} error: {resp['error']}")
    return resp.get("result")


def evm_block_snapshot(rpc_url: str, block_tag: str | int = "latest") -> dict[str, Any]:
    """读取指定区块的区块号、哈希与 UTC 时间戳。"""
    tag = hex(block_tag) if isinstance(block_tag, int) else block_tag
    blk = evm_rpc_call(rpc_url, "eth_getBlockByNumber", [tag, False])
    num = int(blk["number"], 16)
    ts = int(blk["timestamp"], 16)
    from datetime import datetime, timezone

    t_utc = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"block_number": num, "block_hex": blk["number"], "block_hash": blk["hash"], "time_utc": t_utc}


def evm_inspect_safe(rpc_url: str, safe_address: str, block_hex: str) -> dict[str, Any]:
    """读取 Gnosis Safe 的 threshold 与 owners 列表。"""
    thr_raw = evm_rpc_call(rpc_url, "eth_call", [{"to": safe_address, "data": SEL_SAFE_THRESHOLD}, block_hex])
    own_raw = evm_rpc_call(rpc_url, "eth_call", [{"to": safe_address, "data": SEL_SAFE_OWNERS}, block_hex])
    return {
        "address": safe_address.lower(),
        "threshold": decode_uint256(thr_raw),
        "owners": decode_address_array(own_raw),
        "raw": {"threshold": thr_raw, "owners": own_raw},
    }


def evm_collect_targets(
    rpc_url: str,
    *,
    chain_id: str,
    block_tag: str | int = "latest",
    safes: list[str] | None = None,
    proxies: list[str] | None = None,
    calls: list[dict[str, str]] | None = None,
    raw_dir: str = "raw",
) -> dict[str, Any]:
    """在固定区块上执行确定性 EVM RPC 采集并保存原始响应。"""
    snap = evm_block_snapshot(rpc_url, block_tag)
    bhex = snap["block_hex"]
    artifacts: list[dict[str, Any]] = []
    safe_results: list[dict[str, Any]] = []
    for addr in safes or []:
        res = evm_inspect_safe(rpc_url, addr, bhex)
        rel = save_raw_artifact(raw_dir, f"safe-{addr[:10].lower()}-{snap['block_number']}.json", res)
        res["raw_file"] = rel
        safe_results.append(res)

    proxy_results: list[dict[str, Any]] = []
    for addr in proxies or []:
        impl_raw = evm_rpc_call(rpc_url, "eth_getStorageAt", [addr, EIP1967_IMPL_SLOT, bhex])
        admin_raw = evm_rpc_call(rpc_url, "eth_getStorageAt", [addr, EIP1967_ADMIN_SLOT, bhex])
        item = {
            "proxy": addr.lower(),
            "implementation": decode_address_from_slot(impl_raw),
            "admin": decode_address_from_slot(admin_raw),
            "raw": {"impl_slot": impl_raw, "admin_slot": admin_raw},
        }
        item["raw_file"] = save_raw_artifact(raw_dir, f"proxy-{addr[:10].lower()}-{snap['block_number']}.json", item)
        proxy_results.append(item)

    for c in calls or []:
        to = c["to"]
        data_hex = c["data"]
        name = c.get("name", to[:10])
        res = evm_rpc_call(rpc_url, "eth_call", [{"to": to, "data": data_hex}, bhex])
        payload = {"chain_id": chain_id, "block": snap["block_number"], "to": to.lower(), "data": data_hex, "result": res}
        rel = save_raw_artifact(raw_dir, f"call-{name}-{snap['block_number']}.json", payload)
        artifacts.append({**payload, "raw_file": rel})

    return {
        "chain_id": chain_id,
        "collected_at": utc_now(),
        "snapshot": snap,
        "safes": safe_results,
        "proxies": proxy_results,
        "calls": artifacts,
    }


def fetch_sourcify_contract(chain_id_num: int, address: str, *, raw_dir: str | None = None) -> dict[str, Any]:
    """从 Sourcify v2 API 获取已核验合约源码与部署信息。"""
    url = f"https://sourcify.dev/server/v2/contract/{chain_id_num}/{address}?fields=sources,compilation,deployment"
    data = http_get_json(url, timeout=25, retries=2)
    if raw_dir:
        save_raw_artifact(raw_dir, f"sourcify-{chain_id_num}-{address[:10].lower()}.json", data)
    return data


def run_sui_read(args: list[str]) -> str:
    """调用标准仓库内置 `工作流/scripts/sui_read.py` 进行 Sui GraphQL 读数。"""
    script = Path(__file__).resolve().parents[1] / "工作流" / "scripts" / "sui_read.py"
    proc = subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True, check=True)
    return proc.stdout
