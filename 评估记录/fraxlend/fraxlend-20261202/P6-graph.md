# 全量关系图（脚本生成，不要手改）

```mermaid
flowchart LR
  subgraph BZ01["BZ01 · 独立借贷对（Ethereum 主市场）"]
    M01["M01 · FraxlendPair"]
    M02["M02 · FraxlendPairCore"]
    M03["M03 · FraxlendPairAccessControl"]
    M04["M04 · FraxlendPairAccessControlErrors"]
    M05["M05 · FraxlendPairConstants"]
    M06["M06 · Timelock2Step"]
    M07["M07 · VariableInterestRate"]
    M08["M08 · VaultAccount"]
    M09["M09 · SafeERC20"]
  end
  M01 -->|调用| M02
  M01 -->|调用| M03
  M01 -->|调用| M05
  M01 -->|调用| M06
  M01 -->|调用| M07
  M02 -->|调用| M03
  M02 -->|调用| M05
  M02 -->|调用| M07
  M02 -->|调用| M08
  M02 -->|调用| M09
  M03 -->|调用| M04
  M03 -->|调用| M06
  D01{{"D01 · 5档 · 存款、赎回、借款、还款与清算的核心账本记账及本金收付"}}
  M01 -->|实现| D01
  M02 -->|实现| D01
  M05 -->|实现| D01
  M08 -->|实现| D01
  M09 -->|实现| D01
  D02{{"D02 · 5档 · 依实时利用率与半衰期更新存借利率（VariableInterestRate）"}}
  M07 -->|实现| D02
  D03{{"D03 · 5档 · 特权参数配置（Oracle / maxLTV / 清算费率 / 利率合约）与多维"}}
  M03 -->|实现| D03
  M04 -->|实现| D03
  M06 -->|实现| D03
  R01(["R01 · FraxlendPair.timelockAddress()"])
  R01 -->|授予| R01
  R02(["R02 · FraxlendPair.circuitBreakerAddress()"])
  R01 -->|授予| R02
  K01[["K01 · FraxlendPair::setMaxLTV / setLiquidationFees / setOracle / setRateContract / changeFee · H2"]]
  R01 -->|可调用| K01
  K01 -->|作用于| D01
  K01 -->|作用于| D02
  K01 -->|作用于| D03
  K02[["K02 · FraxlendPair::pause / pauseRepay / pauseWithdraw / pauseLiquidate · H3"]]
  R02 -->|可调用| K02
  K02 -->|作用于| D01
  K02 -->|作用于| D03
```
