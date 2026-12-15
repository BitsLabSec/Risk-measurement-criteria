# BitsScore 合约大类、核心子模块与不变量标准目录

- 版本：v1.0（2026-12-15）
- 定位：配合 [代码安全评分标准 v1.1](./code-security-rating-standard.md) 与 [步骤卡 P4](../工作流/步骤卡/P4-职责与档位.md)，建立「**业务大类 → 核心子模块（代码职责）→ 不变量性质**」三层结构化追踪体系。
- 计分口径：**仅做结构化拆分与审计/验证覆盖追踪，不修改现有代码安全 90 + 10 / 风险封顶计分公式**；同时为总体评价中的 `A3`（形式化验证）与 `B3`（跨模块调用链未完整覆盖）提供可核验映射依据。
- 分类基准：对齐 DefiLlama 主流 DeFi 合约大类与 BitsScore 链上专项，覆盖以下 **14 个标准大类**。

---

## 一、不变量验证状态枚举

每条不变量记录均须标注强制执行代码位置（`locations`）及当前验证状态（`status`）：

| 状态键 | 中文标签 | 英文标签 | 含义 |
| --- | --- | --- | --- |
| `fv_proved` | 形式化证明 | Formally proved | 有公开形式化验证报告证明该不变量在声明假设下成立 |
| `audit_covered` | 审计覆盖 | Audit covered | 实现该不变量的全部核心代码行已被适用审计报告覆盖且无未修复高危冲突 |
| `fuzz_tested` | 模糊/不变量测试 | Fuzz / invariant tested | 仓库或报告包含可复现的状态机模糊测试或属性测试，但缺独立审计覆盖 |
| `unverified` | 待核验 | Unverified | 关键实现代码存在未覆盖改动、缺审计报告或尚未建立核验证据 |
| `not_applicable` | 不适用 | N/A | 协议设计上不包含该机制（须在说明中写明理由） |

---

## 二、14 个标准大类 × 子模块 × 核心不变量目录

### 1. `lending` — 借贷（Lending / Money Market）
覆盖超额抵押借贷池、隔离借贷对、利率模型、清算与闪电贷（对应 DefiLlama `Lending`）。

| 标准子模块 | 典型职责 | 核心不变量（Invariant） |
| --- | --- | --- |
| `supply_withdraw` 存提记账 | 存款铸凭证、提款赎回、池资金托管 | **INV-L01** 池偿付守恒：`available_cash + total_borrow >= total_supply_claims`（每池每币种）；**INV-L02** 提款后池余额非负且借款人剩余仓位满足 `HF >= 1.0`；**INV-L03** 凭证/份额换算舍入始终偏向协议不凭空增发债权 |
| `borrow_repay` 借还与债务记账 | 新增借款、部分/全额还款、债务凭证增减 | **INV-L04** 偿还守恒：用户结清债务所需偿还本息 `>= 借出本金 + 全部累计复利`，不因舍入凭空免债；**INV-L05** 借款不得超过可用流动性与借款上限，且借款后 `HF >= 1.0`；**INV-L06** 债务仅能经有效还款或合规清算/坏账核销减少 |
| `interest_rate` 利率与复利计息 | 利用率计算、分段斜率利率、复利指数更新 | **INV-L07** 复利指数（`liquidity_index` / `borrow_index`）随时间单调不减，借款利率严格 `>= 0`；**INV-L08** 任意状态变更前先触发 `accrueInterest` 同步利息，杜绝零息窗口套利 |
| `health_factor` 健康因子与抵押估值 | 抵押品估值、债务估值、LTV / LT / E-Mode 校验 | **INV-L09** 健康因子按全部有效抵押品与全部未偿债务实时计算，不得遗漏任一借入资产；**INV-L10** 开仓与提款校验满足 `0 < LTV <= LT <= 1`，E-Mode 资产边界与方向不可越界 |
| `liquidation` 清算与坏账处理 | 清算触发判定、扣押抵押品、清算奖励与坏账结算 | **INV-L11** 仅当仓位健康因子 `HF < 1.0` 时才允许触发清算；**INV-L12** 清算扣押抵押品价值 `<= 实际偿还债务价值 × 清算倍率 β`；**INV-L13** 坏账核销与部分清算不得侵吞其他存款人本金或使健康度恶化 |
| `flash_loan` 闪电贷 | 单笔交易借出、回调执行与归还校验 | **INV-L14** 闪电贷结束时池实收余额 `>= 借出前余额 + 协议手续费`（Sui 以 Hot Potato 凭证强制原子归还） |
| `risk_params_modes` 风控参数与暂停 | 供借上限、LTV/LT/LB 配置、冻结与暂停开关 | **INV-L15** 仅授权风控/治理角色可修改市场参数与暂停位，参数更新不突破代码内置安全边界 |

---

### 2. `oracle` — 预言机与估值（Oracle & Pricing）
覆盖链上喂价合约、多源适配器（Pyth / Chainlink / Supra / Switchboard / RedStone / TWAP）、CAPO 封顶与回退逻辑。

| 标准子模块 | 典型职责 | 核心不变量（Invariant） |
| --- | --- | --- |
| `feed_update` 喂价写入与源鉴权 | 价格更新、签名/证明校验、聚合源映射 | **INV-O01** 仅授权喂价方或有效签名证明可写入价格，源映射变更受治理/管理员权限保护 |
| `freshness_validation` 新鲜度与有效性校验 | 心跳超时检查、非零校验、置信区间校验 | **INV-O02** 返回价格严格 `> 0`，绝不静默返回 0 放行估值；**INV-O03** `now - updated_at <= max_delay` 且价格置信区间/状态位有效 |
| `price_bounds_capo` 价格偏差与封顶保护 | 双源偏差校验、CAPO 增长上限、极端波动熔断 | **INV-O04** CAPO/封顶适配器输出的汇率或价格不超过最大允许增长斜率或硬上限；**INV-O05** 双源偏差超过阈值时拒绝放行或按保守边界取值 |
| `normalization_fallback` 精度归一化与备用回退 | 多精度换算、主备源切换 | **INV-O06** 多资产精度归一化不发生整数溢出或截断归零；**INV-O07** 主源失效时按确定性路径切换备用源或安全中止交易 |

---

### 3. `dex_amm` — 去中心化交易所 AMM（DEX AMM / CLMM / DLMM）
覆盖恒定乘积、稳定币曲线、集中流动性（CLMM）与离散流动性（DLMM）原生做市池（对应 DefiLlama `Dexs`）。

| 标准子模块 | 典型职责 | 核心不变量（Invariant） |
| --- | --- | --- |
| `liquidity_position` 加减流动性与头寸记账 | 开平仓、增减流动性、头寸 NFT 与手续费结算 | **INV-D01** 池内实际代币余额 `>= 全部 LP 应得本金 + 未领手续费 + 协议费`；**INV-D02** 添加/移除流动性按区间价格精确折算，舍入始终有利于池子，零流动性不可领费 |
| `swap_pricing` 兑换与曲线/Tick 数学 | Swap 执行、Tick 跨越、价格与数量换算 | **INV-D03** 兑换后曲线不变量不减（`x'·y' >= x·y` 或分段 CLMM 流动性守恒），零输入不得换出正输出；**INV-D04** Tick 跨越时 `liquidity_net` 全池总和守恒归零且价格始终处于合法 `[min_sqrt_price, max_sqrt_price]` 区间 |
| `flash_swap` 闪电兑换与闪电贷 | 瞬态借出、回执校验与还款 | **INV-D05** 闪电兑换/闪电贷收据必须在同笔交易足额归还本金与手续费后方可销毁 |
| `pool_factory_fees` 建池、费率与奖励 | 建池初始化、协议费提取、池内激励 | **INV-D06** 同一币对与费率档唯一建池不覆写既有池状态；协议费提取不得动用 LP 本金 |

---

### 4. `dex_routing` — 聚合路由与订单执行（DEX Aggregator / RFQ / Limit & DCA）
覆盖多 DEX 聚合路由器、RFQ 做市报价成交、限价单与定投（DCA）订单簿（对应 DefiLlama `DEX Aggregator`）。

| 标准子模块 | 典型职责 | 核心不变量（Invariant） |
| --- | --- | --- |
| `atomic_routing` 聚合路由与滑点保护 | 多跳路由、外部协议适配器交接、滑点校验 | **INV-R01** 聚合路由最终交付给用户的净输出严格 `>= min_amount_out`；**INV-R02** 瞬态路由上下文（如 `SwapContext`）在单笔交易结束时完全清空，不滞留用户资金 |
| `rfq_settlement` RFQ 签名与库存清算 | 报价验签、做市商库存划转、防重放 | **INV-R03** RFQ 订单严格校验做市商签名、过期时间与唯一 Nonce（防重放），成交额不超过授权库存 |
| `conditional_orders` 条件订单托管与撤销 | Limit / DCA 资金托管、Keeper 成交、用户撤单 | **INV-R04** 成交价格必须满足用户挂单限价约束；**INV-R05** 用户撤单或关闭订单时全额退还尚未成交的托管余额 |

---

### 5. `vault` — 收益金库（Yield Vault / ERC-4626 / Strategy Vault）
覆盖自动复投金库、ERC-4626 标准金库、自动做市策略金库（对应 DefiLlama `Yield` / `Yield Aggregator`）。

| 标准子模块 | 典型职责 | 核心不变量（Invariant） |
| --- | --- | --- |
| `deposit_redeem` 存铸份额与提款赎回 | 存入铸 Share、赎回提资产、滑点与上限校验 | **INV-V01** 存入铸造向下取整、赎回销毁向上取整（舍入偏向金库），防护首存通胀攻击；**INV-V02** 任何用户赎回所得不得超过其份额对应的真实可调回净值 |
| `strategy_allocation` 策略调拨与再平衡 | 资金划入底层协议、再平衡、紧急撤回 | **INV-V03** 仅授权策略合约/治理可调拨金库资金，资金回流路径必须闭合回到本金库；**INV-V04** 策略亏损或滑点按份额记账，不得挪用新存款人本金兑付旧份额 |
| `harvest_fees` 收益复投与绩效费 | 收益收割、复投、管理费/绩效费计提 | **INV-V05** 绩效费仅能从净正收益按约定上限计提，不得无故稀释本金份额 |

---

### 6. `staking_incentive` — 质押、挖矿与激励分发（Staking / Farm / Incentive / veToken）
覆盖单币/LP 质押、流动性挖矿、多币激励分发、锁仓 veToken 与协议分红（对应 DefiLlama `Farm` / `Staking`）。

| 标准子模块 | 典型职责 | 核心不变量（Invariant） |
| --- | --- | --- |
| `stake_unstake` 质押与解押 | 质押本金记账、解押提取、紧急退出 | **INV-S01** 用户可解押本金严格 `<= 当前有效质押余额`，且紧急退出不得侵占他人质押本金 |
| `reward_accrual` 奖励累计指数与领取 | `accRewardPerShare` 更新、奖励结算、防重领 | **INV-S02** 奖励累计指数单调不减，用户已领奖励总额 `<= 应得累计奖励`（Reward Debt 守恒，不可重复领取）；**INV-S03** 已发放奖励总额 `<= 激励金库已注入余额` |
| `lock_vesting` 锁仓、解锁队列与分红 | 锁仓转换（如 xCETUS/veToken）、冷却解锁、期次分红 | **INV-S04** 未满锁定期不可绕过规则无损提前退出；取消解锁/提前退出罚金严格按公式流向既定接收方 |

---

### 7. `liquid_staking` — 流动性质押与再质押（Liquid Staking / Restaking / LST / LRT）
覆盖 PoS 流动性质押（Lido / Jito / Haedal / Volo 等）与再质押协议（EigenLayer / Symbiotic 等，对应 DefiLlama `Liquid Staking` / `Restaking`）。

| 标准子模块 | 典型职责 | 核心不变量（Invariant） |
| --- | --- | --- |
| `mint_burn_lst` 质押铸凭证与汇率计算 | 底层资产质押、LST 铸造、汇率更新 | **INV-LS01** 资产背书守恒：`staked_underlying + idle_cash - pending_claims >= total_lst_supply × exchange_rate`；**INV-LS02** 单次汇率更新受上下波动界限与周期限制 |
| `withdrawal_queue` 解押队列与赎回兑付 | 赎回排队、凭证核销、按序兑付 | **INV-LS03** 每张赎回请求凭证只能核销兑付一次，兑付金额不得超过锁定份额对应的底层资产 |
| `delegation_slashing` 节点委托与罚没分摊 | 验证人分配、再质押策略上限、Slashing 记账 | **INV-LS04** 验证人/AVS 罚没损失须及时同步到汇率并公平分摊，避免先退用户套利后退用户 |

---

### 8. `bridge` — 跨链桥与跨链消息（Bridge / Cross-chain）
覆盖锁仓铸造桥、流动性桥与通用跨链消息层（对应 DefiLlama `Bridge` / `Cross Chain`）。

| 标准子模块 | 典型职责 | 核心不变量（Invariant） |
| --- | --- | --- |
| `lock_burn` 源链锁定与销毁 | 源链托管资金或销毁跨链资产、生成跨链消息 | **INV-B01** 源链事件/消息中记录的跨链金额严格等于实际扣收/销毁的净金额（兼容带转账税代币） |
| `proof_verification` 跨链证明与防重放 | 多签/轻客户端/ZK 证明验签、Nonce/MessageHash 记录 | **INV-B02** 每条跨链消息仅可执行一次（严格防重放）；**INV-B03** 验签门限必须满足去重后的有效验证人权重且绑定源链/目标链 ID |
| `mint_release` 目标链铸造与释放 | 目标链铸币或释放资金、限流与熔断 | **INV-B04** 目标链总净铸造/释放量 `<= 源链对应净锁定/销毁量`；**INV-B05** 超过单笔或时间窗口限额触发熔断暂停 |

---

### 9. `perps` — 永续合约与衍生品（Perpetuals / Margin / Options）
覆盖链上永续合约、保证金杠杆交易与期权金库（对应 DefiLlama `Derivatives` / `Perps` / `Options`）。

| 标准子模块 | 典型职责 | 核心不变量（Invariant） |
| --- | --- | --- |
| `margin_position` 保证金与仓位执行 | 保证金存取、开平仓、杠杆上限校验 | **INV-P01** 开仓或加仓后账户初始保证金率达标，且不超过单仓/全池持仓上限（OI Cap）；**INV-P02** 逐仓保证金严格隔离，单个逐仓穿仓不得扣减其他仓位保证金 |
| `funding_pnl` 资金费率与 PnL 结算 | 资金费率累计、借贷费、未实现/已实现盈亏结算 | **INV-P03** 系统资金守恒：用户净保证金 + 已实现盈亏 + LP 对手盘余额 + 协议费守恒，不得凭空凭误差印钞 |
| `liquidation_adl` 强平、穿仓与 ADL | 维持保证金校验、强制平仓、保险基金与自动减仓 | **INV-P04** 保证金跌破维持线时任意清算人可触发强平；穿仓损失严格按「保险基金 → ADL / LP 分摊」顺序消化 |

---

### 10. `cdp` — 抵押债仓与稳定币（CDP / Stablecoin）
覆盖超额抵押铸造去中心化稳定币、稳定池、刚性赎回与 PSM（对应 DefiLlama `CDP` / `Stablecoins`）。

| 标准子模块 | 典型职责 | 核心不变量（Invariant） |
| --- | --- | --- |
| `trove_mint_burn` 债仓铸币与还款销毁 | 抵押存入、铸造稳定币、还款销毁 | **INV-C01** 正常操作后单个债仓抵押率 `>= MCR` 且全系统债务不超过铸币上限；**INV-C02** 稳定币流通总量 `== Σ(全部活跃债仓债务) + PSM 铸造量` |
| `stability_liquidation` 清算与稳定池 | 低抵押率清算、稳定池抵债、抵押品分配 | **INV-C03** 稳定池抵消债务量严格等于销毁的稳定币数量，清算奖励与剩余抵押品分配守恒 |
| `redemption_psm` 刚性赎回与 PSM | 稳定币按面值赎回抵押品、1:1 锚定兑换 | **INV-C04** PSM 兑换严格满足 `1:1`（扣费后）储备背书守恒，且受储备上限与暂停保护 |

---

### 11. `rwa` — 现实世界资产与托管代币（RWA / Tokenized Treasury）
覆盖国债代币、机构信贷与合规托管代币（对应 DefiLlama `RWA`）。

| 标准子模块 | 典型职责 | 核心不变量（Invariant） |
| --- | --- | --- |
| `compliance_gate` 白名单与合规门控 | KYC 白名单、黑名单冻结、转账限制 | **INV-RW01** 非白名单或被冻结地址不得铸造、赎回或接收受限 RWA 代币 |
| `mint_redeem_nav` 申购赎回与净值对账 | 净值（NAV）更新、申购铸造、赎回结算 | **INV-RW02** 链上流通总量对应的净值不超过已核验托管储备，NAV 更新受授权与最大单日波动约束 |

---

### 12. `token` — 代币、发行与锁仓释放（Token / Launchpad / Vesting）
覆盖同质化代币、Launchpad 发行池与团队/补偿线性释放（对应 DefiLlama `Launchpad`）。

| 标准子模块 | 典型职责 | 核心不变量（Invariant） |
| --- | --- | --- |
| `supply_transfer` 供应量与转账守恒 | 铸造、销毁、上限、授权与转账 | **INV-T01** `Σ(balances) == totalSupply <= maxSupply`；转账前后买卖双方与费率接收方总余额严格守恒 |
| `launchpad_vesting` 发行配售与锁仓释放 | 超募配售、领取、退款、线性/悬崖释放 | **INV-T02** Launchpad 用户领取份额 + 退还本金严格等于实缴金额；**INV-T03** Vesting 累计已释放量严格受时间曲线与悬崖期约束，不可超领 |

---

### 13. `prediction_insurance` — 预测市场与链上保险（Prediction Market / Insurance）
覆盖条件代币预测市场与去中心化理赔保险池（对应 DefiLlama `Prediction Market` / `Insurance`）。

| 标准子模块 | 典型职责 | 核心不变量（Invariant） |
| --- | --- | --- |
| `market_policy_mint` 头寸/保单铸造 | 完整结果集铸造/合并、保费收缴与承保池托管 | **INV-PI01** 互斥结果完整集合（如 `YES + NO`）严格由 1 单位抵押品足额背书 |
| `resolution_claim` 结果裁决与理赔兑付 | 预言机/仲裁终局裁决、争议期、胜方/保单兑付 | **INV-PI02** 未过争议期或未终局裁决前不可兑付；总赔付严格 `<= 承保/托管池实有余额` |

---

### 14. `governance` — 治理、时间锁与权限底座（Governance / Timelock / Access Control）
覆盖 DAO 投票治理、Timelock 延时执行、RBAC 角色权限表与合约升级代理。

| 标准子模块 | 典型职责 | 核心不变量（Invariant） |
| --- | --- | --- |
| `proposal_voting` 提案与快照投票 | 提案阈值、历史快照计票、法定人数校验 | **INV-G01** 投票权严格按历史快照区块计算（杜绝同区块闪电贷刷票），单地址每提案不可重复计票 |
| `timelock_execution` 时间锁排队与执行 | 延时入队、宽限期、取消与执行 | **INV-G02** 关键治理动作必须经完整 `minDelay` 延时后方可执行，已取消或过期提案不可执行 |
| `rbac_upgrade` 角色授权与合约升级 | ACL/Owner/Cap 鉴权、代理升级、版本门控 | **INV-G03** 所有特权入口严格校验授权凭证且无未受保护初始化函数；合约升级与权限授予不引入未授权旁路 |

---

## 三、在工作流中的使用方式

1. **P3（业务与模块）**：标注项目包含的全部业务大类（允许独立的 `oracle`、`governance`、`staking_incentive` 等大类）。
2. **P4（代码职责与档位）**：
   - 禁止将整套协议的存提、借还、清算、闪电贷合并为单一粗粒度职责，应按上表**大类 → 标准子模块**拆细。
   - 每条职责补充 `category`、`sub_module`、`sub_module_en`、`result_en` 与 `invariants[]`（引用标准编号或协议特有编号），并逐条记录强制执行源码位置与验证状态。
   - 原有 5 / 3 / 1 定档问题（`q1` / `q2`）与有效行覆盖计分完全不变。
3. **交付与前端展示**：`export.py` 将 `category`、`subModule` 与 `invariants` 随每个职责节点导出到 `deliverable.json`，前端代码安全页按「**大类 → 子模块（含代码行覆盖评级）→ 不变量追踪清单**」三层展开展示。
