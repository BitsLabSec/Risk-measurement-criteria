# 代码安全评分结果：NAVI Protocol

- 评估 ID：navi-20261126；部署基线：B01；规则：code-security-v1.1 / skeleton-v1.2 / workflow-v1.0
- **结果：已评分，67.09 分**

## 覆盖

| 档 | 有效行 | 覆盖 | 直接 | 沿用 | 覆盖率 | 满分 | 得分 | 未覆盖原因 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 核心 | 8858 | 5816 | 401 | 5415 | 65.66% | 90.00 | 59.09 | dependency-changed 526, changed 1762, no-report 486, no-diff 268 |
| 重要 | 不适用 | | | | | | | |
| 辅助 | 不适用 | | | | | | | |

- 覆盖分：59.09 / 90
- 总体评价：8 / 10（基准 5）
  - A1 +1：核心文件 lending.move、logic.move、storage.move、pool.move 由 OtterSec（AR01，全量）和 MoveBit（AR03，E-Mode 增量）分别审计；oracle_pro.move 由 OtterSec（AR01）和 MoveBit（AR03、AR04）审计
  - A2 +1：升级都有增量审计：v24 的 E-Mode 升级（MoveBit AR03）；v26 的 Pyth Pro 预言机迁移（MoveBit AR04）
  - A3 +1：Asymptotic 用 Sui Prover 验证 v26 的借贷核心、算术内核、预言机和 E-Mode，500+ 条规格（AR05）；函数级覆盖区间未映射，不计入覆盖分
- 风险封顶：94

## 参与封顶的发现

| 报告 | 编号 | 标题 | 等级 | 修复状态 |
| --- | --- | --- | --- | --- |
| AR04 | OPR-3 | Missing Confidence Interval Validation in Pyth Price Handling | low | acknowledged |
| AR05 | MI-01/MI-24 | Borrow guard does not re-establish reserve solvency after rounding | low | not_fixed |
| AR05 | MI-09/MI-02 | Withdrawal dust sweep credits treasury without a matching debit | low | not_fixed |

## 生产适用性无法确认的发现（不参与封顶，单独披露）

- AR01 OS-NVP-ADV-00 Inaccurate Withdrawal Due to Truncated Normalization（high）
- AR01 OS-NVP-ADV-01 Inconsistent Handling of Residual Balance（high）
- AR01 OS-NVP-ADV-02 Rounding Discrepancy During Withdrawal（low）
- AR01 OS-NVP-ADV-03 Improper Validation Logic During Oracle Configuration（low）
- AR01 OS-NVP-SUG-00 Code Maturity（informational）
- AR01 OS-NVP-SUG-01 Missing Validation Logic（informational）
- AR01 OS-NVP-SUG-02 Additional Safety Checks（informational）
- AR02 IV3-2 Unnecessary mut Parameter（low）
- AR02 IV3-3 Missing Entry Keyword for claim_reward_entry（informational）
- AR03 ASW-5 Redundant Code in get_price_native()（informational）
- AR03 LOG-3 Missing E-Mode Compatibility in calculate_avg_threshold()（low）
- AR03 STO-1 Lack of Event Emit（informational）
- AR03 STO-4 Missing State Check in set_emode_config_active()（informational）
- AR03 STO-6 Missing Validation in withdraw_treasury_v2()（medium）
- AR04 DCA-1 Division by Zero in dynamic_health_factor May Cause Denial of Service for Empty-Account Previews（low）
- AR04 DCA-2 Inconsistent Borrow Rate Preview Formula Above optimal_utilization（low）

