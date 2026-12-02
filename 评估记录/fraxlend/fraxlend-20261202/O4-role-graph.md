# 链上角色关系图（脚本生成，不要手改）

在前期准备的模块—角色—控制关系上，补充了链上实体：模块对应的顶层对象、角色的持有人、多签和时间锁的成员。同一个链上实体只有一个节点。

```mermaid
flowchart LR
  N0(["BZ01 · 独立借贷对（Ethereum 主市场）"])
  N1["M01 · FraxlendPair"]
  N2["M02 · FraxlendPairCore"]
  N3["M03 · FraxlendPairAccessControl"]
  N4["M04 · FraxlendPairAccessControlErrors"]
  N5["M05 · FraxlendPairConstants"]
  N6["M06 · Timelock2Step"]
  N7["M07 · VariableInterestRate"]
  N8["M08 · VaultAccount"]
  N9["M09 · SafeERC20"]
  N10(["R01 · FraxlendPair.timelockAddress()"])
  N11(["R02 · FraxlendPair.circuitBreakerAddress()"])
  N12[["K01 · FraxlendPair::setMaxLTV / setLiquidationFees / setOracle / setRateContract / changeFee · H2"]]
  N13[["K02 · FraxlendPair::pause / pauseRepay / pauseWithdraw / pauseLiquidate · H3"]]
  N14[/"object · 0xab3cb84c…b22d"/]
  N15[/"object · 0x987a96c6…2d17"/]
  N16[("PR01 · 0x8412ebf4…39ca · 时间锁 48.0h")]
  N17{{"PR02 · 0xb1748c79…3f27 · 多签 3"}}
  N18{{"PR03 · 0xfd3065c6…9b8c · 多签 1"}}
  N19(("PR10 · 0x17e06ce6…c96e · EOA"))
  N20(("PR11 · 0x381e2495…4b40 · EOA"))
  N21(("PR12 · 0x6933bcc3…a4f2 · EOA"))
  N22(("PR13 · 0x6e74053a…c4d2 · EOA"))
  N23(("PR14 · 0xc8de9f45…2228 · EOA"))
  N24(("PR15 · 0xcbc616d5…0928 · EOA"))
  N0 -->|使用| N1
  N1 -->|调用| N2
  N1 -->|调用| N3
  N1 -->|调用| N5
  N1 -->|调用| N6
  N1 -->|调用| N7
  N0 -->|使用| N2
  N2 -->|调用| N3
  N2 -->|调用| N5
  N2 -->|调用| N7
  N2 -->|调用| N8
  N2 -->|调用| N9
  N0 -->|使用| N3
  N3 -->|调用| N4
  N3 -->|调用| N6
  N0 -->|使用| N4
  N0 -->|使用| N5
  N0 -->|使用| N6
  N0 -->|使用| N7
  N0 -->|使用| N8
  N0 -->|使用| N9
  N10 -->|授予| N10
  N10 -->|授予| N11
  N10 -->|可调用| N12
  N12 -->|作用于| N1
  N12 -->|作用于| N2
  N12 -->|作用于| N3
  N12 -->|作用于| N4
  N12 -->|作用于| N5
  N12 -->|作用于| N6
  N12 -->|作用于| N7
  N12 -->|作用于| N8
  N12 -->|作用于| N9
  N11 -->|可调用| N13
  N13 -->|作用于| N1
  N13 -->|作用于| N2
  N13 -->|作用于| N3
  N13 -->|作用于| N4
  N13 -->|作用于| N5
  N13 -->|作用于| N6
  N13 -->|作用于| N8
  N13 -->|作用于| N9
  N1 -->|链上对象| N14
  N7 -->|链上对象| N15
  N16 -->|提议者| N17
  N17 -->|签名人| N21
  N17 -->|签名人| N24
  N17 -->|签名人| N19
  N17 -->|签名人| N23
  N17 -->|签名人| N22
  N18 -->|签名人| N21
  N18 -->|签名人| N22
  N18 -->|签名人| N24
  N18 -->|签名人| N19
  N18 -->|签名人| N20
  N10 -->|持有人| N17
  N10 -->|持有人| N16
  N11 -->|持有人| N18
```
