# BitsScore Layer 2 — 确定性适配器层（Adapters）

本目录是 **Risk-measurement-criteria** 仓库四层架构中的中层（**中层 · 标准映射与结构转换**）。

所有适配器均遵守**确定性原则**：只做字段映射、枚举转换、阈值计算与缺口保留；**不臆测、不擅自篡改评分权重，也不把未核验的目标标为通过**。无法直接满足工作流 Schema 要求的缺失信息一律显式写入 `gaps.json`。

## 模块清单

| 模块 | 输入来源 | 产出文件 |
| --- | --- | --- |
| `to_i1.py` | `collectors/offchain_intel.py` 或 `RISK_Report_Frontend/intel-puller/out/*.json` | `I1-intelligence.json`（固定 14 项 + `operator_flags`） |
| `to_b1.py` | 现有 `B1-operation.json` 或 `RISK_Inf/risk-pentest-toolkit` `risk-run.json` + `bounty-scope.json` + `audit-reports.json` | 升级后的 v0.8 `B1-operation.json` |
| `to_c2.py` | `collectors/audit_reports.py` 输出 + `P2-sources.json` | `C2-reports.json` 草稿 + 缺 commit 的 `gaps.json` |
| `to_onchain.py` | `collectors/onchain_rpc.py` 汇总或 `onchain-scanner` 快照 | `O1-scope.json`、`O2-targets.json`、`O3-readings.json` |
| `cli.py` | 统一 CLI，支持转换后可选自动调用 `bitsscore.py validate` | — |

## 常用命令

```bash
# 1. 盘外情报 → I1-intelligence.json
python -m adapters i1 --input tmp/cetus-intel.json --out 评估记录/cetus/cetus-20261202/I1-intelligence.json

# 2. 合并已有渗透与活跃 Web Bug Bounty → B1-operation.json (v0.8)
python -m adapters b1 --base 评估记录/cetus/cetus-20261202/B1-operation.json --bounties tmp/cetus-bounties.json --out 评估记录/cetus/cetus-20261202/B1-operation.json --validate 评估记录/cetus/cetus-20261202

# 3. 审计报告发现 → C2-reports.json 草稿 + gaps.json
python -m adapters c2 --audits tmp/cetus-audits.json --p2 评估记录/cetus/cetus-20261202/P2-sources.json --out-dir 评估记录/cetus/cetus-20261202

# 4. EVM 链上原始采集 → O1/O2/O3
python -m adapters onchain --input tmp/aave-raw/onchain-raw-summary.json --p1 评估记录/aave-v3/aave-v3-20261202/P1-baseline.json --p3 评估记录/aave-v3/aave-v3-20261202/P3-business-modules.json --out-dir 评估记录/aave-v3/aave-v3-20261202
```
