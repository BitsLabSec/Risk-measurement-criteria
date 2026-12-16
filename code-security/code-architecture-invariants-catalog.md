# BitsScore 合约大类与核心子模块标准目录（预留不变量位）

- 版本：v1.0（2026-12-16）
- 定位：配合 [代码安全评分标准 v1.1](./code-security-rating-standard.md) 与 [步骤卡 P4](../工作流/步骤卡/P4-职责与档位.md)，建立「**业务大类 → 核心子模块（代码职责）**」两层标准拆分目录，并预留第三层「不变量性质（`invariants`）」字段供后续阶段启用。
- 计分口径：**仅做结构化拆分与展示，不修改现有代码安全 90 + 10 / 风险封顶计分公式**；不变量当前统一留空，暂不在前端展示。
- 分类基准：对齐 DefiLlama 主流 DeFi 合约大类与 BitsScore 链上专项，覆盖以下 **14 个标准大类**。

---

## 一、14 个标准大类 × 核心子模块目录

### 1. `lending` — 借贷（Lending / Money Market）
覆盖超额抵押借贷池、隔离借贷对、利率模型、清算与闪电贷（对应 DefiLlama `Lending`）。

| 标准子模块 | 典型职责 | 不变量（暂留空，待后续补充） |
| --- | --- | --- |
| `supply_withdraw` 存提记账 | 存款铸凭证、提款赎回、池资金托管 | — |
| `borrow_repay` 借还与债务记账 | 新增借款、部分/全额还款、债务凭证增减 | — |
| `interest_rate` 利率与复利计息 | 利用率计算、分段斜率利率、复利指数更新 | — |
| `health_factor` 健康因子与抵押估值 | 抵押品估值、债务估值、LTV / LT / E-Mode 校验 | — |
| `liquidation` 清算与坏账处理 | 清算触发判定、扣押抵押品、清算奖励与坏账结算 | — |
| `flash_loan` 闪电贷 | 单笔交易借出、回调执行与归还校验 | — |
| `risk_params_modes` 风控参数与暂停 | 供借上限、LTV/LT/LB 配置、冻结与暂停开关 | — |

---

### 2. `oracle` — 预言机与估值（Oracle & Pricing）
覆盖链上喂价合约、多源适配器（Pyth / Chainlink / Supra / Switchboard / RedStone / TWAP）、CAPO 封顶与回退逻辑。

| 标准子模块 | 典型职责 | 不变量（暂留空，待后续补充） |
| --- | --- | --- |
| `feed_update` 喂价写入与源鉴权 | 价格更新、签名/证明校验、聚合源映射 | — |
| `freshness_validation` 新鲜度与有效性校验 | 心跳超时检查、非零校验、置信区间校验 | — |
| `price_bounds_capo` 价格偏差与封顶保护 | 双源偏差校验、CAPO 增长上限、极端波动熔断 | — |
| `normalization_fallback` 精度归一化与备用回退 | 多精度换算、主备源切换 | — |

---

### 3. `dex_amm` — 去中心化交易所 AMM（DEX AMM / CLMM / DLMM）
覆盖恒定乘积、稳定币曲线、集中流动性（CLMM）与离散流动性（DLMM）原生做市池（对应 DefiLlama `Dexs`）。

| 标准子模块 | 典型职责 | 不变量（暂留空，待后续补充） |
| --- | --- | --- |
| `liquidity_position` 加减流动性与头寸记账 | 开平仓、增减流动性、头寸 NFT 与手续费结算 | — |
| `swap_pricing` 兑换与曲线/Tick 数学 | Swap 执行、Tick 跨越、价格与数量换算 | — |
| `flash_swap` 闪电兑换与闪电贷 | 瞬态借出、回执校验与还款 | — |
| `pool_factory_fees` 建池、费率与奖励 | 建池初始化、协议费提取、池内激励 | — |

---

### 4. `dex_routing` — 聚合路由与订单执行（DEX Aggregator / RFQ / Limit & DCA）
覆盖多 DEX 聚合路由器、RFQ 做市报价成交、限价单与定投（DCA）订单簿（对应 DefiLlama `DEX Aggregator`）。

| 标准子模块 | 典型职责 | 不变量（暂留空，待后续补充） |
| --- | --- | --- |
| `atomic_routing` 聚合路由与滑点保护 | 多跳路由、外部协议适配器交接、滑点校验 | — |
| `rfq_settlement` RFQ 签名与库存清算 | 报价验签、做市商库存划转、防重放 | — |
| `conditional_orders` 条件订单托管与撤销 | Limit / DCA 资金托管、Keeper 成交、用户撤单 | — |

---

### 5. `vault` — 收益金库（Yield Vault / ERC-4626 / Strategy Vault）
覆盖自动复投金库、ERC-4626 标准金库、自动做市策略金库（对应 DefiLlama `Yield` / `Yield Aggregator`）。

| 标准子模块 | 典型职责 | 不变量（暂留空，待后续补充） |
| --- | --- | --- |
| `deposit_redeem` 存铸份额与提款赎回 | 存入铸 Share、赎回提资产、滑点与上限校验 | — |
| `strategy_allocation` 策略调拨与再平衡 | 资金划入底层协议、再平衡、紧急撤回 | — |
| `harvest_fees` 收益复投与绩效费 | 收益收割、复投、管理费/绩效费计提 | — |

---

### 6. `staking_incentive` — 质押、挖矿与激励分发（Staking / Farm / Incentive / veToken）
覆盖单币/LP 质押、流动性挖矿、多币激励分发、锁仓 veToken 与协议分红（对应 DefiLlama `Farm` / `Staking`）。

| 标准子模块 | 典型职责 | 不变量（暂留空，待后续补充） |
| --- | --- | --- |
| `stake_unstake` 质押与解押 | 质押本金记账、解押提取、紧急退出 | — |
| `reward_accrual` 奖励累计指数与领取 | `accRewardPerShare` 更新、奖励结算、防重领 | — |
| `lock_vesting` 锁仓、解锁队列与分红 | 锁仓转换（如 xCETUS/veToken）、冷却解锁、期次分红 | — |

---

### 7. `liquid_staking` — 流动性质押与再质押（Liquid Staking / Restaking / LST / LRT）
覆盖 PoS 流动性质押与再质押协议（对应 DefiLlama `Liquid Staking` / `Restaking`）。

| 标准子模块 | 典型职责 | 不变量（暂留空，待后续补充） |
| --- | --- | --- |
| `mint_burn_lst` 质押铸凭证与汇率计算 | 底层资产质押、LST 铸造、汇率更新 | — |
| `withdrawal_queue` 解押队列与赎回兑付 | 赎回排队、凭证核销、按序兑付 | — |
| `delegation_slashing` 节点委托与罚没分摊 | 验证人分配、再质押策略上限、Slashing 记账 | — |

---

### 8. `bridge` — 跨链桥与跨链消息（Bridge / Cross-chain）
覆盖锁仓铸造桥、流动性桥与通用跨链消息层（对应 DefiLlama `Bridge` / `Cross Chain`）。

| 标准子模块 | 典型职责 | 不变量（暂留空，待后续补充） |
| --- | --- | --- |
| `lock_burn` 源链锁定与销毁 | 源链托管资金或销毁跨链资产、生成跨链消息 | — |
| `proof_verification` 跨链证明与防重放 | 多签/轻客户端/ZK 证明验签、Nonce/MessageHash 记录 | — |
| `mint_release` 目标链铸造与释放 | 目标链铸币或释放资金、限流与熔断 | — |

---

### 9. `perps` — 永续合约与衍生品（Perpetuals / Margin / Options）
覆盖链上永续合约、保证金杠杆交易与期权金库（对应 DefiLlama `Derivatives` / `Perps` / `Options`）。

| 标准子模块 | 典型职责 | 不变量（暂留空，待后续补充） |
| --- | --- | --- |
| `margin_position` 保证金与仓位执行 | 保证金存取、开平仓、杠杆上限校验 | — |
| `funding_pnl` 资金费率与 PnL 结算 | 资金费率累计、借贷费、未实现/已实现盈亏结算 | — |
| `liquidation_adl` 强平、穿仓与 ADL | 维持保证金校验、强制平仓、保险基金与自动减仓 | — |

---

### 10. `cdp` — 抵押债仓与稳定币（CDP / Stablecoin）
覆盖超额抵押铸造去中心化稳定币、稳定池、刚性赎回与 PSM（对应 DefiLlama `CDP` / `Stablecoins`）。

| 标准子模块 | 典型职责 | 不变量（暂留空，待后续补充） |
| --- | --- | --- |
| `trove_mint_burn` 债仓铸币与还款销毁 | 抵押存入、铸造稳定币、还款销毁 | — |
| `stability_liquidation` 清算与稳定池 | 低抵押率清算、稳定池抵债、抵押品分配 | — |
| `redemption_psm` 刚性赎回与 PSM | 稳定币按面值赎回抵押品、1:1 锚定兑换 | — |

---

### 11. `rwa` — 现实世界资产与托管代币（RWA / Tokenized Treasury）
覆盖国债代币、机构信贷与合规托管代币（对应 DefiLlama `RWA`）。

| 标准子模块 | 典型职责 | 不变量（暂留空，待后续补充） |
| --- | --- | --- |
| `compliance_gate` 白名单与合规门控 | KYC 白名单、黑名单冻结、转账限制 | — |
| `mint_redeem_nav` 申购赎回与净值对账 | 净值（NAV）更新、申购铸造、赎回结算 | — |

---

### 12. `token` — 代币、发行与锁仓释放（Token / Launchpad / Vesting）
覆盖同质化代币、Launchpad 发行池与团队/补偿线性释放（对应 DefiLlama `Launchpad`）。

| 标准子模块 | 典型职责 | 不变量（暂留空，待后续补充） |
| --- | --- | --- |
| `supply_transfer` 供应量与转账守恒 | 铸造、销毁、上限、授权与转账 | — |
| `launchpad_vesting` 发行配售与锁仓释放 | 超募配售、领取、退款、线性/悬崖释放 | — |

---

### 13. `prediction_insurance` — 预测市场与链上保险（Prediction Market / Insurance）
覆盖条件代币预测市场与去中心化理赔保险池（对应 DefiLlama `Prediction Market` / `Insurance`）。

| 标准子模块 | 典型职责 | 不变量（暂留空，待后续补充） |
| --- | --- | --- |
| `market_policy_mint` 头寸/保单铸造 | 完整结果集铸造/合并、保费收缴与承保池托管 | — |
| `resolution_claim` 结果裁决与理赔兑付 | 预言机/仲裁终局裁决、争议期、胜方/保单兑付 | — |

---

### 14. `governance` — 治理、时间锁与权限底座（Governance / Timelock / Access Control）
覆盖 DAO 投票治理、Timelock 延时执行、RBAC 角色权限表与合约升级代理。

| 标准子模块 | 典型职责 | 不变量（暂留空，待后续补充） |
| --- | --- | --- |
| `proposal_voting` 提案与快照投票 | 提案阈值、历史快照计票、法定人数校验 | — |
| `timelock_execution` 时间锁排队与执行 | 延时入队、宽限期、取消与执行 | — |
| `rbac_upgrade` 角色授权与合约升级 | ACL/Owner/Cap 鉴权、代理升级、版本门控 | — |

---

## 二、不变量验证状态枚举（预留）

当前所有项目 `invariants` 均留空且不在前端展示；后续启用时每条不变量将记录强制执行源码位置与以下状态之一：
`fv_proved`（形式化证明）、`audit_covered`（审计覆盖）、`fuzz_tested`（模糊/不变量测试）、`unverified`（待核验）、`not_applicable`（不适用）。
