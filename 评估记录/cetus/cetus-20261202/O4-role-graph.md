# 链上角色关系图（脚本生成，不要手改）

在前期准备的模块—角色—控制关系上，补充了链上实体：模块对应的顶层对象、角色的持有人、多签和时间锁的成员。同一个链上实体只有一个节点。

```mermaid
flowchart LR
  N0(["BZ01 · CLMM / DLMM 原生做市与兑换"])
  N1(["BZ02 · Aggregator V3 聚合路由"])
  N2(["BZ03 · Tide RFQ 做市报价"])
  N3(["BZ04 · 条件订单（Limit / DCA）"])
  N4(["BZ05 · Cetus Margin 杠杆交易"])
  N5(["BZ06 · 策略金库（Strategy Vault）"])
  N6(["BZ07 · Stable Farming 激励农场"])
  N7(["BZ08 · LP Burn 与 Vester 补偿"])
  N8(["BZ09 · xCETUS 质押与分红"])
  N9(["BZ10 · Launchpad 历史发行池"])
  N10["M01 · cetus_clmm::acl"]
  N11["M02 · cetus_clmm::config"]
  N12["M03 · cetus_clmm::factory"]
  N13["M04 · cetus_clmm::partner"]
  N14["M05 · cetus_clmm::pool"]
  N15["M06 · cetus_clmm::pool_creator"]
  N16["M07 · cetus_clmm::position"]
  N17["M08 · cetus_clmm::position_snapshot"]
  N18["M09 · cetus_clmm::rewarder"]
  N19["M10 · cetus_clmm::tick"]
  N20["M11 · cetus_clmm::utils"]
  N21["M12 · cetus_clmm::clmm_math"]
  N22["M13 · cetus_clmm::tick_math"]
  N23["M14 · cetus_aggregator::cetus"]
  N24["M15 · cetus_tide_rfq"]
  N25["M16 · cetus_limit_dca"]
  N26["M17 · cetus_margin"]
  N27["M18 · cetus_strategy_vault"]
  N28["M19 · cetus_stable_farming"]
  N29["M20 · cetus_lp_burn_vester"]
  N30["M21 · cetus_xcetus_dividends"]
  N31["M22 · cetus_launchpad"]
  N32(["R01 · config::AdminCap"])
  N33(["R02 · 0x2::package::UpgradeCap（cetus_clmm）"])
  N34(["R03 · GlobalConfig.acl 角色位 0：ACL_POOL_MANAGER（池管理员）"])
  N35(["R04 · GlobalConfig.acl 角色位 1：ACL_FEE_TIER_MANAGER（费率档管理员）"])
  N36(["R05 · GlobalConfig.acl 角色位 2：ACL_CLAIM_PROTOCOL_FEE（协议费领取）"])
  N37(["R06 · GlobalConfig.acl 角色位 3：ACL_PARTNER_MANAGER（合作方管理员）"])
  N38(["R07 · GlobalConfig.acl 角色位 4：ACL_REWARDER_MANAGER（奖励管理员）"])
  N39(["R08 · GlobalConfig.acl 角色位 5：ACL_EMERGENCY_UNPAUSE（解除紧急暂停）"])
  N40(["R09 · GlobalConfig.acl 角色位 6：ACL_EMERGENCY_PAUSE（紧急暂停）"])
  N41(["R10 · UpgradeCap（cetus_aggregator::0x492d...396e，外部/发布者升级新包ID；不托管用户存量）"])
  N42(["R11 · tide::SuperAdminCap & UpgradeCap（未开源外部包；checkpoint 346896130 实测）"])
  N43(["R12 · limit_order / dca AdminCap（未开源外部包；PR08 持有）"])
  N44(["R13 · limit_order / dca UpgradeCap（未开源外部包；PR07 持有）"])
  N45(["R14 · margin::AdminCap（role_margin，未开源外部包；PR04 单签持有）"])
  N46(["R15 · margin::UpgradeCap（未开源外部包；PR08 2/3 多签持有）"])
  N47(["R16 · strategy_vault::PoolManager / AdminCap & UpgradeCap（PR05 单签池经理 + PR07 5/10 Admin/UpgradeCap）"])
  N48(["R17 · stable_farming::OperatorCap（PR05 单签）+ AdminCap（PR08）+ UpgradeCap（PR07）"])
  N49(["R18 · lp_burn::AdminCap（PR08）+ UpgradeCap & LockAdminCap（PR07）"])
  N50(["R19 · xcetus / dividends 分红修正权限（PR05 / PR06 单签 OR 路径）+ AdminCap（PR08）+ UpgradeCap（PR07）"])
  N51(["R20 · launchpad::OverAdminCap & UpgradeCap（PR05 单签）+ EarlyAdminCap & UpgradeCap（PR08 2/3）"])
  N52[["K01 · 0x2::package::authorize_upgrade（cetus_clmm） · H1"]]
  N53[["K02 · rewarder::emergent_withdraw · H1"]]
  N54[["K03 · config::set_roles／add_role／remove_role · H3"]]
  N55[["K04 · config::update_package_version · H3"]]
  N56[["K05 · pool::set_pool_status · H3"]]
  N57[["K06 · pool::update_fee_rate · H2"]]
  N58[["K07 · config::emergency_pause · H3"]]
  N59[["K08 · config::emergency_unpause · none"]]
  N60[["K09 · config::update_protocol_fee_rate · H2"]]
  N61[["K10 · pool::initialize_rewarder／update_emission · none"]]
  N62[["K11 · pool::collect_protocol_fee · none"]]
  N63[["K12 · config::add_fee_tier／update_fee_tier／delete_fee_tier · none"]]
  N64[["K13 · partner::create_partner／update_ref_fee_rate 等 · none"]]
  N65[["K14 · pool::init_position_snapshot · none"]]
  N66[["K15 · 0x2::package::authorize_upgrade（aggregator） · none"]]
  N67[["K16 · tide::super_admin_and_upgrade（未开源外部包） · H1"]]
  N68[["K17 · 0x2::package::authorize_upgrade（limit_dca） · H1"]]
  N69[["K18 · limit_dca::admin_ops（未开源外部包） · H2"]]
  N70[["K19 · 0x2::package::authorize_upgrade（margin） · H1"]]
  N71[["K20 · margin::admin_config（role_margin 单签） · H2"]]
  N72[["K21 · strategy_vault::admin_upgrade（PR07） · H1"]]
  N73[["K22 · strategy_vault::update_live_fee（PR05 单签池经理） · H2"]]
  N74[["K23 · stable_farming::admin_upgrade（PR07/PR08） · H1"]]
  N75[["K24 · stable_farming::operator_update_rewards（PR05 单签） · H2"]]
  N76[["K25 · lp_burn::admin_and_upgrade（PR07/PR08） · H1"]]
  N77[["K26 · xcetus_dividends::admin_upgrade（PR07/PR08） · H1"]]
  N78[["K27 · dividends::correct_settlement（PR05/PR06 单签 OR） · H2"]]
  N79[["K28 · launchpad::over_admin_and_upgrade（PR05 单签） · H1"]]
  N80[/"object · 0x260693ec…f084"/]
  N81[/"object · 0xdaa46292…3d8f"/]
  N82[/"object · 0x89c1a321…6a75"/]
  N83[/"object · 0xcf1897ae…764c"/]
  N84[/"object · 0xf699e7f2…98d0"/]
  N85[/"object · 0xce7bceef…8f2b"/]
  N86[/"object · 0x4462a572…a274"/]
  N87[/"object · 0x37dd9bf4…8eba"/]
  N88[/"object · 0x33436bba…5a74"/]
  N89[/"object · 0xd3648485…f7dd"/]
  N90[/"object · 0x1a16d655…ec2a"/]
  N91[/"object · 0x252df1ef…be23"/]
  N92[/"object · 0xb82b2013…aecd"/]
  N93[/"object · 0xc4aabc87…7cd9"/]
  N94[/"object · 0xa0e7ccad…a1cf"/]
  N95[/"object · 0x8d848a44…202e"/]
  N96(("PR01 · 0xda7e6003…d113 · EOA"))
  N97(("PR02 · 0x94718229…ab9c · EOA"))
  N98(("PR03 · 0xd2029d6d…f9b8 · EOA"))
  N99(("PR04 · 0xf5c57356…5f9f · EOA"))
  N100(("PR05 · 0xaabf2fed…1580 · EOA"))
  N101(("PR06 · 0x69d3948e…18ee · EOA"))
  N102{{"PR07 · 0xdbfd0b17…4a47 · 多签 5"}}
  N103{{"PR08 · 0x2891c6b8…2c47 · 多签 2"}}
  N104(("PR09 · 0x2713eff5…9c81 · EOA"))
  N0 -->|使用| N10
  N0 -->|使用| N11
  N11 -->|调用| N10
  N0 -->|使用| N12
  N12 -->|调用| N11
  N12 -->|调用| N14
  N0 -->|使用| N13
  N13 -->|调用| N11
  N0 -->|使用| N14
  N14 -->|调用| N11
  N14 -->|调用| N16
  N14 -->|调用| N19
  N14 -->|调用| N18
  N14 -->|调用| N13
  N14 -->|调用| N17
  N14 -->|调用| N21
  N14 -->|调用| N22
  N0 -->|使用| N15
  N15 -->|调用| N12
  N15 -->|调用| N14
  N0 -->|使用| N16
  N16 -->|调用| N21
  N0 -->|使用| N17
  N0 -->|使用| N18
  N18 -->|调用| N11
  N0 -->|使用| N19
  N19 -->|调用| N22
  N0 -->|使用| N20
  N0 -->|使用| N21
  N0 -->|使用| N22
  N1 -->|使用| N23
  N23 -->|调用| N14
  N2 -->|使用| N24
  N3 -->|使用| N25
  N4 -->|使用| N26
  N5 -->|使用| N27
  N27 -->|调用| N14
  N6 -->|使用| N28
  N7 -->|使用| N29
  N29 -->|调用| N14
  N8 -->|使用| N30
  N9 -->|使用| N31
  N32 -->|授予| N34
  N32 -->|授予| N35
  N32 -->|授予| N36
  N32 -->|授予| N37
  N32 -->|授予| N38
  N32 -->|授予| N39
  N32 -->|授予| N40
  N33 -->|可调用| N52
  N52 -->|作用于| N10
  N52 -->|作用于| N11
  N52 -->|作用于| N13
  N52 -->|作用于| N14
  N52 -->|作用于| N15
  N52 -->|作用于| N16
  N52 -->|作用于| N17
  N52 -->|作用于| N18
  N52 -->|作用于| N19
  N52 -->|作用于| N20
  N52 -->|作用于| N21
  N52 -->|作用于| N22
  N32 -->|可调用| N53
  N53 -->|作用于| N13
  N53 -->|作用于| N18
  N32 -->|可调用| N54
  N54 -->|作用于| N10
  N54 -->|作用于| N11
  N32 -->|可调用| N55
  N55 -->|作用于| N10
  N55 -->|作用于| N11
  N55 -->|作用于| N14
  N55 -->|作用于| N15
  N55 -->|作用于| N16
  N55 -->|作用于| N19
  N55 -->|作用于| N20
  N55 -->|作用于| N21
  N55 -->|作用于| N22
  N34 -->|可调用| N56
  N56 -->|作用于| N14
  N56 -->|作用于| N16
  N56 -->|作用于| N19
  N56 -->|作用于| N20
  N56 -->|作用于| N21
  N56 -->|作用于| N22
  N34 -->|可调用| N57
  N57 -->|作用于| N14
  N57 -->|作用于| N15
  N40 -->|可调用| N58
  N58 -->|作用于| N10
  N58 -->|作用于| N11
  N58 -->|作用于| N14
  N58 -->|作用于| N15
  N58 -->|作用于| N16
  N58 -->|作用于| N19
  N58 -->|作用于| N20
  N58 -->|作用于| N21
  N58 -->|作用于| N22
  N39 -->|可调用| N59
  N59 -->|作用于| N10
  N59 -->|作用于| N11
  N34 -->|可调用| N60
  N60 -->|作用于| N14
  N60 -->|作用于| N15
  N38 -->|可调用| N61
  N61 -->|作用于| N13
  N61 -->|作用于| N18
  N36 -->|可调用| N62
  N62 -->|作用于| N14
  N62 -->|作用于| N15
  N35 -->|可调用| N63
  N63 -->|作用于| N12
  N37 -->|可调用| N64
  N64 -->|作用于| N13
  N64 -->|作用于| N18
  N34 -->|可调用| N65
  N65 -->|作用于| N17
  N41 -->|可调用| N66
  N66 -->|作用于| N23
  N42 -->|可调用| N67
  N67 -->|作用于| N24
  N44 -->|可调用| N68
  N68 -->|作用于| N25
  N43 -->|可调用| N69
  N69 -->|作用于| N25
  N46 -->|可调用| N70
  N70 -->|作用于| N26
  N45 -->|可调用| N71
  N71 -->|作用于| N26
  N47 -->|可调用| N72
  N72 -->|作用于| N27
  N47 -->|可调用| N73
  N73 -->|作用于| N27
  N48 -->|可调用| N74
  N74 -->|作用于| N28
  N48 -->|可调用| N75
  N75 -->|作用于| N28
  N49 -->|可调用| N76
  N76 -->|作用于| N29
  N50 -->|可调用| N77
  N77 -->|作用于| N30
  N50 -->|可调用| N78
  N78 -->|作用于| N30
  N51 -->|可调用| N79
  N79 -->|作用于| N31
  N14 -->|链上对象| N80
  N11 -->|链上对象| N81
  N11 -->|链上对象| N82
  N10 -->|链上对象| N83
  N12 -->|链上对象| N84
  N18 -->|链上对象| N85
  N14 -->|链上对象| N86
  N23 -->|链上对象| N87
  N24 -->|链上对象| N88
  N25 -->|链上对象| N89
  N26 -->|链上对象| N90
  N27 -->|链上对象| N91
  N28 -->|链上对象| N92
  N29 -->|链上对象| N93
  N30 -->|链上对象| N94
  N31 -->|链上对象| N95
  N102 -->|签名人 w3| N96
  N102 -->|签名人 w3| N97
  N102 -->|签名人| N98
  N102 -->|签名人| N99
  N102 -->|签名人| N100
  N102 -->|签名人| N101
  N103 -->|签名人| N100
  N103 -->|签名人| N101
  N103 -->|签名人| N99
  N32 -->|持有人| N102
  N33 -->|持有人| N102
  N34 -->|持有人| N103
  N35 -->|持有人| N103
  N36 -->|持有人| N104
  N36 -->|持有人| N100
  N37 -->|持有人| N103
  N38 -->|持有人| N103
  N38 -->|持有人| N99
  N39 -->|持有人| N102
  N40 -->|持有人| N101
  N40 -->|持有人| N97
  N40 -->|持有人| N100
  N40 -->|持有人| N99
  N41 -->|持有人| N103
  N42 -->|持有人| N100
  N43 -->|持有人| N103
  N44 -->|持有人| N102
  N45 -->|持有人| N99
  N46 -->|持有人| N103
  N47 -->|持有人| N102
  N47 -->|持有人| N100
  N48 -->|持有人| N103
  N48 -->|持有人| N102
  N48 -->|持有人| N100
  N49 -->|持有人| N103
  N49 -->|持有人| N102
  N50 -->|持有人| N103
  N50 -->|持有人| N102
  N50 -->|持有人| N100
  N50 -->|持有人| N101
  N51 -->|持有人| N100
  N51 -->|持有人| N103
```
