# 全量关系图（脚本生成，不要手改）

```mermaid
flowchart LR
  subgraph BZ01["BZ01 · 现货兑换与做市（Uniswap V3 分叉：SwapRouter02、NonfungiblePositionManager、池子）"]
    M001["M001 · UniswapV3PoolDeployer"]
    M002["M002 · NoDelegateCall"]
    M003["M003 · UniswapV3Factory"]
    M004["M004 · UniswapV3Pool"]
    M005["M005 · Position"]
    M006["M006 · LiquidityMath"]
    M007["M007 · TickBitmap"]
    M008["M008 · Tick"]
    M009["M009 · BitMath"]
    M010["M010 · LowGasSafeMath"]
    M011["M011 · Oracle"]
    M012["M012 · TickMath"]
    M013["M013 · FixedPoint128"]
    M014["M014 · SqrtPriceMath"]
    M015["M015 · TransferHelper"]
    M016["M016 · FullMath"]
    M017["M017 · SafeCast"]
    M018["M018 · FixedPoint96"]
    M019["M019 · UnsafeMath"]
    M020["M020 · SwapMath"]
    M021["M021 · IUniswapV3Factory"]
    M022["M022 · IUniswapV3Pool"]
    M023["M023 · IUniswapV3PoolDeployer"]
    M024["M024 · IERC20Minimal"]
    M025["M025 · IUniswapV3SwapCallback"]
    M026["M026 · IUniswapV3MintCallback"]
    M027["M027 · IUniswapV3FlashCallback"]
    M028["M028 · IUniswapV3PoolActions"]
    M029["M029 · IUniswapV3PoolEvents"]
    M030["M030 · IUniswapV3PoolState"]
    M031["M031 · IUniswapV3PoolOwnerActions"]
    M032["M032 · IUniswapV3PoolDerivedState"]
    M033["M033 · IUniswapV3PoolImmutables"]
    M034["M034 · NonfungiblePositionManager"]
    M035["M035 · LiquidityAmounts"]
    M036["M036 · Path"]
    M037["M037 · PositionKey"]
    M038["M038 · PoolAddress"]
    M039["M039 · ChainId"]
    M040["M040 · PoolTicksCounter"]
    M041["M041 · CallbackValidation"]
    M042["M042 · TransferHelper"]
    M043["M043 · BytesLib"]
    M044["M044 · QuoterV2"]
    M045["M045 · SelfPermit"]
    M046["M046 · LiquidityManagement"]
    M047["M047 · PoolInitializer"]
    M048["M048 · PeripheryImmutableState"]
    M049["M049 · PeripheryPayments"]
    M050["M050 · ERC721Permit"]
    M051["M051 · Multicall"]
    M052["M052 · BlockTimestamp"]
    M053["M053 · PeripheryValidation"]
    M054["M054 · IMulticall"]
    M055["M055 · IPoolInitializer"]
    M056["M056 · IPeripheryImmutableState"]
    M057["M057 · IQuoterV2"]
    M058["M058 · INonfungibleTokenPositionDescriptor"]
    M059["M059 · IERC721Permit"]
    M060["M060 · INonfungiblePositionManager"]
    M061["M061 · IPeripheryPayments"]
    M062["M062 · ISelfPermit"]
    M063["M063 · IWETH9"]
    M064["M064 · IERC20PermitAllowed"]
    M065["M065 · IERC1271"]
    M066["M066 · SwapRouter02"]
    M067["M067 · V2SwapRouter"]
    M068["M068 · V3SwapRouter"]
    M069["M069 · UniswapV2Library"]
    M070["M070 · Constants"]
    M071["M071 · ApproveAndCall"]
    M072["M072 · PeripheryValidationExtended"]
    M073["M073 · ImmutableState"]
    M074["M074 · PeripheryPaymentsWithFeeExtended"]
    M075["M075 · OracleSlippage"]
    M076["M076 · PeripheryPaymentsExtended"]
    M077["M077 · MulticallExtended"]
    M078["M078 · IImmutableState"]
    M079["M079 · IPeripheryPaymentsWithFeeExtended"]
    M080["M080 · ISwapRouter02"]
    M081["M081 · IApproveAndCall"]
    M082["M082 · IMulticallExtended"]
    M083["M083 · IV2SwapRouter"]
    M084["M084 · IV3SwapRouter"]
    M085["M085 · IPeripheryPaymentsExtended"]
    M086["M086 · IOracleSlippage"]
    M903[/"M903 · OpenZeppelin 合约库（Upgradeable、ERC1967/UUPS、BeaconProxy/UpgradeableBeacon、ReentrancyGuard、Pausable、ERC721 等）（外部）"/]
    M904[/"M904 · Uniswap npm 依赖（@uniswap/v3-core、v3-periphery、v2-core，经 node_modules 引入 NPM 与路由）（外部）"/]
    M906[/"M906 · 资产 ERC-20 代币（W0G、USDC.e、WETH、cbBTC、WBTC、a0G、st0G、iAI）（外部）"/]
  end
  subgraph BZ02["BZ02 · 借贷（Zerrow 分叉：lendingInterface、lendingManager、lendingVaults、凭证代币、预言机）"]
    M087["M087 · rewardRecordMock"]
    M088["M088 · coinFactory"]
    M089["M089 · lendingVaults"]
    M090["M090 · LendingManagerModeLib"]
    M091["M091 · LendingInterfaceLib"]
    M092["M092 · lendingManager"]
    M093["M093 · LendingManagerRIMLib"]
    M094["M094 · zerrowOracleRedstone"]
    M095["M095 · LendingManagerLib"]
    M096["M096 · LendingManagerAdminLib"]
    M097["M097 · lendingCoreAlgorithm"]
    M098["M098 · LendingManagerTypes"]
    M099["M099 · LendingManagerSnapshotLib"]
    M100["M100 · LendingManagerAssetLib"]
    M101["M101 · lendingInterface"]
    M102["M102 · ERC20NoTransferUpgradeable"]
    M103["M103 · depositOrLoanCoin"]
    M104["M104 · iLendingManager"]
    M105["M105 · iRewardMini"]
    M106["M106 · iCoinFactory"]
    M107["M107 · iDecimals"]
    M108["M108 · iLendingVaults"]
    M109["M109 · iDepositOrLoanCoin"]
    M110["M110 · AggregatorV3Interface"]
    M111["M111 · iUserFlashLoan"]
    M112["M112 · iLstGimo"]
    M113["M113 · iLendingCoreAlgorithm"]
    M114["M114 · iSlcOracle"]
    M115["M115 · iw0G"]
    M901[/"M901 · RedStone 价格源（AggregatorV3 接口喂价合约）（外部）"/]
    M902[/"M902 · st0G 兑换率提供方（外部）"/]
    M905[/"M905 · TimelockController（OpenZeppelin）与 TimelockCancelGuardian（外部）"/]
  end
  M001 -->|调用| M004
  M001 -->|调用| M023
  M003 -->|调用| M001
  M003 -->|调用| M002
  M003 -->|调用| M004
  M003 -->|调用| M021
  M004 -->|调用| M002
  M004 -->|调用| M005
  M004 -->|调用| M006
  M004 -->|调用| M007
  M004 -->|调用| M008
  M004 -->|调用| M010
  M004 -->|调用| M011
  M004 -->|调用| M012
  M004 -->|调用| M013
  M004 -->|调用| M014
  M004 -->|调用| M015
  M004 -->|调用| M016
  M004 -->|调用| M017
  M004 -->|调用| M020
  M004 -->|调用| M021
  M004 -->|调用| M022
  M004 -->|调用| M023
  M004 -->|调用| M024
  M004 -->|调用| M025
  M004 -->|调用| M026
  M004 -->|调用| M027
  M004 -->|调用| M906
  M005 -->|调用| M006
  M005 -->|调用| M013
  M005 -->|调用| M016
  M007 -->|调用| M009
  M008 -->|调用| M006
  M008 -->|调用| M010
  M008 -->|调用| M012
  M008 -->|调用| M017
  M014 -->|调用| M010
  M014 -->|调用| M016
  M014 -->|调用| M017
  M014 -->|调用| M018
  M014 -->|调用| M019
  M015 -->|调用| M024
  M020 -->|调用| M014
  M020 -->|调用| M016
  M022 -->|调用| M028
  M022 -->|调用| M029
  M022 -->|调用| M030
  M022 -->|调用| M031
  M022 -->|调用| M032
  M022 -->|调用| M033
  M034 -->|调用| M037
  M034 -->|调用| M038
  M034 -->|调用| M045
  M034 -->|调用| M046
  M034 -->|调用| M047
  M034 -->|调用| M048
  M034 -->|调用| M050
  M034 -->|调用| M051
  M034 -->|调用| M053
  M034 -->|调用| M058
  M034 -->|调用| M060
  M034 -->|调用| M904
  M034 -->|调用| M906
  M035 -->|调用| M904
  M036 -->|调用| M043
  M040 -->|调用| M904
  M041 -->|调用| M038
  M041 -->|调用| M904
  M042 -->|调用| M903
  M044 -->|调用| M036
  M044 -->|调用| M038
  M044 -->|调用| M040
  M044 -->|调用| M041
  M044 -->|调用| M048
  M044 -->|调用| M057
  M044 -->|调用| M904
  M045 -->|调用| M062
  M045 -->|调用| M064
  M045 -->|调用| M903
  M046 -->|调用| M035
  M046 -->|调用| M038
  M046 -->|调用| M041
  M046 -->|调用| M048
  M046 -->|调用| M049
  M046 -->|调用| M904
  M047 -->|调用| M048
  M047 -->|调用| M055
  M047 -->|调用| M904
  M048 -->|调用| M056
  M049 -->|调用| M042
  M049 -->|调用| M048
  M049 -->|调用| M061
  M049 -->|调用| M063
  M049 -->|调用| M903
  M049 -->|调用| M906
  M050 -->|调用| M039
  M050 -->|调用| M052
  M050 -->|调用| M059
  M050 -->|调用| M065
  M050 -->|调用| M903
  M051 -->|调用| M054
  M053 -->|调用| M052
  M058 -->|调用| M060
  M059 -->|调用| M903
  M060 -->|调用| M055
  M060 -->|调用| M056
  M060 -->|调用| M059
  M060 -->|调用| M061
  M060 -->|调用| M903
  M063 -->|调用| M903
  M066 -->|调用| M067
  M066 -->|调用| M068
  M066 -->|调用| M071
  M066 -->|调用| M077
  M066 -->|调用| M080
  M066 -->|调用| M904
  M067 -->|调用| M069
  M067 -->|调用| M070
  M067 -->|调用| M073
  M067 -->|调用| M074
  M067 -->|调用| M083
  M067 -->|调用| M903
  M067 -->|调用| M904
  M068 -->|调用| M070
  M068 -->|调用| M074
  M068 -->|调用| M075
  M068 -->|调用| M084
  M068 -->|调用| M903
  M068 -->|调用| M904
  M068 -->|调用| M906
  M069 -->|调用| M904
  M071 -->|调用| M073
  M071 -->|调用| M081
  M071 -->|调用| M903
  M071 -->|调用| M904
  M072 -->|调用| M904
  M073 -->|调用| M078
  M074 -->|调用| M076
  M074 -->|调用| M079
  M074 -->|调用| M904
  M075 -->|调用| M086
  M075 -->|调用| M904
  M076 -->|调用| M085
  M076 -->|调用| M904
  M077 -->|调用| M072
  M077 -->|调用| M082
  M077 -->|调用| M904
  M079 -->|调用| M085
  M079 -->|调用| M904
  M080 -->|调用| M081
  M080 -->|调用| M082
  M080 -->|调用| M083
  M080 -->|调用| M084
  M080 -->|调用| M904
  M082 -->|调用| M904
  M084 -->|调用| M904
  M085 -->|调用| M904
  M088 -->|调用| M103
  M088 -->|调用| M105
  M088 -->|调用| M903
  M089 -->|调用| M104
  M089 -->|调用| M107
  M089 -->|调用| M109
  M089 -->|调用| M903
  M089 -->|调用| M906
  M090 -->|调用| M095
  M090 -->|调用| M098
  M090 -->|调用| M099
  M091 -->|调用| M104
  M091 -->|调用| M107
  M091 -->|调用| M109
  M091 -->|调用| M113
  M091 -->|调用| M114
  M091 -->|调用| M903
  M092 -->|调用| M090
  M092 -->|调用| M093
  M092 -->|调用| M095
  M092 -->|调用| M096
  M092 -->|调用| M098
  M092 -->|调用| M099
  M092 -->|调用| M100
  M092 -->|调用| M108
  M092 -->|调用| M109
  M092 -->|调用| M111
  M092 -->|调用| M113
  M092 -->|调用| M114
  M092 -->|调用| M903
  M092 -->|调用| M906
  M093 -->|调用| M098
  M093 -->|调用| M109
  M094 -->|调用| M110
  M094 -->|调用| M112
  M094 -->|调用| M901
  M094 -->|调用| M902
  M094 -->|调用| M903
  M095 -->|调用| M107
  M095 -->|调用| M109
  M095 -->|调用| M114
  M095 -->|调用| M903
  M096 -->|调用| M098
  M096 -->|调用| M109
  M097 -->|调用| M104
  M097 -->|调用| M109
  M099 -->|调用| M095
  M099 -->|调用| M098
  M100 -->|调用| M095
  M100 -->|调用| M098
  M100 -->|调用| M106
  M100 -->|调用| M903
  M101 -->|调用| M091
  M101 -->|调用| M104
  M101 -->|调用| M107
  M101 -->|调用| M109
  M101 -->|调用| M113
  M101 -->|调用| M114
  M101 -->|调用| M115
  M101 -->|调用| M903
  M101 -->|调用| M906
  M102 -->|调用| M903
  M103 -->|调用| M102
  M103 -->|调用| M104
  M103 -->|调用| M105
  M103 -->|调用| M903
  M103 -->|调用| M906
  BZ02 -.->|共用| M903
  BZ02 -.->|共用| M906
  D01{{"D01 · 5档 · 池子兑换：按价格区间逐步撮合，更新价格、tick、流动性与手续费增长，向接收方转"}}
  M004 -->|实现| D01
  D02{{"D02 · 5档 · 池子添加/移除流动性与头寸记账：更新 tick 与头寸流动性、计算应付代币，核对"}}
  M004 -->|实现| D02
  M005 -->|实现| D02
  M007 -->|实现| D02
  M008 -->|实现| D02
  D03{{"D03 · 5档 · 池子领取：把头寸已记入的 tokensOwed 转给接收方"}}
  M004 -->|实现| D03
  D04{{"D04 · 5档 · 闪电贷：借出代币，回调后按手续费核对归还并累计手续费增长"}}
  M004 -->|实现| D04
  D05{{"D05 · 5档 · 池子协议费：Factory owner 设置协议费比例并提取累计协议费"}}
  M004 -->|实现| D05
  D06{{"D06 · 3档 · 池子初始化与价格观测：设置初始价格，写入和查询价格累积观测（TWAP），供路由滑"}}
  M004 -->|实现| D06
  M011 -->|实现| D06
  D07{{"D07 · 3档 · 池子重入锁与禁止 delegatecall"}}
  M002 -->|实现| D07
  M004 -->|实现| D07
  D08{{"D08 · 5档 · Factory：创建池子、部署池合约、登记费率档、转移 owner"}}
  M001 -->|实现| D08
  M003 -->|实现| D08
  M004 -->|实现| D08
  D09{{"D09 · 5档 · 核心数学库：价格、tick、流动性与代币数量换算，单步兑换计算"}}
  M006 -->|实现| D09
  M009 -->|实现| D09
  M010 -->|实现| D09
  M012 -->|实现| D09
  M013 -->|实现| D09
  M014 -->|实现| D09
  M016 -->|实现| D09
  M017 -->|实现| D09
  M018 -->|实现| D09
  M019 -->|实现| D09
  M020 -->|实现| D09
  D10{{"D10 · 5档 · 池子代币转账辅助"}}
  M015 -->|实现| D10
  D11{{"D11 · 5档 · NPM 头寸管理：铸造头寸 NFT、增减流动性、领取手续费、销毁；记录每个 NF"}}
  M034 -->|实现| D11
  M035 -->|实现| D11
  M037 -->|实现| D11
  M046 -->|实现| D11
  D12{{"D12 · 5档 · NPM 头寸 NFT 的授权与 permit"}}
  M034 -->|实现| D12
  M050 -->|实现| D12
  D13{{"D13 · 5档 · 周边付款：回调中付款、包装/解包原生币、扫出与退回余额"}}
  M042 -->|实现| D13
  M049 -->|实现| D13
  D14{{"D14 · 5档 · 回调校验与池地址推算"}}
  M038 -->|实现| D14
  M041 -->|实现| D14
  M048 -->|实现| D14
  D15{{"D15 · 3档 · 创建并初始化池子（NPM 入口）"}}
  M047 -->|实现| D15
  D16{{"D16 · 5档 · 周边 permit 与批量调用、deadline 检查"}}
  M039 -->|实现| D16
  M045 -->|实现| D16
  M051 -->|实现| D16
  M052 -->|实现| D16
  M053 -->|实现| D16
  D17{{"D17 · 1档 · QuoterV2 只读报价：模拟兑换后回滚，返回报价、价格与跨越 tick 数"}}
  M040 -->|实现| D17
  M044 -->|实现| D17
  D18{{"D18 · 5档 · V3 路由兑换：精确输入/精确输出（单池与多跳），在回调中向池子付款"}}
  M036 -->|实现| D18
  M043 -->|实现| D18
  M068 -->|实现| D18
  D19{{"D19 · 5档 · V2 路由兑换（factoryV2 在 0G 部署中为零地址，路径不可用）"}}
  M067 -->|实现| D19
  M069 -->|实现| D19
  D20{{"D20 · 5档 · 路由付款扩展：拉取、包装、解包、扫出，可带手续费"}}
  M074 -->|实现| D20
  M076 -->|实现| D20
  D21{{"D21 · 5档 · 授权 NPM 并代用户添加流动性"}}
  M071 -->|实现| D21
  D22{{"D22 · 3档 · TWAP 滑点检查"}}
  M075 -->|实现| D22
  D23{{"D23 · 3档 · 带有效期的批量调用与路由不可变地址"}}
  M066 -->|实现| D23
  M070 -->|实现| D23
  M072 -->|实现| D23
  M073 -->|实现| D23
  M077 -->|实现| D23
  D24{{"D24 · 5档 · 存款：用户经 lendingInterface 存入资产，lendingMana"}}
  M092 -->|实现| D24
  M093 -->|实现| D24
  M101 -->|实现| D24
  D25{{"D25 · 5档 · 取款：销毁存款凭证，检查健康因子，从金库转出资产"}}
  M092 -->|实现| D25
  M101 -->|实现| D25
  D26{{"D26 · 5档 · 借款：铸造借款凭证，检查健康因子与借款上限，从金库转出资产"}}
  M092 -->|实现| D26
  M093 -->|实现| D26
  M101 -->|实现| D26
  D27{{"D27 · 5档 · 还款：资产转回金库，销毁借款凭证，更新风险隔离债务"}}
  M092 -->|实现| D27
  M093 -->|实现| D27
  M101 -->|实现| D27
  D28{{"D28 · 5档 · lendingInterface 原生币兼容与退款：包装/解包 W0G、退回多余"}}
  M101 -->|实现| D28
  D29{{"D29 · 5档 · 清算：按健康因子清算，转移凭证与资产，坏账社会化"}}
  M092 -->|实现| D29
  M095 -->|实现| D29
  D30{{"D30 · 5档 · 闪电贷：从金库借出资产，回调后核对归还和手续费"}}
  M092 -->|实现| D30
  M095 -->|实现| D30
  D31{{"D31 · 5档 · 估值与健康因子：读价格、计算用户存借价值、健康因子、凭证价值和金库可用余额"}}
  M092 -->|实现| D31
  M095 -->|实现| D31
  M099 -->|实现| D31
  D32{{"D32 · 5档 · 利息累积：按利用率计算存借利率，更新存款与借款凭证价值"}}
  M092 -->|实现| D32
  M097 -->|实现| D32
  D33{{"D33 · 5档 · 存借凭证代币铸造与销毁、余额按凭证价值换算"}}
  M102 -->|实现| D33
  M103 -->|实现| D33
  D34{{"D34 · 5档 · 凭证代币管理：初始化、setter 转移、奖励合约与铸造锁设置"}}
  M103 -->|实现| D34
  D35{{"D35 · 5档 · 金库：托管全部资产，向 manager 授权转出；rebalancer 处理超额"}}
  M089 -->|实现| D35
  D36{{"D36 · 5档 · 金库管理：初始化、暂停、guardian、setter 转移、升级授权"}}
  M089 -->|实现| D36
  D37{{"D37 · 5档 · lendingManager 管理与升级：初始化、setter 转移、guard"}}
  M092 -->|实现| D37
  M096 -->|实现| D37
  D38{{"D38 · 5档 · 接口白名单与用户对接口的授权"}}
  M092 -->|实现| D38
  M096 -->|实现| D38
  D39{{"D39 · 3档 · 暂停与恢复借贷"}}
  M092 -->|实现| D39
  D40{{"D40 · 3档 · 资产登记与风险参数：登记/重置/注销资产，设置 LTV、清算线、上限、健康因子下"}}
  M092 -->|实现| D40
  M095 -->|实现| D40
  M096 -->|实现| D40
  M100 -->|实现| D40
  D41{{"D41 · 5档 · 凭证管理代理：经 manager 设置凭证铸造锁、奖励合约、setter"}}
  M092 -->|实现| D41
  M096 -->|实现| D41
  D42{{"D42 · 3档 · 用户模式设置：普通、同类、风险隔离"}}
  M090 -->|实现| D42
  M092 -->|实现| D42
  M101 -->|实现| D42
  D43{{"D43 · 5档 · 预言机读价：读 RedStone 喂价并检查陈旧，st0G 按兑换率换算"}}
  M094 -->|实现| D43
  D44{{"D44 · 5档 · 预言机管理：设置喂价、最大陈旧时间、st0G 地址与兑换率来源、setter 转"}}
  M094 -->|实现| D44
  D45{{"D45 · 5档 · 凭证工厂：为资产创建存借凭证 BeaconProxy，设置 beacon、man"}}
  M088 -->|实现| D45
  D46{{"D46 · 5档 · lendingInterface 管理与升级授权"}}
  M101 -->|实现| D46
  D47{{"D47 · 5档 · 奖励记账（mock）权限管理"}}
  M087 -->|实现| D47
  D48{{"D48 · 1档 · 奖励记账（mock）：凭证铸造/销毁时记录用户余额与时间、登记凭证类型"}}
  M087 -->|实现| D48
  D49{{"D49 · 1档 · 借贷只读查询：lendingInterface 与库中的展示计算"}}
  M091 -->|实现| D49
  M092 -->|实现| D49
  M101 -->|实现| D49
  D50{{"D50 · 1档 · 其余代码：接口、事件、类型定义、import、状态变量声明等"}}
  M001 -->|实现| D50
  M002 -->|实现| D50
  M003 -->|实现| D50
  M004 -->|实现| D50
  M005 -->|实现| D50
  M006 -->|实现| D50
  M007 -->|实现| D50
  M008 -->|实现| D50
  M009 -->|实现| D50
  M010 -->|实现| D50
  M011 -->|实现| D50
  M012 -->|实现| D50
  M013 -->|实现| D50
  M014 -->|实现| D50
  M015 -->|实现| D50
  M016 -->|实现| D50
  M017 -->|实现| D50
  M018 -->|实现| D50
  M019 -->|实现| D50
  M020 -->|实现| D50
  M021 -->|实现| D50
  M022 -->|实现| D50
  M023 -->|实现| D50
  M024 -->|实现| D50
  M025 -->|实现| D50
  M026 -->|实现| D50
  M027 -->|实现| D50
  M028 -->|实现| D50
  M029 -->|实现| D50
  M030 -->|实现| D50
  M031 -->|实现| D50
  M032 -->|实现| D50
  M033 -->|实现| D50
  M034 -->|实现| D50
  M035 -->|实现| D50
  M036 -->|实现| D50
  M037 -->|实现| D50
  M038 -->|实现| D50
  M039 -->|实现| D50
  M040 -->|实现| D50
  M041 -->|实现| D50
  M042 -->|实现| D50
  M043 -->|实现| D50
  M044 -->|实现| D50
  M045 -->|实现| D50
  M046 -->|实现| D50
  M047 -->|实现| D50
  M048 -->|实现| D50
  M049 -->|实现| D50
  M050 -->|实现| D50
  M051 -->|实现| D50
  M052 -->|实现| D50
  M053 -->|实现| D50
  M054 -->|实现| D50
  M055 -->|实现| D50
  M056 -->|实现| D50
  M057 -->|实现| D50
  M058 -->|实现| D50
  M059 -->|实现| D50
  M060 -->|实现| D50
  M061 -->|实现| D50
  M062 -->|实现| D50
  M063 -->|实现| D50
  M064 -->|实现| D50
  M065 -->|实现| D50
  M066 -->|实现| D50
  M067 -->|实现| D50
  M068 -->|实现| D50
  M069 -->|实现| D50
  M070 -->|实现| D50
  M071 -->|实现| D50
  M072 -->|实现| D50
  M073 -->|实现| D50
  M074 -->|实现| D50
  M075 -->|实现| D50
  M076 -->|实现| D50
  M077 -->|实现| D50
  M078 -->|实现| D50
  M079 -->|实现| D50
  M080 -->|实现| D50
  M081 -->|实现| D50
  M082 -->|实现| D50
  M083 -->|实现| D50
  M084 -->|实现| D50
  M085 -->|实现| D50
  M086 -->|实现| D50
  M087 -->|实现| D50
  M088 -->|实现| D50
  M089 -->|实现| D50
  M090 -->|实现| D50
  M091 -->|实现| D50
  M092 -->|实现| D50
  M093 -->|实现| D50
  M094 -->|实现| D50
  M095 -->|实现| D50
  M096 -->|实现| D50
  M097 -->|实现| D50
  M098 -->|实现| D50
  M099 -->|实现| D50
  M100 -->|实现| D50
  M101 -->|实现| D50
  M102 -->|实现| D50
  M103 -->|实现| D50
  M104 -->|实现| D50
  M105 -->|实现| D50
  M106 -->|实现| D50
  M107 -->|实现| D50
  M108 -->|实现| D50
  M109 -->|实现| D50
  M110 -->|实现| D50
  M111 -->|实现| D50
  M112 -->|实现| D50
  M113 -->|实现| D50
  M114 -->|实现| D50
  M115 -->|实现| D50
  R01(["R01 · UniswapV3Factory.owner（require(msg.sender == owner)；池子 onlyFactoryOwner 读取 factory.owner()）"])
  R02(["R02 · lendingManager.setter（_requireSetter；AdminLib._requireSetter）"])
  R03(["R03 · lendingManager.guardian（pause 允许 setter 或 guardian）"])
  R02 -->|授予| R03
  R04(["R04 · lendingManager.xInterface 白名单接口 + 用户 interfaceApproval（代用户操作）"])
  R02 -->|授予| R04
  R05(["R05 · lendingVaults.setter（onlySetter、_authorizeUpgrade、pause）"])
  R06(["R06 · lendingVaults.guardian（pause 允许 setter 或 guardian）"])
  R05 -->|授予| R06
  R07(["R07 · lendingVaults.lendingManager（onlyManager）"])
  R05 -->|授予| R07
  R08(["R08 · lendingVaults.rebalancer（onlyRebalancer）"])
  R05 -->|授予| R08
  R09(["R09 · zerrowOracleRedstone.setter（onlySetter、_authorizeUpgrade）"])
  R10(["R10 · coinFactory.setPermissionAddress（require(msg.sender == setPermissionAddress)，含 _authorizeUpgrade）"])
  R11(["R11 · coinFactory.lendingManager（createDeAndLoCoin 只允许 lendingManager）"])
  R10 -->|授予| R11
  R12(["R12 · depositOrLoanCoin.manager（onlyManager：mintCoin、burnCoin）"])
  R13(["R13 · depositOrLoanCoin.setter（onlySetter）"])
  R02 -->|授予| R13
  R14(["R14 · lendingInterface.admin（_authorizeUpgrade、transferAdmin）"])
  R15(["R15 · UpgradeableBeacon.owner（OpenZeppelin Ownable.onlyOwner → upgradeTo；beacon 代码在 node_modules，不在 P2 源码目录，这里登记的是凭证代币绑定 beacon 的位置）"])
  R16(["R16 · rewardRecordMock.setPermissionAddress（onlyPermissionAddress）"])
  K01[["K01 · UniswapV3Factory::setOwner · H2"]]
  R01 -->|可调用| K01
  K01 -->|作用于| D05
  K01 -->|作用于| D08
  K02[["K02 · UniswapV3Factory::enableFeeAmount · none"]]
  R01 -->|可调用| K02
  K02 -->|作用于| D08
  K03[["K03 · UniswapV3Pool::setFeeProtocol · H2"]]
  R01 -->|可调用| K03
  K03 -->|作用于| D01
  K03 -->|作用于| D05
  K04[["K04 · UniswapV3Pool::collectProtocol · none"]]
  R01 -->|可调用| K04
  K04 -->|作用于| D05
  K05[["K05 · lendingManager::upgradeToAndCall（UUPS，_authorizeUpgrade） · H1"]]
  R02 -->|可调用| K05
  K05 -->|作用于| D24
  K05 -->|作用于| D25
  K05 -->|作用于| D26
  K05 -->|作用于| D27
  K05 -->|作用于| D29
  K05 -->|作用于| D30
  K05 -->|作用于| D31
  K05 -->|作用于| D32
  K05 -->|作用于| D37
  K06[["K06 · lendingManager::setup · H1"]]
  R02 -->|可调用| K06
  K06 -->|作用于| D31
  K06 -->|作用于| D32
  K06 -->|作用于| D37
  K07[["K07 · lendingManager::transferSetter / acceptSetter · H1"]]
  R02 -->|可调用| K07
  K07 -->|作用于| D37
  K08[["K08 · lendingManager::setGuardian · H3"]]
  R02 -->|可调用| K08
  K08 -->|作用于| D39
  K09[["K09 · lendingManager::pause · H3"]]
  R02 -->|可调用| K09
  R03 -->|可调用| K09
  K09 -->|作用于| D24
  K09 -->|作用于| D25
  K09 -->|作用于| D26
  K09 -->|作用于| D27
  K09 -->|作用于| D29
  K09 -->|作用于| D30
  K09 -->|作用于| D39
  K10[["K10 · lendingManager::xInterfacesetting · none"]]
  R02 -->|可调用| K10
  K10 -->|作用于| D38
  K11[["K11 · lendingManager::setFloorOfHealthFactor · H2"]]
  R02 -->|可调用| K11
  K11 -->|作用于| D25
  K11 -->|作用于| D26
  K11 -->|作用于| D29
  K11 -->|作用于| D40
  K12[["K12 · lendingManager::licensedAssetsReset · H2"]]
  R02 -->|可调用| K12
  K12 -->|作用于| D26
  K12 -->|作用于| D29
  K12 -->|作用于| D31
  K12 -->|作用于| D32
  K12 -->|作用于| D40
  K13[["K13 · lendingManager::licensedAssetsRegister · none"]]
  R02 -->|可调用| K13
  K13 -->|作用于| D40
  K13 -->|作用于| D45
  K14[["K14 · lendingManager::licensedAssetsDeregister · none"]]
  R02 -->|可调用| K14
  K14 -->|作用于| D40
  K15[["K15 · lendingManager::coinMintLockerSetup / coinRewardContractSetup / coinTransferSetter · none"]]
  R02 -->|可调用| K15
  K15 -->|作用于| D33
  K15 -->|作用于| D34
  K15 -->|作用于| D41
  K16[["K16 · lendingManager::setFlashLoanFeesAddress · none"]]
  R02 -->|可调用| K16
  K16 -->|作用于| D30
  K17[["K17 · lendingVaults::upgradeToAndCall（UUPS，_authorizeUpgrade） · H1"]]
  R05 -->|可调用| K17
  K17 -->|作用于| D35
  K17 -->|作用于| D36
  K18[["K18 · lendingVaults::setManager · H1"]]
  R05 -->|可调用| K18
  K18 -->|作用于| D35
  K19[["K19 · lendingVaults::transferSetter / acceptSetter · H1"]]
  R05 -->|可调用| K19
  K19 -->|作用于| D36
  K20[["K20 · lendingVaults::pause · H3"]]
  R05 -->|可调用| K20
  R06 -->|可调用| K20
  K20 -->|作用于| D25
  K20 -->|作用于| D26
  K20 -->|作用于| D29
  K20 -->|作用于| D35
  K20 -->|作用于| D36
  K21[["K21 · lendingVaults::setRebalancer / excessDisposal · none"]]
  R05 -->|可调用| K21
  R08 -->|可调用| K21
  K21 -->|作用于| D35
  K22[["K22 · lendingVaults::transferNativeToken · none"]]
  R05 -->|可调用| K22
  K22 -->|作用于| D35
  K23[["K23 · zerrowOracleRedstone::upgradeToAndCall（UUPS，_authorizeUpgrade） · H1"]]
  R09 -->|可调用| K23
  K23 -->|作用于| D43
  K23 -->|作用于| D44
  K23 -->|作用于| D31
  K24[["K24 · zerrowOracleRedstone::setTokenFeed / setTokenFeedBatch · H2"]]
  R09 -->|可调用| K24
  K24 -->|作用于| D43
  K24 -->|作用于| D44
  K25[["K25 · zerrowOracleRedstone::setMaxStaleness · H2"]]
  R09 -->|可调用| K25
  K25 -->|作用于| D43
  K25 -->|作用于| D44
  K26[["K26 · zerrowOracleRedstone::setSt0gAdr / setSt0gRateProvider · H2"]]
  R09 -->|可调用| K26
  K26 -->|作用于| D43
  K26 -->|作用于| D44
  K27[["K27 · zerrowOracleRedstone::transferSetter / acceptSetter · H1"]]
  R09 -->|可调用| K27
  K27 -->|作用于| D44
  K28[["K28 · zerrowOracleRedstone::nativeTokenReturn · none"]]
  R09 -->|可调用| K28
  K28 -->|作用于| D44
  K29[["K29 · coinFactory::upgradeToAndCall / setBeacon / settings / rewardTypeSetup / setPA · none"]]
  R10 -->|可调用| K29
  K29 -->|作用于| D45
  K30[["K30 · UpgradeableBeacon::upgradeTo · H1"]]
  R15 -->|可调用| K30
  K30 -->|作用于| D33
  K30 -->|作用于| D34
  K31[["K31 · coinFactory::createDeAndLoCoin · none"]]
  R11 -->|可调用| K31
  K31 -->|作用于| D45
  K32[["K32 · depositOrLoanCoin::mintCoin / burnCoin · none"]]
  R12 -->|可调用| K32
  K32 -->|作用于| D33
  K33[["K33 · depositOrLoanCoin::mintLockerSetup / rewardContractSetup / transferSetter · none"]]
  R13 -->|可调用| K33
  K33 -->|作用于| D34
  K34[["K34 · lendingInterface::upgradeToAndCall（UUPS，_authorizeUpgrade） · H1"]]
  R14 -->|可调用| K34
  K34 -->|作用于| D24
  K34 -->|作用于| D25
  K34 -->|作用于| D26
  K34 -->|作用于| D27
  K34 -->|作用于| D28
  K34 -->|作用于| D46
  K35[["K35 · lendingInterface::transferAdmin / acceptAdmin · H1"]]
  R14 -->|可调用| K35
  K35 -->|作用于| D46
  K37[["K37 · lendingManager::assetsDeposit / withdrawDeposit / lendAsset / repayLoan / userModeSetting / executeFlashLoan（代用户调用） · none"]]
  R04 -->|可调用| K37
  K37 -->|作用于| D24
  K37 -->|作用于| D25
  K37 -->|作用于| D26
  K37 -->|作用于| D27
  K37 -->|作用于| D38
  K37 -->|作用于| D42
  K38[["K38 · lendingVaults::vaultsERC20Approve · none"]]
  R07 -->|可调用| K38
  K38 -->|作用于| D35
  K36[["K36 · rewardRecordMock::setPA / setUpdateAddress · none"]]
  R16 -->|可调用| K36
  K36 -->|作用于| D47
  G02>"缺口 G02：ABDK《Uniswap V3 Peripheral Part 1》报告写「ta"]
  G02 -.- AR05
  G03>"缺口 G03：DX-F1.1 需要池 MK01（a0G/W0G 0.3%）全部头寸的本金应得 "]
  G03 -.- OT07
  G03 -.- RD28
  G03 -.- RD29
  G03 -.- MK01
  G04>"缺口 G04：a0G 市场（MK07）使用的价格源 0xb2a6d9a5…（descripti"]
  G04 -.- OT40
  G04 -.- RD235
  G04 -.- MK07
  G05>"缺口 G05：角色 R04（lendingManager.xInterface 白名单）由 l"]
  G05 -.- PR05
  G05 -.- PR06
  G05 -.- R04
  G05 -.- R07
  G05 -.- R08
  G05 -.- R11
  G05 -.- R12
  G05 -.- R13
  G05 -.- R16
```
