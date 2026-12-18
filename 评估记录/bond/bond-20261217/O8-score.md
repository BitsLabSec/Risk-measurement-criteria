# 链上评分结果

## 快照

| 链 | 区块或检查点 | 哈希或 digest | 时间（UTC） |
| --- | --- | --- | --- |
| evm:16661 | 53349702 | 0xce660321006ccd940ec82530f605a00a0276eaedbdf2eb5307b763409f0dc657 | 2026-12-18T06:51:43Z |

**有效期：** 分数只代表快照时点的状态。权限持有人或门限变更、合约升级、核心参数改动后，结果过期，需要重评。

## 结果

- 状态：**已评分**
- 项目链上分：**57.14**
- 业务权重：max(TVL 占比, 5%) 后归一
- 规则版本：onchain-v1.1 / skeleton-v1.2 / workflow-v1.0

| 大项（按业务权重加权，仅展示） | 分数 |
| --- | ---: |
| 权限管理 | 0.00 |
| 参数配置 | 97.66 |
| 资金与外部依赖 | 100.00 |

## 业务 BZ01（dex_amm）

- 状态：**已评分**；业务分 **60.00**；权重 95.24%；TVL 169062.56 美元

- 说明：市场 MK01 的清单取自官方列表（链上无法枚举），可能不完整
- 说明：选定的 1 个市场 TVL 合计 169062.56 美元，占业务 TVL 的 100.0%；配置和资金两个大项只代表这部分资金

| 大项 | 分数 |
| --- | ---: |
| 权限管理 | 0.00 |
| 参数配置 | 100.00 |
| 资金与外部依赖 | 100.00 |

**权限路径**

| 路径 | 后果 | 最少密钥数 | 有效延时（小时） | 得分 | 说明 |
| --- | --- | ---: | ---: | ---: | --- |
| PA01 | H2 | 1 | 0.00 | 0.00 | Factory owner（EOA 0xcbb3…）直接调用池子 setFeeProtocol 开启或调整协议费分成，作用于已有 LP 头寸之后的手续费；也可 setOwner 一步转移，无时间锁 |

H1／H2／H3：H1 100.00、H2 0.00、H3 100.00

**密钥集中度（只披露，不计分）**

| 密钥数 | 签名地址（所在多签） | 能走通的路径 | 走不通的路径 |
| ---: | --- | --- | --- |
| 1 | 0xcbb3f4f47d3530318a09e86b80e032d865ece82c（单独持有） | PA01 | — |

**参数配置**

| 检查 | 编号 | 市场 | 结果 | 计算 | 理由 |
| --- | --- | --- | --- | --- | --- |
| CK01 | DX-C1.1 | MK01 | 100.00 | — | 池子 token0=W0G、token1=a0G（按地址排序正确），fee=3000、tickSpacing=60 与 Factory 的 3000 档一致，Factory.getPool(W0G,a0G,3000) 返回该池，池子、NPM、SwapRouter02 都绑定同一个 Factory；协议费接收方在 collectProtocol 时由 owner 指定，当前未开启协议费 |
| CK02 | DX-C2.1 | MK01 | 100.00 | — | 生效费率为 fee=3000（0.3%），是 Factory 已启用的固定费率档，代码中池子费率不可变；slot0.feeProtocol=0，协议分成关闭，未超出代码上限（协议分成只能取 0 或 4–10） |
| CK03 | DX-C3.1 | MK01 | N/A | — | Uniswap V3 池子、NPM 没有全局或池级暂停开关；撤资、领费、交易只受重入锁约束（slot0.unlocked=true） |

**资金与外部依赖**

| 检查 | 编号 | 市场 | 结果 | 计算 | 理由 |
| --- | --- | --- | --- | --- | --- |
| CK35 | DX-F1.1 | MK01 | 100.00 | available[coin_a]=1603163295350612743520534；surplus[coin_a]=7388563495041695095751；结果[coin_a]=通过；available[coin_b]=692386888935049088568955；surplus[coin_b]=2365547479810479734388；结果[coin_b]=通过 | 按 DEX 专项用 tick 表重建全部头寸本金应得，与池子可用余额（真实余额 − 未领协议费）逐币种比较 |
| CK36 | DX-F2.1 | MK01 | N/A | — | 池子资产全部由池合约自己持有，没有外部资金组件 |
| CK37 | DX-D1.1 | MK01 | N/A | — | 撤资（burn）和领费（collect）只用池内状态，不需要外部报价 |
| CK38 | DX-D2.2 | MK01 | N/A | — | Uniswap V3 没有 Hook 或资产管理器；撤资不依赖外部组件 |

## 业务 BZ02（lending）

- 状态：**已评分（致命项）**；业务分 **0.00**；权重 4.76%；TVL 86.97 美元

- 说明：选定的 6 个市场 TVL 合计 86.96 美元，占业务 TVL 的 100.0%；配置和资金两个大项只代表这部分资金

| 大项 | 分数 |
| --- | ---: |
| 权限管理 | 0.00 |
| 参数配置 | 50.84 |
| 资金与外部依赖 | 100.00 |

**权限路径**

| 路径 | 后果 | 最少密钥数 | 有效延时（小时） | 得分 | 说明 |
| --- | --- | ---: | ---: | ---: | --- |
| PA02 | H1 | 1 | 4.00 | 0.00 | 时间锁（唯一已知提议者兼执行者为 EOA 0x76cb…，最短等待 14400 秒）作为 lendingManager／lendingVaults／预言机的 setter、lendingInterface 的 admin、凭证 beacon 的 owner，可排期后升级合约（UUPS／beacon）、替换组件地址或金库 manager，处分全部借贷资产 |
| PA03 | H1 | 1 | 0.00 | 0.00 | 间接路径：部署者 EOA 0x6e83… 持有时间锁 TIMELOCK_ADMIN_ROLE，可直接 grantRole 给自己 PROPOSER／EXECUTOR，再经 14400 秒排期执行同样的升级；它同时是 lendingManager 和金库的 guardian，可在等待期内立即暂停，关掉用户的提款与还款 |
| PA04 | H2 | 1 | 4.00 | 0.00 | 时间锁排期后调整健康因子下限、已登记资产的 LTV／清算罚金／利率参数、价格源绑定、最大价格年龄、st0G 换算来源，作用于已有仓位 |
| PA05 | H2 | 1 | 0.00 | 0.00 | 间接路径：部署者 EOA 持有 TIMELOCK_ADMIN_ROLE，可给自己授予提议／执行角色后排期同样的参数调整；它同时是 guardian，可在等待期内暂停退出 |
| PA06 | H3 | 1 | 4.00 | 0.00 | guardian（部署者 EOA）或 setter 可暂停 lendingManager（还款、提款、清算均 whenNotPaused）与金库（vaultsERC20Approve 失败，提款与清算转出失败）；只有 setter（时间锁）能解除暂停并更换 guardian，阻断能否持续取决于时间锁 |
| PA07 | H3 | 1 | 0.00 | 0.00 | 间接路径：部署者 EOA 是 guardian，可立即暂停；它又持有 TIMELOCK_ADMIN_ROLE，可撤销提议者 0x76cb… 的角色、使时间锁无法排期解除暂停，阻断由这一把密钥维持 |

H1／H2／H3：H1 0.00、H2 0.00、H3 0.00

**密钥集中度（只披露，不计分）**

| 密钥数 | 签名地址（所在多签） | 能走通的路径 | 走不通的路径 |
| ---: | --- | --- | --- |
| 1 | 0x6e8367114af04c6615e13142248c2cd3e26bfc6e（单独持有） | PA03、PA05、PA07 | PA02、PA04、PA06 |
| 2 | 0x6e8367114af04c6615e13142248c2cd3e26bfc6e（单独持有）；0x76cb4faf35708debadcb8eacffc4c050bf2c281e（PR04 1/1） | PA02、PA03、PA04、PA05、PA06、PA07 | — |

**临时阻断（只披露，不计分）：** 最少 1 把密钥即可发起阻断（路径 PA06）；阻断能否持续按 H3 路径的批准者计分。

**参数配置**

| 检查 | 编号 | 市场 | 结果 | 计算 | 理由 |
| --- | --- | --- | --- | --- | --- |
| CK04 | L-C1.1 | MK02 | 100.00 | — | USDC.e 已登记（licensedAssets.assetAddr 与资产地址一致），精度读数用于 _rawToNormalized，价格源绑定为 0x6f57Ff507735BcD3d86af83aF77ABD10395b2904 |
| CK05 | L-C2.1 | MK02 | 60.00 | D_open=0.166667；M=0.01；B_buf=0.01；d1=0.05 | 普通模式（模式 0／风险隔离模式 1 同样使用 maximumLTV 与 normalFloor）下以 USDC.e 作抵押的组合 |
| CK06 | L-C2.3 | MK02 | 0.00 | D_open=0.029126；M=-0.045；B_buf=-0.045；d1=0.01 | 同质模式 2：用户只能存入和借出 lendingModeNum=2 的资产（lendingManager.sol:656、785） |
| CK07 | L-C2.2 | MK02 | 100.00 | r0=0；r_kink=0.0486；r1=9.9274；k_low=0.06075；k_high=49.394 | USDC.e 的借款利率曲线，三个点都由部署的 lendingCoreAlgorithm 在快照上计算返回 |
| CK08 | L-C2.4 | MK02 | 60.00 | — | USDC.e 不是主流资产：不是 0G 原生代币；0G 官方文档的代币地址页（docs.0gfoundation.ai/developer-hub/building-on-0g/contracts-on-0g/token-addresses，2026-12-15 更新，2026-12-18 查询）只列出 W0G 和 a0G，没有列出 USDC、WETH、WBTC、cbBTC 的规范桥接版本，链上版本也不是发行方原生发行。该资产 maximumLTV>0 可作抵押，而协议的资产参数（LicensedAsset）没有任何供应上限字段，存款不受上限约束 → 触发警戒 |
| CK09 | L-C1.1 | MK03 | 100.00 | — | WETH 已登记（licensedAssets.assetAddr 与资产地址一致），精度读数用于 _rawToNormalized，价格源绑定为 0xeC7C6AdcC867E1C22713D14797339750E36538E4 |
| CK10 | L-C2.1 | MK03 | 100.00 | D_open=0.166667；M=0.216；B_buf=0.166667；d1=0.05 | 普通模式（模式 0／风险隔离模式 1 同样使用 maximumLTV 与 normalFloor）下以 WETH 作抵押的组合 |
| CK11 | L-C2.3 | MK03 | 0.00 | D_open=0.029126；M=-0.008；B_buf=-0.008；d1=0.01 | 同质模式 5：用户只能存入和借出 lendingModeNum=5 的资产（lendingManager.sol:656、785） |
| CK12 | L-C2.2 | MK03 | 100.00 | r0=0；r_kink=0.3264；r1=58.408；k_low=0.408；k_high=290.408 | WETH 的借款利率曲线，三个点都由部署的 lendingCoreAlgorithm 在快照上计算返回 |
| CK13 | L-C2.4 | MK03 | 60.00 | — | WETH 不是主流资产：不是 0G 原生代币；0G 官方文档的代币地址页（docs.0gfoundation.ai/developer-hub/building-on-0g/contracts-on-0g/token-addresses，2026-12-15 更新，2026-12-18 查询）只列出 W0G 和 a0G，没有列出 USDC、WETH、WBTC、cbBTC 的规范桥接版本，链上版本也不是发行方原生发行。该资产 maximumLTV>0 可作抵押，而协议的资产参数（LicensedAsset）没有任何供应上限字段，存款不受上限约束 → 触发警戒 |
| CK14 | L-C1.1 | MK04 | 100.00 | — | cbBTC 已登记（licensedAssets.assetAddr 与资产地址一致），精度读数用于 _rawToNormalized，价格源绑定为 0x98DC6E90D4c2f212ed9d124aD2aFBa4833268633；注意：cbBTC 绑定的是 RedStone「WBTC」价格源（与 WBTC 共用），不是 cbBTC 自己的价格源。专项只把「错配且影响估值」记为硬约束，cbBTC 与 WBTC 都是 1:1 BTC 包装，这里没有答 yes，交人工复核 |
| CK15 | L-C2.1 | MK04 | 100.00 | D_open=0.166667；M=0.23；B_buf=0.166667；d1=0.05 | 普通模式（模式 0／风险隔离模式 1 同样使用 maximumLTV 与 normalFloor）下以 cbBTC 作抵押的组合 |
| CK16 | L-C2.3 | MK04 | 100.00 | D_open=0.029126；M=0.01；B_buf=0.01；d1=0.01 | 同质模式 4：用户只能存入和借出 lendingModeNum=4 的资产（lendingManager.sol:656、785） |
| CK17 | L-C2.2 | MK04 | 100.00 | r0=0；r_kink=0.36；r1=64.337；k_low=0.45；k_high=319.885 | cbBTC 的借款利率曲线，三个点都由部署的 lendingCoreAlgorithm 在快照上计算返回 |
| CK18 | L-C2.4 | MK04 | 60.00 | — | cbBTC 不是主流资产：不是 0G 原生代币；0G 官方文档的代币地址页（docs.0gfoundation.ai/developer-hub/building-on-0g/contracts-on-0g/token-addresses，2026-12-15 更新，2026-12-18 查询）只列出 W0G 和 a0G，没有列出 USDC、WETH、WBTC、cbBTC 的规范桥接版本，链上版本也不是发行方原生发行。该资产 maximumLTV>0 可作抵押，而协议的资产参数（LicensedAsset）没有任何供应上限字段，存款不受上限约束 → 触发警戒 |
| CK19 | L-C1.1 | MK05 | 100.00 | — | WBTC 已登记（licensedAssets.assetAddr 与资产地址一致），精度读数用于 _rawToNormalized，价格源绑定为 0x98DC6E90D4c2f212ed9d124aD2aFBa4833268633 |
| CK20 | L-C2.1 | MK05 | 100.00 | D_open=0.166667；M=0.23；B_buf=0.166667；d1=0.05 | 普通模式（模式 0／风险隔离模式 1 同样使用 maximumLTV 与 normalFloor）下以 WBTC 作抵押的组合 |
| CK21 | L-C2.3 | MK05 | 100.00 | D_open=0.029126；M=0.01；B_buf=0.01；d1=0.01 | 同质模式 4：用户只能存入和借出 lendingModeNum=4 的资产（lendingManager.sol:656、785） |
| CK22 | L-C2.2 | MK05 | 100.00 | r0=0；r_kink=0.36；r1=64.337；k_low=0.45；k_high=319.885 | WBTC 的借款利率曲线，三个点都由部署的 lendingCoreAlgorithm 在快照上计算返回 |
| CK23 | L-C2.4 | MK05 | 60.00 | — | WBTC 不是主流资产：不是 0G 原生代币；0G 官方文档的代币地址页（docs.0gfoundation.ai/developer-hub/building-on-0g/contracts-on-0g/token-addresses，2026-12-15 更新，2026-12-18 查询）只列出 W0G 和 a0G，没有列出 USDC、WETH、WBTC、cbBTC 的规范桥接版本，链上版本也不是发行方原生发行。该资产 maximumLTV>0 可作抵押，而协议的资产参数（LicensedAsset）没有任何供应上限字段，存款不受上限约束 → 触发警戒 |
| CK24 | L-C1.1 | MK06 | 100.00 | — | W0G 已登记（licensedAssets.assetAddr 与资产地址一致），精度读数用于 _rawToNormalized，价格源绑定为 0xefe76D1C11F267d8735D240f53317F238D8C77c9 |
| CK25 | L-C2.1 | MK06 | 100.00 | D_open=0.166667；M=0.328；B_buf=0.166667；d1=0.05 | 普通模式（模式 0／风险隔离模式 1 同样使用 maximumLTV 与 normalFloor）下以 W0G 作抵押的组合 |
| CK26 | L-C2.3 | MK06 | 100.00 | D_open=0.029126；M=0.104；B_buf=0.029126；d1=0.01 | 同质模式 3：用户只能存入和借出 lendingModeNum=3 的资产（lendingManager.sol:656、785） |
| CK27 | L-C2.2 | MK06 | 100.00 | r0=0；r_kink=0.07；r1=20.1733；k_low=0.0875；k_high=100.5165 | W0G 的借款利率曲线，三个点都由部署的 lendingCoreAlgorithm 在快照上计算返回 |
| CK28 | L-C2.4 | MK06 | 100.00 | — | W0G 是 0G 原生代币的 ERC-20 形式（0G 官方文档 token-addresses 页：由 WrappedOGBase 预编译支撑），按通用标准 4.3 第 1 条视为原生代币，属于主流资产 |
| CK29 | L-C1.1 | MK07 | 100.00 | — | a0G 已登记（licensedAssets.assetAddr 与资产地址一致），精度读数用于 _rawToNormalized，价格源绑定为 0xB2a6d9a5A88118B608aEbb78DccBB914aCd3a9a0 |
| CK30 | L-C2.1 | MK07 | 100.00 | D_open=0.166667；M=0.2125；B_buf=0.166667；d1=0.05 | 普通模式（模式 0／风险隔离模式 1 同样使用 maximumLTV 与 normalFloor）下以 a0G 作抵押的组合 |
| CK31 | L-C2.3 | MK07 | 100.00 | D_open=0.029126；M=0.16；B_buf=0.029126；d1=0.01 | 同质模式 3：用户只能存入和借出 lendingModeNum=3 的资产（lendingManager.sol:656、785） |
| CK32 | L-C2.2 | MK07 | 100.00 | r0=0；r_kink=0.0781；r1=29.89；k_low=0.097625；k_high=149.0595 | a0G 的借款利率曲线，三个点都由部署的 lendingCoreAlgorithm 在快照上计算返回 |
| CK33 | L-C2.4 | MK07 | 60.00 | — | a0G 不是主流资产：不是 0G 原生代币；0G 官方文档的代币地址页（docs.0gfoundation.ai/developer-hub/building-on-0g/contracts-on-0g/token-addresses，2026-12-15 更新，2026-12-18 查询）只列出 W0G 和 a0G，没有列出 USDC、WETH、WBTC、cbBTC 的规范桥接版本（a0G 是 Ascend 的流动性质押凭证，不是原生代币，也不在 CoinGecko 前 20 或稳定币前 5）。该资产 maximumLTV>0 可作抵押，而协议的资产参数（LicensedAsset）没有任何供应上限字段，存款不受上限约束 → 触发警戒 |
| CK34 | L-C3.1 | ALL | 100.00 | — | 全局只有两个开关：lendingManager.paused（还款、提款、清算均 whenNotPaused）和 lendingVaults.paused（阻断金库转出）。快照时两者均为 false，没有资产级冻结开关；必要操作均可用 |

各市场：MK02 0.00、MK03 0.00、MK04 60.00、MK05 60.00、MK06 100.00、MK07 60.00

**资金与外部依赖**

| 检查 | 编号 | 市场 | 结果 | 计算 | 理由 |
| --- | --- | --- | --- | --- | --- |
| CK39 | L-F1.1 | ALL | N/A | — | 借贷存款随时可取，协议没有明确到期的应付 D(t)（无定期存款、赎回队列）；按 O6 卡，只有存在明确到期的应付时 L-F1.1 才有义务。各市场 S、B、C 已读出，只披露 |
| CK40 | L-F1.2 | ALL | N/A | — | 协议没有专门的储备或保险金，也没有公开承诺最低储备额度（储备因子计提的利差留在凭证代币的 coinValue 中，不单独存放） |
| CK41 | L-F2.1 | ALL | N/A | — | 资金全部存在 lendingVaults；能把超额资产转出的 rebalancer 当前为 0 地址，没有外部策略或管理器 |
| CK42 | L-D2.1 | ALL | 100.00 | — | 价格适配器 zerrowOracleRedstone：价格 ≤0、超过 maxStaleness 或为 0 时一律 revert（拒绝交易，不继续执行）；快照时 6 个资产 getPrice 均正常返回 |
| CK43 | OR-1 | ALL | 100.00 | — | 读价函数 getRedstonePrice 使用 latestRoundData，并要求 block.timestamp − updatedAt ≤ maxStaleness，有时效上限 |
| CK44 | OR-3 | ALL | N/A | — | RedStone 推送价格源（AggregatorV3 接口）不提供置信区间 |
| CK45 | OR-4 | ALL | N/A | — | 0G 是 L1，不是 EVM L2，没有排序器 |
| CK46 | L-D1.1 | MK02 | 100.00 | — | USDC.e 价格源快照时有效：更新时间 1797563578，快照时间 1797576703（2026-12-18T06:51:43Z），价格年龄小于 maxStaleness 25200 秒，getPrice 正常返回；没有备用价格源 |
| CK47 | OR-2 | MK02 | 100.00 | limit_s=43200 | USDC.e 价格源的最大允许年龄与推送心跳比较 |
| CK48 | L-D1.1 | MK03 | 100.00 | — | WETH 价格源快照时有效：更新时间 1797575749，快照时间 1797576703（2026-12-18T06:51:43Z），价格年龄小于 maxStaleness 25200 秒，getPrice 正常返回；没有备用价格源 |
| CK49 | OR-2 | MK03 | 100.00 | limit_s=43200 | WETH 价格源的最大允许年龄与推送心跳比较 |
| CK50 | L-D1.1 | MK04 | 100.00 | — | cbBTC 价格源快照时有效：更新时间 1797574704，快照时间 1797576703（2026-12-18T06:51:43Z），价格年龄小于 maxStaleness 25200 秒，getPrice 正常返回；没有备用价格源 |
| CK51 | OR-2 | MK04 | 100.00 | limit_s=43200 | cbBTC 价格源的最大允许年龄与推送心跳比较 |
| CK52 | L-D1.1 | MK05 | 100.00 | — | WBTC 价格源快照时有效：更新时间 1797574704，快照时间 1797576703（2026-12-18T06:51:43Z），价格年龄小于 maxStaleness 25200 秒，getPrice 正常返回；没有备用价格源 |
| CK53 | OR-2 | MK05 | 100.00 | limit_s=43200 | WBTC 价格源的最大允许年龄与推送心跳比较 |
| CK54 | L-D1.1 | MK06 | 100.00 | — | W0G 价格源快照时有效：更新时间 1797570625，快照时间 1797576703（2026-12-18T06:51:43Z），价格年龄小于 maxStaleness 25200 秒，getPrice 正常返回；没有备用价格源 |
| CK55 | OR-2 | MK06 | 100.00 | limit_s=43200 | W0G 价格源的最大允许年龄与推送心跳比较 |
| CK56 | L-D1.1 | MK07 | 100.00 | — | a0G 价格源快照时有效：更新时间 1797570625，快照时间 1797576703（2026-12-18T06:51:43Z），价格年龄小于 maxStaleness 25200 秒，getPrice 正常返回；没有备用价格源 |
| CK57 | OR-2 | MK07 | 100.00 | limit_s=43200 | a0G 价格源不在 RedStone 官方列表里，是读价时现算的适配合约（快照区块本地分叉追踪）：现算 0G/USD × a0G/FUNDAMENTAL，心跳等于组成源的 6h，与最大允许年龄比较。披露（不计分）：组合源返回的 updatedAt 取的是 0G/USD 的时间（快照时两者中较新的那个），a0G/FUNDAMENTAL 自身的价格年龄不会体现在协议的时效检查里 |

各市场：MK02 100.00、MK03 100.00、MK04 100.00、MK05 100.00、MK06 100.00、MK07 100.00

**得 0 分的市场：** MK02（参数配置）、MK03（参数配置）

**致命项：** XF01 X1（confirmed）：借贷业务的全部升级与资金权限（lendingManager／lendingVaults／预言机 setter、lendingInterface admin、凭证 beacon owner）都由同一个 OZ TimelockController 持有；时间锁最短等待 14400 秒（4 小时），快照时已知的提议者兼执行者是单个 EOA 0x76cb4faf…。一把密钥在 4 小时后即可升级金库并转走全部借贷资产。注：AccessControl 角色不可枚举，只核对了已知地址；XF02 X1（confirmed）：部署者 EOA 0x6e8367…持有时间锁 TIMELOCK_ADMIN_ROLE，可直接给自己授予提议／执行角色，再经 4 小时排期升级借贷合约；它同时是 lendingManager 与金库的 guardian，可在等待期内立即暂停、关掉用户退出。与 XF01 是两把不同的密钥、各自独立成立：同样一把密钥、不足 24 小时、覆盖全部借贷资产；作为管理员它还能即时撤销其他提议者的角色
