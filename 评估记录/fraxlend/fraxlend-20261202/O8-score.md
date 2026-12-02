# 链上评分结果

## 快照

| 链 | 区块或检查点 | 哈希或 digest | 时间（UTC） |
| --- | --- | --- | --- |
| evm:1 | 26542742 | 0x44d3a182429ffb1ed3289a9ae887ff65a0954465def7ceda494feb3f606b25b4 | 2026-12-02T13:29:59Z |

**有效期：** 分数只代表快照时点的状态。权限持有人或门限变更、合约升级、核心参数改动后，结果过期，需要重评。

## 结果

- 状态：**已评分**
- 项目链上分：**91.73**
- 业务权重：max(TVL 占比, 5%) 后归一
- 规则版本：onchain-v1.1 / skeleton-v1.2 / workflow-v1.0

| 大项（按业务权重加权，仅展示） | 分数 |
| --- | ---: |
| 权限管理 | 80.00 |
| 参数配置 | 99.08 |
| 资金与外部依赖 | 100.00 |

## 业务 BZ01（lending）

- 状态：**已评分**；业务分 **91.73**；权重 100.00%；TVL 7302430.30 美元

- 说明：选定的 5 个市场 TVL 合计 7302430.30 美元，占业务 TVL 的 100.0%；配置和资金两个大项只代表这部分资金

| 大项 | 分数 |
| --- | ---: |
| 权限管理 | 80.00 |
| 参数配置 | 99.08 |
| 资金与外部依赖 | 100.00 |

**权限路径**

| 路径 | 后果 | 最少密钥数 | 有效延时（小时） | 得分 | 说明 |
| --- | --- | ---: | ---: | ---: | --- |
| PA01 | H2 | 3 | 0.00 | 80.00 | Pair #58/#68/#59 timelockAddress 为 3/5 Safe (0xb174...) → 直接修改 maxLTV / 清算费率 / 预言机 |
| PA02 | H2 | 3 | 48.00 | 95.00 | Pair #1/#16 timelockAddress 为 48h Frax Timelock (0x8412...)，admin 为 3/5 Safe → 延迟后改参数 |
| PA03 | H3 | 3 | 0.00 | 80.00 | CircuitBreaker 1/5 Safe 可发起紧急暂停；Timelock 3/5 Safe 可调用 setCircuitBreaker 替换并解除暂停 |

H1／H2／H3：H1 100.00、H2 80.00、H3 80.00

**密钥集中度（只披露，不计分）**

| 密钥数 | 签名地址（所在多签） | 能走通的路径 | 走不通的路径 |
| ---: | --- | --- | --- |
| 3 | 0x17e06ce6914e3969f7bd37d8b2a563890ca1c96e（PR02 3/5、PR03 1/5）；0x6933bcc3e96f1c4d2cb73cb391d854b18ab7a4f2（PR02 3/5、PR03 1/5）；0x6e74053a3798e0fc9a9775f7995316b27f21c4d2（PR02 3/5、PR03 1/5） | PA01、PA02、PA03 | — |

**临时阻断（只披露，不计分）：** 最少 1 把密钥即可发起阻断（路径 PA03）；阻断能否持续按 H3 路径的批准者计分。

**参数配置**

| 检查 | 编号 | 市场 | 结果 | 计算 | 理由 |
| --- | --- | --- | --- | --- | --- |
| CK001 | L-C1.1 | ALL | 100.00 | — | FraxlendPairRegistry 共登记 71 个独立 Pair 合约，Top-5 Pair 各自独立绑定 asset/collateral/rate/oracle 无混淆 |
| CK002 | L-C3.1 | ALL | 100.00 | — | Top-5 Pair 当前还款、提款与清算入口均未全局阻断，VaultAccount 正常可取 |
| CK003 | L-C2.1 | MK01 | 100.00 | D_open=None；M=0.175；B_buf=0.175；d1=0.05 | sfrxETH / frxUSD（Pair #58） 单一清算缓冲检验（maxLTV=75.0%, cleanLiquidationFee=10.00%） |
| CK004 | L-C2.2 | MK01 | 100.00 | r0=0.0336；r_kink=0.1；r1=1；k_low=0.075886；k_high=7.2 | sfrxETH / frxUSD（Pair #58） VariableInterestRate 双段拐点单调正斜率曲线 |
| CK005 | L-C2.3 | MK01 | N/A | — | sfrxETH / frxUSD（Pair #58） 为单一参数孤立对，无多档 E-mode |
| CK006 | L-C2.4 | MK01 | 100.00 | — | sfrxETH / frxUSD（Pair #58） 孤立 Pair 风险边界限定于单池托管资产与 borrowLimit/depositLimit 控制 |
| CK007 | L-C2.1 | MK02 | 100.00 | D_open=None；M=0.175；B_buf=0.175；d1=0.05 | WBTC / FRAX（Pair #1 V1） 单一清算缓冲检验（maxLTV=75.0%, cleanLiquidationFee=10.00%） |
| CK008 | L-C2.2 | MK02 | 100.00 | r0=0.0025；r_kink=0.0382；r1=0.382；k_low=0.042；k_high=2.292 | WBTC / FRAX（Pair #1 V1） VariableInterestRate 双段拐点单调正斜率曲线 |
| CK009 | L-C2.3 | MK02 | N/A | — | WBTC / FRAX（Pair #1 V1） 为单一参数孤立对，无多档 E-mode |
| CK010 | L-C2.4 | MK02 | 100.00 | — | WBTC / FRAX（Pair #1 V1） 孤立 Pair 风险边界限定于单池托管资产与 borrowLimit/depositLimit 控制 |
| CK011 | L-C2.1 | MK03 | 100.00 | D_open=None；M=0.175；B_buf=0.175；d1=0.05 | sfrxETH / FRAX（Pair #16） 单一清算缓冲检验（maxLTV=75.0%, cleanLiquidationFee=10.00%） |
| CK012 | L-C2.2 | MK03 | 100.00 | r0=0.005；r_kink=0.3866；r1=1.933；k_low=0.436114；k_high=12.3712 | sfrxETH / FRAX（Pair #16） VariableInterestRate 双段拐点单调正斜率曲线 |
| CK013 | L-C2.3 | MK03 | N/A | — | sfrxETH / FRAX（Pair #16） 为单一参数孤立对，无多档 E-mode |
| CK014 | L-C2.4 | MK03 | 100.00 | — | sfrxETH / FRAX（Pair #16） 孤立 Pair 风险边界限定于单池托管资产与 borrowLimit/depositLimit 控制 |
| CK015 | L-C2.1 | MK04 | 100.00 | D_open=None；M=0.175；B_buf=0.175；d1=0.05 | wFRAX / frxUSD（Pair #68） 单一清算缓冲检验（maxLTV=75.0%, cleanLiquidationFee=10.00%） |
| CK016 | L-C2.2 | MK04 | 100.00 | r0=0.0336；r_kink=0.0402；r1=0.402；k_low=0.007543；k_high=2.8944 | wFRAX / frxUSD（Pair #68） VariableInterestRate 双段拐点单调正斜率曲线 |
| CK017 | L-C2.3 | MK04 | N/A | — | wFRAX / frxUSD（Pair #68） 为单一参数孤立对，无多档 E-mode |
| CK018 | L-C2.4 | MK04 | 100.00 | — | wFRAX / frxUSD（Pair #68） 孤立 Pair 风险边界限定于单池托管资产与 borrowLimit/depositLimit 控制 |
| CK019 | L-C2.1 | MK05 | 60.00 | D_open=None；M=0.00725；B_buf=0.00725；d1=0.05 | sUSDe / frxUSD（Pair #59） 单一清算缓冲检验（maxLTV=95.0%, cleanLiquidationFee=4.50%） |
| CK020 | L-C2.2 | MK05 | 100.00 | r0=0.0336；r_kink=0.0336；r1=0.3365；k_low=0；k_high=2.4232 | sUSDe / frxUSD（Pair #59） VariableInterestRate 双段拐点单调正斜率曲线 |
| CK021 | L-C2.3 | MK05 | N/A | — | sUSDe / frxUSD（Pair #59） 为单一参数孤立对，无多档 E-mode |
| CK022 | L-C2.4 | MK05 | 100.00 | — | sUSDe / frxUSD（Pair #59） 孤立 Pair 风险边界限定于单池托管资产与 borrowLimit/depositLimit 控制 |

各市场：MK01 100.00、MK02 100.00、MK03 100.00、MK04 100.00、MK05 60.00

**资金与外部依赖**

| 检查 | 编号 | 市场 | 结果 | 计算 | 理由 |
| --- | --- | --- | --- | --- | --- |
| CK023 | L-F1.1 | ALL | N/A | — | 孤立借贷对无固定到期负债；Top-5 实测空闲现金 + 未偿借款严格等于 totalAsset 账面权益（如 #58: 890,311 + 3,745,084 = 4,635,395） |
| CK024 | L-F1.2 | ALL | N/A | — | 协议未对外承诺固定最低空闲现金比 |
| CK025 | L-F2.1 | ALL | N/A | — | FraxlendPair 直接托管出借资产与抵押品，无外部策略生息再质押路径 |
| CK026 | L-D1.1 | ALL | 100.00 | — | DualOracle / Chainlink 主喂价均在心跳间隔内正常返回估值 |
| CK027 | L-D2.1 | ALL | 100.00 | — | V3 DualOracle 强制比较 lowExchangeRate/highExchangeRate 并内置 maximumOracleDelay=86700s 及偏差告警，不接受静默归零 |
| CK028 | OR-1 | ALL | 100.00 | — | V3 DualOracle 组合 Chainlink/Redstone/Curve EMA/TWAP 双数据源并设上下偏差界（V1 使用 Chainlink ETH/BTC 喂价） |
| CK029 | OR-3 | ALL | 只披露 | — | DualOracle 对 low/high 双价设定 maxOracleDeviation 保护及陈旧拒绝 |
| CK030 | OR-4 | ALL | 100.00 | — | Chainlink<=0 或超时直接回退或触发坏数据标志 |
| CK031 | OR-2 | MK01 | 100.00 | limit_s=7200 | sfrxETH / frxUSD（Pair #58）：ETH/USD Chainlink 0x5f4ec3df (age 984s / hb 3600s)，处于 2 × heartbeat 安全阈内 |
| CK032 | OR-2 | MK02 | 100.00 | limit_s=7200 | WBTC / FRAX（Pair #1 V1）：BTC/USD Chainlink 0xf4030086 (age 1440s / hb 3600s)，处于 2 × heartbeat 安全阈内 |
| CK033 | OR-2 | MK03 | 100.00 | limit_s=7200 | sfrxETH / FRAX（Pair #16）：ETH/USD Chainlink 0x5f4ec3df (age 984s / hb 3600s)，处于 2 × heartbeat 安全阈内 |
| CK034 | OR-2 | MK04 | 100.00 | limit_s=172800 | wFRAX / frxUSD（Pair #68）：FXS/USD Chainlink 0x6ebc52c8 (age 53460s / hb 86400s)，处于 2 × heartbeat 安全阈内 |
| CK035 | OR-2 | MK05 | 100.00 | limit_s=172800 | sUSDe / frxUSD（Pair #59）：sUSDe/USD Chainlink 0xff3bc18ccbd5999ce63e788a1c250a88626ad099 (age 37668s / hb 86400s)，处于 2 × heartbeat 安全阈内 |

各市场：MK01 100.00、MK02 100.00、MK03 100.00、MK04 100.00、MK05 100.00
