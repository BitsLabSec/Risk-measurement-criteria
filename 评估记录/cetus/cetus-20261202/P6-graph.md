# 全量关系图（脚本生成，不要手改）

```mermaid
flowchart LR
  subgraph BZ01["BZ01 · CLMM / DLMM 原生做市与兑换"]
    M01["M01 · cetus_clmm::acl"]
    M02["M02 · cetus_clmm::config"]
    M03["M03 · cetus_clmm::factory"]
    M04["M04 · cetus_clmm::partner"]
    M05["M05 · cetus_clmm::pool"]
    M06["M06 · cetus_clmm::pool_creator"]
    M07["M07 · cetus_clmm::position"]
    M08["M08 · cetus_clmm::position_snapshot"]
    M09["M09 · cetus_clmm::rewarder"]
    M10["M10 · cetus_clmm::tick"]
    M11["M11 · cetus_clmm::utils"]
    M12["M12 · cetus_clmm::clmm_math"]
    M13["M13 · cetus_clmm::tick_math"]
  end
  subgraph BZ02["BZ02 · Aggregator V3 聚合路由"]
    M14["M14 · cetus_aggregator::cetus"]
  end
  subgraph BZ03["BZ03 · Tide RFQ 做市报价"]
    M15[/"M15 · cetus_tide_rfq（外部）"/]
  end
  subgraph BZ04["BZ04 · 条件订单（Limit / DCA）"]
    M16[/"M16 · cetus_limit_dca（外部）"/]
  end
  subgraph BZ05["BZ05 · Cetus Margin 杠杆交易"]
    M17[/"M17 · cetus_margin（外部）"/]
  end
  subgraph BZ06["BZ06 · 策略金库（Strategy Vault）"]
    M18[/"M18 · cetus_strategy_vault（外部）"/]
  end
  subgraph BZ07["BZ07 · Stable Farming 激励农场"]
    M19[/"M19 · cetus_stable_farming（外部）"/]
  end
  subgraph BZ08["BZ08 · LP Burn 与 Vester 补偿"]
    M20[/"M20 · cetus_lp_burn_vester（外部）"/]
  end
  subgraph BZ09["BZ09 · xCETUS 质押与分红"]
    M21[/"M21 · cetus_xcetus_dividends（外部）"/]
  end
  subgraph BZ10["BZ10 · Launchpad 历史发行池"]
    M22[/"M22 · cetus_launchpad（外部）"/]
  end
  M02 -->|调用| M01
  M03 -->|调用| M02
  M03 -->|调用| M05
  M04 -->|调用| M02
  M05 -->|调用| M02
  M05 -->|调用| M07
  M05 -->|调用| M10
  M05 -->|调用| M09
  M05 -->|调用| M04
  M05 -->|调用| M08
  M05 -->|调用| M12
  M05 -->|调用| M13
  M06 -->|调用| M03
  M06 -->|调用| M05
  M07 -->|调用| M12
  M09 -->|调用| M02
  M10 -->|调用| M13
  M14 -->|调用| M05
  M18 -->|调用| M05
  M20 -->|调用| M05
  D01{{"D01 · 5档 · 加减流动性、头寸记账、领取手续费"}}
  M05 -->|实现| D01
  M07 -->|实现| D01
  M10 -->|实现| D01
  M12 -->|实现| D01
  M13 -->|实现| D01
  M11 -->|实现| D01
  D02{{"D02 · 5档 · 兑换与闪电贷"}}
  M05 -->|实现| D02
  M06 -->|实现| D02
  D03{{"D03 · 5档 · 全局配置、角色权限、包版本与紧急暂停"}}
  M02 -->|实现| D03
  M01 -->|实现| D03
  D04{{"D04 · 1档 · 建池、池列表与币种名单"}}
  M03 -->|实现| D04
  D05{{"D05 · 5档 · 奖励金库与合作方返佣"}}
  M09 -->|实现| D05
  M04 -->|实现| D05
  D06{{"D06 · 5档 · 2025 年事件后的头寸快照与恢复入口"}}
  M08 -->|实现| D06
  D07{{"D07 · 5档 · Aggregator V2/V3 全部 26 个 DEX/LST/借贷协议路由适"}}
  M14 -->|实现| D07
  D16{{"D16 · 1档 · Aggregator 路由辅助校验与事件/类型转换工具函数"}}
  M14 -->|实现| D16
  D08{{"D08 · 1档 · Tide RFQ 做市报价成交、SuperAdmin 配置及包升级"}}
  M15 -->|实现| D08
  D09{{"D09 · 1档 · Limit / DCA 条件订单托管余额、keeper 成交与撤单退出"}}
  M16 -->|实现| D09
  D10{{"D10 · 1档 · Margin 杠杆开仓、还款、清算参数与外部 Suilend 适配"}}
  M17 -->|实现| D10
  D11{{"D11 · 1档 · Strategy Vault 份额记账、净退出及池经理费率管理"}}
  M18 -->|实现| D11
  D12{{"D12 · 1档 · Stable Farming 质押凭证、四币奖励释放与领取"}}
  M19 -->|实现| D12
  D13{{"D13 · 1档 · LP Burn 费用/奖励领取与 Vester CETUS 公共释放"}}
  M20 -->|实现| D13
  D14{{"D14 · 1档 · xCETUS 转换/赎回、分红期次结算及分红修正入口"}}
  M21 -->|实现| D14
  D15{{"D15 · 1档 · Launchpad 历史 early/oversubscribed 池余款领取与"}}
  M22 -->|实现| D15
  R01(["R01 · config::AdminCap"])
  R02(["R02 · 0x2::package::UpgradeCap（cetus_clmm）"])
  R03(["R03 · GlobalConfig.acl 角色位 0：ACL_POOL_MANAGER（池管理员）"])
  R01 -->|授予| R03
  R04(["R04 · GlobalConfig.acl 角色位 1：ACL_FEE_TIER_MANAGER（费率档管理员）"])
  R01 -->|授予| R04
  R05(["R05 · GlobalConfig.acl 角色位 2：ACL_CLAIM_PROTOCOL_FEE（协议费领取）"])
  R01 -->|授予| R05
  R06(["R06 · GlobalConfig.acl 角色位 3：ACL_PARTNER_MANAGER（合作方管理员）"])
  R01 -->|授予| R06
  R07(["R07 · GlobalConfig.acl 角色位 4：ACL_REWARDER_MANAGER（奖励管理员）"])
  R01 -->|授予| R07
  R08(["R08 · GlobalConfig.acl 角色位 5：ACL_EMERGENCY_UNPAUSE（解除紧急暂停）"])
  R01 -->|授予| R08
  R09(["R09 · GlobalConfig.acl 角色位 6：ACL_EMERGENCY_PAUSE（紧急暂停）"])
  R01 -->|授予| R09
  R10(["R10 · UpgradeCap（cetus_aggregator::0x492d...396e，外部/发布者升级新包ID；不托管用户存量）"])
  R11(["R11 · tide::SuperAdminCap & UpgradeCap（未开源外部包；checkpoint 346896130 实测）"])
  R12(["R12 · limit_order / dca AdminCap（未开源外部包；PR08 持有）"])
  R13(["R13 · limit_order / dca UpgradeCap（未开源外部包；PR07 持有）"])
  R14(["R14 · margin::AdminCap（role_margin，未开源外部包；PR04 单签持有）"])
  R15(["R15 · margin::UpgradeCap（未开源外部包；PR08 2/3 多签持有）"])
  R16(["R16 · strategy_vault::PoolManager / AdminCap & UpgradeCap（PR05 单签池经理 + PR07 5/10 Admin/UpgradeCap）"])
  R17(["R17 · stable_farming::OperatorCap（PR05 单签）+ AdminCap（PR08）+ UpgradeCap（PR07）"])
  R18(["R18 · lp_burn::AdminCap（PR08）+ UpgradeCap & LockAdminCap（PR07）"])
  R19(["R19 · xcetus / dividends 分红修正权限（PR05 / PR06 单签 OR 路径）+ AdminCap（PR08）+ UpgradeCap（PR07）"])
  R20(["R20 · launchpad::OverAdminCap & UpgradeCap（PR05 单签）+ EarlyAdminCap & UpgradeCap（PR08 2/3）"])
  K01[["K01 · 0x2::package::authorize_upgrade（cetus_clmm） · H1"]]
  R02 -->|可调用| K01
  K01 -->|作用于| D01
  K01 -->|作用于| D02
  K01 -->|作用于| D03
  K01 -->|作用于| D05
  K01 -->|作用于| D06
  K02[["K02 · rewarder::emergent_withdraw · H1"]]
  R01 -->|可调用| K02
  K02 -->|作用于| D05
  K03[["K03 · config::set_roles／add_role／remove_role · H3"]]
  R01 -->|可调用| K03
  K03 -->|作用于| D03
  K04[["K04 · config::update_package_version · H3"]]
  R01 -->|可调用| K04
  K04 -->|作用于| D01
  K04 -->|作用于| D02
  K04 -->|作用于| D03
  K05[["K05 · pool::set_pool_status · H3"]]
  R03 -->|可调用| K05
  K05 -->|作用于| D01
  K06[["K06 · pool::update_fee_rate · H2"]]
  R03 -->|可调用| K06
  K06 -->|作用于| D02
  K07[["K07 · config::emergency_pause · H3"]]
  R09 -->|可调用| K07
  K07 -->|作用于| D01
  K07 -->|作用于| D02
  K07 -->|作用于| D03
  K08[["K08 · config::emergency_unpause · none"]]
  R08 -->|可调用| K08
  K08 -->|作用于| D03
  K09[["K09 · config::update_protocol_fee_rate · H2"]]
  R03 -->|可调用| K09
  K09 -->|作用于| D02
  K10[["K10 · pool::initialize_rewarder／update_emission · none"]]
  R07 -->|可调用| K10
  K10 -->|作用于| D05
  K11[["K11 · pool::collect_protocol_fee · none"]]
  R05 -->|可调用| K11
  K11 -->|作用于| D02
  K12[["K12 · config::add_fee_tier／update_fee_tier／delete_fee_tier · none"]]
  R04 -->|可调用| K12
  K12 -->|作用于| D04
  K13[["K13 · partner::create_partner／update_ref_fee_rate 等 · none"]]
  R06 -->|可调用| K13
  K13 -->|作用于| D05
  K14[["K14 · pool::init_position_snapshot · none"]]
  R03 -->|可调用| K14
  K14 -->|作用于| D06
  K15[["K15 · 0x2::package::authorize_upgrade（aggregator） · none"]]
  R10 -->|可调用| K15
  K15 -->|作用于| D07
  K16[["K16 · tide::super_admin_and_upgrade（未开源外部包） · H1"]]
  R11 -->|可调用| K16
  K16 -->|作用于| D08
  K17[["K17 · 0x2::package::authorize_upgrade（limit_dca） · H1"]]
  R13 -->|可调用| K17
  K17 -->|作用于| D09
  K18[["K18 · limit_dca::admin_ops（未开源外部包） · H2"]]
  R12 -->|可调用| K18
  K18 -->|作用于| D09
  K19[["K19 · 0x2::package::authorize_upgrade（margin） · H1"]]
  R15 -->|可调用| K19
  K19 -->|作用于| D10
  K20[["K20 · margin::admin_config（role_margin 单签） · H2"]]
  R14 -->|可调用| K20
  K20 -->|作用于| D10
  K21[["K21 · strategy_vault::admin_upgrade（PR07） · H1"]]
  R16 -->|可调用| K21
  K21 -->|作用于| D11
  K22[["K22 · strategy_vault::update_live_fee（PR05 单签池经理） · H2"]]
  R16 -->|可调用| K22
  K22 -->|作用于| D11
  K23[["K23 · stable_farming::admin_upgrade（PR07/PR08） · H1"]]
  R17 -->|可调用| K23
  K23 -->|作用于| D12
  K24[["K24 · stable_farming::operator_update_rewards（PR05 单签） · H2"]]
  R17 -->|可调用| K24
  K24 -->|作用于| D12
  K25[["K25 · lp_burn::admin_and_upgrade（PR07/PR08） · H1"]]
  R18 -->|可调用| K25
  K25 -->|作用于| D13
  K26[["K26 · xcetus_dividends::admin_upgrade（PR07/PR08） · H1"]]
  R19 -->|可调用| K26
  K26 -->|作用于| D14
  K27[["K27 · dividends::correct_settlement（PR05/PR06 单签 OR） · H2"]]
  R19 -->|可调用| K27
  K27 -->|作用于| D14
  K28[["K28 · launchpad::over_admin_and_upgrade（PR05 单签） · H1"]]
  R20 -->|可调用| K28
  K28 -->|作用于| D15
  G01>"缺口 G01：Tide RFQ、Limit/DCA、Margin、Strategy Vault"]
  G01 -.- M15
  G01 -.- M16
  G01 -.- M17
  G01 -.- M18
  G01 -.- M19
  G01 -.- M20
  G01 -.- M21
  G01 -.- M22
```
