# 代码安全评分结果：Aave V3

- 评估 ID：aave-v3-20261202；部署基线：B01；规则：code-security-v1.1 / skeleton-v1.2 / workflow-v1.0
- **结果：已评分，82.15 分**

## 覆盖

| 档 | 有效行 | 覆盖 | 直接 | 沿用 | 覆盖率 | 满分 | 得分 | 未覆盖原因 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 核心 | 5001 | 4176 | 3267 | 909 | 83.50% | 90.00 | 75.15 | changed 79, dependency-changed 746 |
| 重要 | 不适用 | | | | | | | |
| 辅助 | 不适用 | | | | | | | |

- 覆盖分：75.15 / 90
- 总体评价：7 / 10（基准 5）
  - A1 +1：Aave V3.7 与核心组件经 MixBytes（AR01）、Pashov（AR02）、Certora（AR03）、Blackthorn（AR04）与 Sherlock（AR05）等多家独立机构审计与复核
  - A2 +1：v3.7 升级变更经过 MixBytes、Pashov、Certora 等联合增量审计（AR01–AR03）
  - A3 +1：Certora 完成 Aave V3.7（2026-03）及此前形式化验证报告（AR03）
  - B2 -1：核心函数过长：protocol/libraries/logic/LiquidationLogic.sol:166-460 executeLiquidationCall（224 有效行）
- 风险封顶：94

## 参与封顶的发现

| 报告 | 编号 | 标题 | 等级 | 修复状态 |
| --- | --- | --- | --- | --- |
| AR01 | L-1 | Unused Imports and using Directives Across Protocol Contracts | low | acknowledged |
| AR02 | PASHOV-L01 | Pashov v3.7 Review Low Observations (2 Low findings, 0 Critical/High/Medium) | low | acknowledged |

