"""Layer 0 采集工具统一 CLI 入口（`python -m collectors ...`）。"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from .attestations import collect_attestations
from .audit_reports import collect_audit_reports
from .bounty_scope import collect_bounties
from .common import save_json
from .offchain_intel import collect_offchain_intel
from .onchain_rpc import evm_collect_targets, fetch_sourcify_contract, run_sui_read


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m collectors", description="BitsScore Layer 0 信息采集工具箱")
    sub = p.add_subparsers(dest="cmd", required=True)

    pb = sub.add_parser("bounty", help="抓取并解析多平台 Bug Bounty 作用域")
    pb.add_argument("query", help="项目名称")
    pb.add_argument("--hint", action="append", default=[], help="附加 slug 候选")
    pb.add_argument("--extra-url", action="append", default=[], help="补充的官方或第三方赏金页 URL")
    pb.add_argument("--out", required=True, help="输出 JSON 路径")

    pa = sub.add_parser("audits", help="发现仓库与公开链接中的审计报告")
    pa.add_argument("--repo", action="append", default=[], help="GitHub 仓库 URL")
    pa.add_argument("--page", action="append", default=[], help="官方安全页面 URL")
    pa.add_argument("--extra-url", action="append", default=[], help="直接补充的报告 URL")
    pa.add_argument("--out", required=True, help="输出 JSON 路径")

    pat = sub.add_parser("attestations", help="从安全披露页与信任中心解析 SOC 2 各变体与 ISO 27001 鉴证")
    pat.add_argument("--page", action="append", default=[], required=True, help="安全页或 Trust Center URL")
    pat.add_argument("--entity", default="未公开", help="受审组织/实体名称")
    pat.add_argument("--out", required=True, help="输出 JSON 路径")

    pi = sub.add_parser("intel", help="采集基础盘外情报与 Bounty/Audits，供应链另附核验材料")
    pi.add_argument("query", help="项目名称")
    pi.add_argument("--defillama", help="DefiLlama slug")
    pi.add_argument("--coingecko", help="CoinGecko ID")
    pi.add_argument("--snapshot", help="Snapshot 空间 ID")
    pi.add_argument("--repo", action="append", default=[], help="附加 GitHub 仓库 URL")
    pi.add_argument("--bounty-url", action="append", default=[], help="附加赏金页面 URL")
    pi.add_argument("--out", required=True, help="输出 JSON 路径")

    po = sub.add_parser("onchain", help="链上原始状态与 Sourcify 源码采集")
    osub = po.add_subparsers(dest="onchain_cmd", required=True)

    pe = osub.add_parser("evm", help="EVM JSON-RPC 定块读取")
    pe.add_argument("--rpc", required=True, help="EVM JSON-RPC 地址")
    pe.add_argument("--chain-id", default="evm:1", help="链 ID，如 evm:1")
    pe.add_argument("--block", default="latest", help="区块号或 latest")
    pe.add_argument("--safe", action="append", default=[], help="要读取的 Safe 多签地址")
    pe.add_argument("--proxy", action="append", default=[], help="要读取 EIP-1967 实现槽的代理地址")
    pe.add_argument("--out-dir", required=True, help="输出目录（保存 raw/ 及汇总 JSON）")

    ps = osub.add_parser("sourcify", help="获取 Sourcify v2 已核验源码")
    ps.add_argument("--chain", type=int, required=True, help="EVM 链 ID 数字，如 1")
    ps.add_argument("--address", required=True, help="合约地址")
    ps.add_argument("--out", required=True, help="输出 JSON 路径")

    psui = osub.add_parser("sui", help="透传调用 工作流/scripts/sui_read.py")
    psui.add_argument("sui_args", nargs=argparse.REMAINDER, help="传递给 sui_read.py 的参数")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    ns = parser.parse_args(argv)
    if ns.cmd == "bounty":
        data = collect_bounties(ns.query, slug_hints=ns.hint, extra_urls=ns.extra_url)
        save_json(ns.out, data)
        print(f"已写入 {ns.out}（共 {len(data['bounties'])} 条有效赏金记录）")
        return 0
    if ns.cmd == "audits":
        data = collect_audit_reports(repos=ns.repo, page_urls=ns.page, extra_urls=ns.extra_url)
        save_json(ns.out, data)
        print(f"已写入 {ns.out}（共 {len(data['reports'])} 份审计报告）")
        return 0
    if ns.cmd == "attestations":
        data = collect_attestations(page_urls=ns.page, entity_scope=ns.entity)
        save_json(ns.out, data)
        print(f"已写入 {ns.out}（共 {len(data['attestations'])} 条合规鉴证记录）")
        return 0
    if ns.cmd == "intel":
        data = collect_offchain_intel(
            ns.query,
            defillama_slug=ns.defillama,
            coingecko_id=ns.coingecko,
            snapshot_space=ns.snapshot,
            extra_repos=ns.repo,
            extra_bounty_urls=ns.bounty_url,
        )
        save_json(ns.out, data)
        print(f"已写入 {ns.out}（audits={len(data['audits'])}, bounties={len(data['bounties'])}）")
        return 0
    if ns.cmd == "onchain":
        if ns.onchain_cmd == "evm":
            blk: str | int = int(ns.block) if str(ns.block).isdigit() else ns.block
            out_dir = Path(ns.out_dir)
            raw_dir = (out_dir / "证据" / "raw").as_posix()
            res: dict[str, Any] = evm_collect_targets(
                ns.rpc,
                chain_id=ns.chain_id,
                block_tag=blk,
                safes=ns.safe,
                proxies=ns.proxy,
                raw_dir=raw_dir,
            )
            summary = out_dir / "onchain-raw-summary.json"
            save_json(summary, res)
            print(f"已采集区块 {res['snapshot']['block_number']} → {summary.as_posix()}")
            return 0
        if ns.onchain_cmd == "sourcify":
            data = fetch_sourcify_contract(ns.chain, ns.address)
            save_json(ns.out, data)
            print(f"已写入 {ns.out}")
            return 0
        if ns.onchain_cmd == "sui":
            print(run_sui_read(ns.sui_args), end="")
            return 0
    return 1
