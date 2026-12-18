# 代码安全评分结果：Bond (bond.xyz)

- 评估 ID：bond-20261217；部署基线：B01；规则：code-security-v1.2 / skeleton-v1.2 / workflow-v1.0
- **结果：已评分，40.43 分**

## 覆盖

| 档 | 有效行 | 覆盖 | 直接 | 沿用 | 覆盖率 | 满分 | 得分 | 未覆盖原因 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 核心 | 4302 | 2100 | 715 | 1385 | 48.81% | 50.00 | 24.41 | dependency-changed 201, changed 193, no-diff 223, no-report 1585 |
| 重要 | 846 | 239 | 14 | 225 | 28.25% | 30.00 | 8.48 | changed 142, dependency-changed 24, no-report 441 |
| 辅助 | 2284 | 811 | 170 | 641 | 35.51% | 10.00 | 3.55 | dependency-changed 45, changed 36, no-diff 87, no-report 1305 |

- 覆盖分：36.43 / 90
- 总体评价：4 / 10（评估人建议分，待复核）
  - 建议分 4：参考分 4（基准 5，A2 +1，B3 −2）。三条 B1 线索都核对过，均不影响正常逻辑：自写权限实现完整且大部分有 Hashlock 沿用覆盖；99% 上限有报错名说明、单位正确；特殊值约定写法脆弱，但全部写入点都做了保护，未发现出错路径，且它所在的未审计库已在覆盖分和 B3 里体现。建议分等于参考分
  - 参考分 4（基准 5）
    - A2 +1：Hashlock 修复复审（AR02，type=incremental_audit）复审了 fbea931→9ff6655 之间范围文件的修复改动；它复审的是审计修复，不是上线后的某次升级，生产版本在复审后又重构了 lendingManager（新增 6 个库），这部分没有复审
    - B3 -2：借贷业务（BZ02）：核心档代码分布在 lendingManager.sol、LendingManagerLib.sol、LendingManagerAdminLib.sol、LendingManagerRIMLib.sol 等 6 个复审后新增的库、lendingVaults.sol、depositOrLoanCoin.sol、lendingInterface.sol；Hashlock（AR01/AR02）范围包含 lendingManager、lendingVaults、lendingInterface、coinFactory、depositOrLoanCoin、oracle、coreAlgorithm，但不含 6 个新增库，没有任何报告同时覆盖整条调用链。DEX 业务（BZ01）：核心档在 UniswapV3Pool/Factory 及库（ToB AR03、ABDK AR04 审）、NonfungiblePositionManager（ABDK AR05，受审版本无法确定）和 SwapRouter02（无任何报告），没有报告同时覆盖池、仓位管理和路由
- 风险封顶：49

## B1 反常写法线索

| 类型 | 位置 | 说明 |
| --- | --- | --- |
| custom_auth | contracts/lendingManager.sol:150-213 | 借贷合约自写权限：单一 setter 两步移交（transferSetter／acceptSetter，可撤回）、guardian 只能暂停；接口代用户操作要同时满足管理员白名单、用户授权、授权版本号等于接口当前版本。同合约的重入锁、暂停、UUPS 用了 OpenZeppelin，唯独权限没有用 Ownable2Step／AccessControl。逐项核对：两步移交、授权三项检查都在，借出资产只转给用户本人；该段 64 行中 57 行由 Hashlock（AR01/AR02）沿用覆盖。不影响正常逻辑 |
| custom_math | contracts/LendingManagerLib.sol:127-153 | 凭证价值字段用特殊值区分状态：type(uint256).max 表示坏账已抹平（返回 0），0 表示未初始化（当作 1e18），由 FR-H-02、R2-H-01 审计修复引入；只有存款一侧有抹平判断。核心档，位于复审后新增、无报告覆盖的库。核对了全部写入点：_beforeUpdate 不覆盖抹平值，_assetsValueUpdate 对抹平市场提前返回、空闲重置在其后，坏账社会化把 0 和最大值都按 1e18 起算；未发现破坏约定的路径。写法脆弱，但当前不影响正常逻辑 |
| unexplained_branch | contracts/lendingManager.sol:665-665 | 借款后检查借款总额不超过存款总额的 99%（totalSupply * 99 / 100），数字直接写在代码里，没有命名常量。报错名 BorrowExceeds99Pct 已说明意图；凭证 totalSupply() 按资产计（份额 × 每份价值），比较的确实是资金利用率。只在借款时检查、提款时不检查，属于设计取舍。由 Hashlock（AR02）沿用覆盖。不影响正常逻辑 |

## 参与封顶的发现

| 报告 | 编号 | 标题 | 等级 | 修复状态 |
| --- | --- | --- | --- | --- |
| AR03 | TOB-UNI-001 | Missing validation of _owner argument could indefinitely lock owner role | medium | not_fixed |
| AR03 | TOB-UNI-003 | Anyone could steal pool tokens' earned interest | low | not_fixed |
| AR03 | TOB-UNI-006 | Unbound loop enables denial of service | medium | not_fixed |
| AR03 | TOB-UNI-007 | Front-running pool's initialization can lead to draining of liquidity provider's initial deposits | medium | not_fixed |
| AR03 | TOB-UNI-008 | Swapping on zero liquidity allows for control of the pool's price | medium | not_fixed |
| AR03 | TOB-UNI-009 | Failed transfer may be overlooked due to lack of contract existence check | high | not_fixed |
| AR04 | CVF-1 | Improper Solidity version | low | acknowledged |
| AR04 | CVF-3 | Bad naming | low | acknowledged |
| AR04 | CVF-4 | Magic number | low | acknowledged |
| AR04 | CVF-5 | Improper approach | low | acknowledged |
| AR04 | CVF-6 | Improper approach | low | acknowledged |
| AR04 | CVF-7 | Improper approach | low | acknowledged |
| AR04 | CVF-8 | Redundant check | low | acknowledged |
| AR04 | CVF-9 | Improper approach | low | acknowledged |
| AR04 | CVF-10 | Redundant code | low | acknowledged |
| AR04 | CVF-11 | Improper approach | low | acknowledged |
| AR04 | CVF-13 | Named constant missing | low | acknowledged |
| AR04 | CVF-14 | Improper Solidity version | low | acknowledged |
| AR04 | CVF-16 | Unspecific types | low | acknowledged |
| AR04 | CVF-17 | Unspecific types | low | acknowledged |
| AR04 | CVF-18 | Improper Solidity version | low | acknowledged |
| AR04 | CVF-19 | Redundant code | low | acknowledged |
| AR04 | CVF-20 | Complicated code | low | acknowledged |
| AR04 | CVF-21 | Complicated code | low | acknowledged |
| AR04 | CVF-23 | Complicated code | low | acknowledged |
| AR04 | CVF-24 | Improper approach | low | acknowledged |
| AR04 | CVF-25 | Precision degradation possibility | low | acknowledged |
| AR04 | CVF-26 | Improper approach | low | acknowledged |
| AR04 | CVF-27 | Bad naming | low | acknowledged |
| AR04 | CVF-28 | Overflow possibility | low | acknowledged |
| AR04 | CVF-29 | Bad naming | low | acknowledged |
| AR04 | CVF-30 | Improper approach | low | acknowledged |
| AR04 | CVF-31 | Improper approach | low | acknowledged |
| AR04 | CVF-32 | Improper approach | low | acknowledged |
| AR04 | CVF-33 | Improper approach | low | acknowledged |
| AR04 | CVF-34 | Complicated code | low | acknowledged |
| AR04 | CVF-36 | Subeﬃcient check | medium | acknowledged |
| AR04 | CVF-37 | Improper approach | low | acknowledged |
| AR04 | CVF-44 | Check missing | low | acknowledged |
| AR04 | CVF-45 | Improper approach | low | acknowledged |
| AR04 | CVF-46 | Improper approach | low | acknowledged |
| AR04 | CVF-47 | Improper approach | low | acknowledged |
| AR04 | CVF-48 | Improper approach | low | acknowledged |
| AR04 | CVF-49 | Complicated code | low | acknowledged |
| AR04 | CVF-50 | Improper approach | low | acknowledged |
| AR04 | CVF-51 | Check missing | low | acknowledged |
| AR04 | CVF-52 | Complicated code | low | acknowledged |
| AR04 | CVF-53 | Improper approach | low | acknowledged |
| AR04 | CVF-54 | Improper approach | low | acknowledged |
| AR04 | CVF-55 | Complicated code | low | acknowledged |
| AR04 | CVF-56 | Improper approach | low | acknowledged |
| AR04 | CVF-58 | Redundant rounding | low | acknowledged |
| AR04 | CVF-59 | Improper approach | low | acknowledged |
| AR04 | CVF-60 | Bad naming | low | acknowledged |
| AR04 | CVF-61 | Redundant code | low | acknowledged |
| AR04 | CVF-64 | Improper approach | low | acknowledged |
| AR04 | CVF-65 | Incorrect compiler version | low | acknowledged |
| AR04 | CVF-67 | Bad naming | low | acknowledged |
| AR04 | CVF-71 | Unclear function purpose | low | acknowledged |
| AR04 | CVF-72 | Redundant function call | low | acknowledged |
| AR04 | CVF-74 | Check missing | low | acknowledged |
| AR04 | CVF-75 | Improper approach | low | acknowledged |
| AR04 | CVF-78 | Improper approach | low | acknowledged |
| AR04 | CVF-79 | Complicated code | low | acknowledged |
| AR04 | CVF-80 | Improper approach | low | acknowledged |
| AR04 | CVF-82 | Improper Solidity version | low | acknowledged |
| AR04 | CVF-83 | Redundant library | low | acknowledged |
| AR04 | CVF-84 | Complicated code | low | acknowledged |
| AR04 | CVF-85 | Complicated code | low | acknowledged |
| AR04 | CVF-86 | Complicated code | low | acknowledged |
| AR04 | CVF-87 | Improper Solidity version | low | acknowledged |
| AR04 | CVF-88 | Complicated code | low | acknowledged |
| AR04 | CVF-89 | Improper Solidity version | low | acknowledged |
| AR04 | CVF-90 | Redundant library | low | acknowledged |
| AR04 | CVF-91 | Complicated code | low | acknowledged |
| AR04 | CVF-94 | Bad naming | low | acknowledged |
| AR04 | CVF-95 | Redundant parameter | low | acknowledged |
| AR04 | CVF-97 | Unspecific types | low | acknowledged |
| AR04 | CVF-98 | Redundant indexing | low | acknowledged |
| AR04 | CVF-100 | Bad naming | low | acknowledged |
| AR04 | CVF-101 | Redundant indexing | low | acknowledged |
| AR04 | CVF-103 | Unspecific types | low | acknowledged |
| AR04 | CVF-104 | Bad naming | low | acknowledged |
| AR04 | CVF-105 | Improper Solidity version | low | acknowledged |
| AR04 | CVF-106 | Improper approach | low | acknowledged |
| AR04 | CVF-108 | Redundant code | low | acknowledged |
| AR04 | CVF-112 | Improper approach | low | acknowledged |
| AR04 | CVF-113 | Redundant parameter | low | acknowledged |
| AR04 | CVF-115 | Redundant parameters | low | acknowledged |
| AR04 | CVF-116 | Redundant parameter | low | acknowledged |
| AR04 | CVF-117 | Improper comment | low | acknowledged |
| AR04 | CVF-118 | Bad naming | low | acknowledged |
| AR04 | CVF-119 | Unclear description and improper function place- | low | acknowledged |
| AR04 | CVF-120 | Bad naming | low | acknowledged |
| AR04 | CVF-122 | Bad naming | low | acknowledged |
| AR04 | CVF-123 | Bad naming | low | acknowledged |
| AR04 | CVF-125 | Improper approach | low | acknowledged |
| AR04 | CVF-126 | Bad naming | low | acknowledged |
| AR04 | CVF-129 | Bad naming | low | acknowledged |
| AR04 | CVF-130 | Confusing name | low | acknowledged |
| AR04 | CVF-131 | Improper approach | low | acknowledged |
| AR04 | CVF-132 | Bad naming | low | acknowledged |
| AR04 | CVF-134 | Typo | low | acknowledged |
| AR04 | CVF-135 | Bad naming | low | acknowledged |
| AR04 | CVF-137 | Bad naming | low | acknowledged |
| AR04 | CVF-138 | Improper approach | low | acknowledged |
| AR04 | CVF-139 | Redundant parameter | low | acknowledged |
| AR04 | CVF-140 | Redundant indexing | low | acknowledged |
| AR04 | CVF-141 | Bad naming | low | acknowledged |
| AR04 | CVF-142 | Improper approach | low | acknowledged |
| AR04 | CVF-143 | Bad naming | low | acknowledged |
| AR04 | CVF-145 | Redundant parameter | low | acknowledged |
| AR04 | CVF-146 | Confusing name | low | acknowledged |
| AR04 | CVF-147 | Redundant parameter | low | acknowledged |
| AR04 | CVF-148 | Redundant parameter | low | acknowledged |
| AR04 | CVF-149 | Inconsistent formatting | low | acknowledged |
| AR04 | CVF-150 | Additional comment | low | acknowledged |
| AR04 | CVF-151 | Unclear comment | low | acknowledged |
| AR04 | CVF-152 | Bad naming | low | acknowledged |
| AR04 | CVF-153 | Redundant code | low | acknowledged |
| AR04 | CVF-155 | Bad naming | low | acknowledged |
| AR04 | CVF-157 | Bad naming | low | acknowledged |
| AR04 | CVF-159 | Improper datatype | low | acknowledged |
| AR04 | CVF-160 | Improper approach | low | acknowledged |
| AR05 | CVF-10 | We didn’t review these files. | low | not_fixed |
| AR05 | CVF-12 | Underscore (’_’) prefix is commonly used for local variable to distinguish them from stora | low | not_fixed |
| AR05 | CVF-13 | Why the type is uint176? It should be uint256 to minimize gas costs. | low | not_fixed |
| AR05 | CVF-14 | The type of this storage variable should be "INonfungibleTokenPosition- | low | not_fixed |
| AR05 | CVF-15 | The type of this argument should be "IUniswapV3Factory". | low | not_fixed |
| AR05 | CVF-16 | The type of this argument should be IWETH9. | low | not_fixed |
| AR05 | CVF-18 | The name is confusing, as one could think that this functions deals with multiple position | low | not_fixed |
| AR05 | CVF-23 | A function named "mint" emits an event named "IncreaseLiquidity". This is confusing and ma | low | not_fixed |
| AR05 | CVF-24 | There is no explicit check for whether the token with such Id does exist. | high | not_fixed |
| AR05 | CVF-25 | These calculations may be done much more eﬃciently as fullMull + shift, taking into accoun | low | not_fixed |
| AR05 | CVF-28 | The type cast is redundant, as uint96 could be implicitly converted to uint256. | low | not_fixed |
| AR05 | CVF-29 | This event is logged even if ‘to‘ was already approved. | low | not_fixed |

## 生产适用性无法确认的发现（不参与封顶，单独披露）

- AR01 M-07 lendingManager#licensedAssetsRegister - Existing-coin registration can activate invalid position-token pairs（medium）
- AR01 L-03 lendingManager#getCoinValues - Idle markets can reuse stale interest over an empty-supply gap（low）
- AR01 Q-01 DeployTimelock#_scheduleAndExecute - Timelock bootstrap script executes too early（informational）
- AR03 TOB-UNI-004 Whitepaper contains incorrect equation（informational）
- AR04 CVF-2 Improper type（low）
- AR04 CVF-12 Magic number（low）
- AR04 CVF-15 Unspecific types（low）
- AR04 CVF-22 Unclear meaning（low）
- AR04 CVF-35 Confusing description（low）
- AR04 CVF-43 Incorrect description（low）
- AR04 CVF-57 Inconsistent comment（low）
- AR04 CVF-62 Improper approach（low）
- AR04 CVF-63 Improper approach（low）
- AR04 CVF-66 Improper approach（low）
- AR04 CVF-68 Overflow（low）
- AR04 CVF-69 Check missing（low）
- AR04 CVF-70 Improper approach（low）
- AR04 CVF-73 Additional comment（low）
- AR04 CVF-76 Comment missing（low）
- AR04 CVF-77 Check missing（low）
- AR04 CVF-81 Complicated code（low）
- AR04 CVF-92 Additional comment（low）
- AR04 CVF-93 Bad naming（low）
- AR04 CVF-96 Bad naming（low）
- AR04 CVF-99 Missed indexing（low）
- AR04 CVF-102 Confusing comment（low）
- AR04 CVF-107 Check missing（low）
- AR04 CVF-109 Improper approach（low）
- AR04 CVF-111 Additional comment（low）
- AR04 CVF-114 Confusing comment（low）
- AR04 CVF-121 Additional comment（low）
- AR04 CVF-124 Additional comment（low）
- AR04 CVF-127 Additional comment（low）
- AR04 CVF-128 Additional comment（low）
- AR04 CVF-133 Bad naming（low）
- AR04 CVF-136 Bad naming（low）
- AR04 CVF-144 Typo（low）
- AR04 CVF-154 Additional comment（low）
- AR04 CVF-156 Comment missing（low）
- AR04 CVF-158 Improper datatype（low）
- AR04 CVF-161 Improper approach（low）
- AR05 CVF-11 Minor CVF-11（low）
- AR05 CVF-17 The type of this argument should be "INonfungibleTokenPositionDescrip- tor".（low）
- AR05 CVF-19 This utility function doesn’t do anything with the non-fungible positions.（low）
- AR05 CVF-20 The type of the returned value should be "IUniswapV3Pool".（low）
- AR05 CVF-21 This code duplication could be avoided by moving the pool initialization to the very end o（low）
- AR05 CVF-22 Overflow is possible here in theory. Probably not an issue. 140 _poolIds [ pool ] = ( pool（low）
- AR05 CVF-27 This check is redundant. It saves gas on very unlikely case when someone would try to coll（low）

