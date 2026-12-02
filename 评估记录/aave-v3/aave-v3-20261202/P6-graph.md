# 全量关系图（脚本生成，不要手改）

```mermaid
flowchart LR
  subgraph BZ01["BZ01 · 借贷（Ethereum 主市场）"]
    M01["M01 · Pool"]
    M02["M02 · PoolInstance"]
    M03["M03 · PoolStorage"]
    M04["M04 · PoolConfigurator"]
    M05["M05 · PoolConfiguratorInstance"]
    M06["M06 · PoolLogic"]
    M07["M07 · SupplyLogic"]
    M08["M08 · BorrowLogic"]
    M09["M09 · LiquidationLogic"]
    M10["M10 · GenericLogic"]
    M11["M11 · ValidationLogic"]
    M12["M12 · ReserveLogic"]
    M13["M13 · FlashLoanLogic"]
    M14["M14 · ConfiguratorLogic"]
    M15["M15 · EModeConfiguration"]
    M16["M16 · ReserveConfiguration"]
    M17["M17 · UserConfiguration"]
    M18["M18 · TokenMath"]
    M19["M19 · MathUtils"]
    M20["M20 · PercentageMath"]
    M21["M21 · WadRayMath"]
    M22["M22 · DataTypes"]
    M23["M23 · ConfiguratorInputTypes"]
    M24["M24 · Errors"]
    M25["M25 · ACLManager"]
    M26["M26 · PoolAddressesProvider"]
    M27["M27 · AaveOracle"]
    M28["M28 · DefaultReserveInterestRateStrategyV2"]
    M29["M29 · AaveProtocolDataProvider"]
  end
  M01 -->|调用| M02
  M01 -->|调用| M03
  M01 -->|调用| M06
  M01 -->|调用| M07
  M01 -->|调用| M08
  M01 -->|调用| M09
  M01 -->|调用| M10
  M01 -->|调用| M11
  M01 -->|调用| M12
  M01 -->|调用| M13
  M02 -->|调用| M01
  M04 -->|调用| M14
  M05 -->|调用| M04
  M06 -->|调用| M16
  M06 -->|调用| M17
  M06 -->|调用| M22
  M07 -->|调用| M11
  M07 -->|调用| M12
  M07 -->|调用| M14
  M07 -->|调用| M16
  M07 -->|调用| M17
  M07 -->|调用| M20
  M08 -->|调用| M11
  M08 -->|调用| M12
  M08 -->|调用| M14
  M08 -->|调用| M16
  M08 -->|调用| M17
  M08 -->|调用| M20
  M09 -->|调用| M10
  M09 -->|调用| M11
  M09 -->|调用| M12
  M09 -->|调用| M14
  M09 -->|调用| M16
  M09 -->|调用| M17
  M09 -->|调用| M19
  M09 -->|调用| M20
  M10 -->|调用| M15
  M10 -->|调用| M16
  M10 -->|调用| M17
  M10 -->|调用| M20
  M11 -->|调用| M10
  M11 -->|调用| M15
  M11 -->|调用| M16
  M11 -->|调用| M17
  M11 -->|调用| M20
  M12 -->|调用| M18
  M12 -->|调用| M19
  M12 -->|调用| M20
  M13 -->|调用| M11
  M13 -->|调用| M12
  M13 -->|调用| M16
  M13 -->|调用| M20
  M14 -->|调用| M16
  M14 -->|调用| M22
  M18 -->|调用| M20
  M19 -->|调用| M20
  M28 -->|调用| M21
  D01{{"D01 · 5档 · 存款、提款、借款、还款、清算与闪电贷的核心记账及资金划转"}}
  M01 -->|实现| D01
  M02 -->|实现| D01
  M03 -->|实现| D01
  M06 -->|实现| D01
  M07 -->|实现| D01
  M08 -->|实现| D01
  M09 -->|实现| D01
  M10 -->|实现| D01
  M11 -->|实现| D01
  M13 -->|实现| D01
  M15 -->|实现| D01
  M17 -->|实现| D01
  M18 -->|实现| D01
  M20 -->|实现| D01
  M21 -->|实现| D01
  M22 -->|实现| D01
  M24 -->|实现| D01
  D02{{"D02 · 5档 · 依利用率实时计算并更新储备存借利率与复利指数"}}
  M12 -->|实现| D02
  M19 -->|实现| D02
  M28 -->|实现| D02
  D03{{"D03 · 5档 · 为借贷与清算校验提供各资产 USD/ETH 基准估值"}}
  M27 -->|实现| D03
  D04{{"D04 · 5档 · 储备抵押系数、供借上限、只读数据查询及全池/单池紧急暂停控制"}}
  M04 -->|实现| D04
  M05 -->|实现| D04
  M14 -->|实现| D04
  M16 -->|实现| D04
  M23 -->|实现| D04
  M29 -->|实现| D04
  D05{{"D05 · 5档 · 核心合约实现升级与 ACL 权限角色管理"}}
  M25 -->|实现| D05
  M26 -->|实现| D05
  R01(["R01 · PoolAddressesProvider.owner() / DEFAULT_ADMIN_ROLE"])
  R01 -->|授予| R01
  R02(["R02 · ACLManager.POOL_ADMIN_ROLE"])
  R01 -->|授予| R02
  R03(["R03 · ACLManager.EMERGENCY_ADMIN_ROLE"])
  R01 -->|授予| R03
  R04(["R04 · ACLManager.RISK_ADMIN_ROLE"])
  R01 -->|授予| R04
  K01[["K01 · PoolAddressesProvider::setPoolImpl / setPoolConfiguratorImpl / setPriceOracle · H1"]]
  R01 -->|可调用| K01
  K01 -->|作用于| D01
  K01 -->|作用于| D03
  K01 -->|作用于| D05
  K02[["K02 · PoolConfigurator::initReserves / configureReserveAsCollateral · H2"]]
  R02 -->|可调用| K02
  K02 -->|作用于| D01
  K02 -->|作用于| D04
  K03[["K03 · PoolConfigurator::setPoolPause / setReservePause · H3"]]
  R03 -->|可调用| K03
  K03 -->|作用于| D01
  K03 -->|作用于| D04
  K04[["K04 · PoolConfigurator::setSupplyCap / setBorrowCap / setReserveInterestRateParams · H2"]]
  R04 -->|可调用| K04
  K04 -->|作用于| D02
  K04 -->|作用于| D04
```
