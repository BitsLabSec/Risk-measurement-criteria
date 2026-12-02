# BitsScore Layer 0 — 信息采集层（Collectors）

本目录是 **Risk-measurement-criteria** 仓库的四层架构中的最底层（**最底层 · 情报与原始证据采集**），用于在评估前尽量自动化采集四个维度所需的一手事实，并将原始响应留痕，供 `adapters/`（中层）确定性地转换为工作流 JSON。

## 目录结构

| 模块 | 职责 | 主要输出 |
| --- | --- | --- |
| `common.py` | 代理感知 HTTP/JSON 客户端、重试、slug 候选、原始留痕 | `raw/` JSON / 文本 |
| `bounty_scope.py` | 多平台 Bug Bounty 作用域抓取与确定性解析（Immunefi / HackenProof / Sherlock / Cantina / HackerOne / 官方文档） | `bounty-scope.json` |
| `audit_reports.py` | GitHub `audits/` 目录、DefiLlama `audit_links`、外部 Web/应用审计发现与日期/机构/commit 提取 | `audit-reports.json` |
| `offchain_intel.py` | DefiLlama / CoinGecko / DexScreener / Snapshot / Hacks / GitHub / crt.sh 盘外情报聚合 | `offchain-intel.json` |
| `onchain_rpc.py` | 轻量 EVM JSON-RPC 读取（Safe 多签、Sourcify v2 源码）与 Sui `sui_read.py` 封装 | `证据/raw/*.json` |
| `cli.py` | 统一命令行入口（`python -m collectors ...`） | — |

## 常用命令

```bash
# 1. 抓取活跃 Bug Bounty 及具体 URL/合约作用域
python -m collectors bounty "Aave" --extra-url https://aave.com/security --out tmp/aave-bounties.json

# 2. 扫描开源仓库与公开链接中的审计报告与 commit
python -m collectors audits --repo https://github.com/CetusProtocol/Audit --out tmp/cetus-audits.json

# 3. 聚合 14 项盘外情报（含 DefiLlama/CoinGecko/Snapshot/crt.sh/Bounty/Audits）
python -m collectors intel "Cetus" --defillama cetus --out tmp/cetus-intel.json

# 4. 读取 EVM 区块与合约存储 / Safe 多签 / Sourcify
python -m collectors onchain evm --rpc https://ethereum-rpc.publicnode.com --block latest --safe 0x2CFe3ecF... --out-dir tmp/aave-raw
```

> 所有采集器都支持通过 `HTTP_PROXY` / `HTTPS_PROXY` / `BITSSCORE_PROXY` 环境变量走本地代理，不把未核验或抓不到的字段编造为“通过”。
