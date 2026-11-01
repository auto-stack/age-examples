# Gallery 三维基础两入口 Node 作者形式（ag-examples PLAN-011）

Status: delivered by ag-examples PLAN-011 r1（实现/验收提交见计划归档收据；本文件
只描述实际交付并在本仓验证的内容消费，不声称任何未实现的引擎能力；引擎侧能力定义见
auto-ui 仓 `node3d-foundation` 与 `node3d-character-and-runtime-camera` 两 Spec，本仓
是其固定内容消费者）。

## 0. 范围

两个既有三维入口（`g02/main`、`g03/3d`）的活源改为普通 Auto 模块作者形式：作者维护
`src/*.at`（node/view-3d、`model3d`/`group3d`/`player3d`/`mob3d`、具名 `use` 资源），
`generated/<variant>/`（scene/6 + identity.json + closure/ + 哈希名资产副本）只由锁定的
`node2d-lower --profile components-3d-runtime` 产物再生成。旧 scene/4 JSON 与变体按字节
保留为历史，不再是活入口源；`g03/2d` 继续固定 auto-ui/PLAN-019 链不变（源/锁/回执逐字
保持）。两入口共用 `engine-locks/auto-ui-027.json`（auto-ui PLAN-027 交付 f3dea0d：
runtime profile 保持 024 全部静态能力含 model3d，player3d/mob3d 具名内置视觉映射原
Kind::Player/Mob 与原内置 GLB 材质/网格，经 driver 暖上传，内容侧不重编码、不换圆柱）。

纯静态边界：两入口全工程无 model/msg/on，产品 `behavior: null`——不强迫用户 VM/角色/
相机/Tick；静态 behavior 不计 32 空间池，也不声称"所有查询免费"。预算沿原包络：128
场景对象、group/8 有状态 Node、512 潜在 mesh、GLB raw 8MiB/JSON 1MiB/128 nodes/
16 primitives、65536 vertices/primitive、8 资源 32MiB、VM/CPU/8ms 原额，不因多模块放大。

## 1. 十一项原验收义务映射

原 verify_examples 的十一项义务逐项迁到新链（oracle 名即义务 ID；
`tools/verify_node3d_basics.py` 经公开 runner CLI 执行，回执
`previews/<slug>/acceptance-node3d.json`）：

- O01..O05（g02/main）：bounded Run 通过、红部件 >20（2px 采样，rr>150 且 rr>gg+60
  且 rr>bb+60）、绿部件 >20（gg 域同式）、inspect Document == Run 后 Document、GLB 单
  字节变异被引擎具名拒绝→精确恢复→同入口再 Run。实测红/绿各 55 采样像素，与原 877 收据
  55/55 逐字同；capture 77846987… 与原链逐字节相同。
- O06..O11（g03/3d）：deep mob world=(1.8,1.0)（z=0）误差 1e-3（逐层 f32 和）、父移变体
  deep.x=3.8 其余相对关系保持、祖先隐藏 AND（身份保留）、base/hidden 真 Run 通过、两次
  capture 不同、Run 后文档不变（Stop 恢复）。实测 base/hidden capture c40572b7…/a534281a…
  与原链收据逐字节相同——原内置几何/材质/层级/取景全保真。

负控另列不抵扣：`neg_cylinder-substitution-refused`（把 player3d/mob3d 替成 cylinder3d 的
scratch 源经固定 generator 再生后 GPU capture 必须偏离冻结原链 capture——几何对照，不是
kind 名称比对）、`neg_stale-capture-sensitivity`、`neg_cold-regen-<choice>-byte-identity`
（仅 closure+declared assets 冷再生逐字节等，identity 仅 provenance.product 标签差）、
`neg_lifecycle-drift-refused`（每入口 20 轮 fresh Run/Stop 文档与 capture 逐字节稳定；引擎
侧 20 轮暖网格账由 PLAN-027 flow 交付证据覆盖）。

## 2. 来源模式与身份

两入口显式选择 `engine-locks/auto-ui-027.json`（PLAN-027 r1 交付 f3dea0d，引擎 crates 与
master 867819b 逐字节相同）：source-build 模式——本机 `--locked --offline` 重建的
node2d-lower（9de516dc…）与 autographics-authoring（3e57049f…）二进制 sha、SDK 681 文件
/17 包（`prepare_sdk --from-snapshot`，pin 7b987ca8）、依赖 auto-lang 367258e7a +
auto-web ec9c4ba、rustc 1.98.0 (88d9e12ae) 与产品 scene/identity 哈希记录于锁；消费者核
二进制/锁/再生等价，不用任意 JSON/当前 tip/仅字面 SHA 冒充来源。旧 861 exact 锁对剩余
入口严格保留，不放宽。

作者源只含具名 symbol：G02 以 `model3d.glb("../assets/<sha>.glb")` 声明原 1528B MIT 资产
（许可记录 `licenses/<sha>.LICENSE` 字节由 registry 钉定），G03 以 group3d/player3d/mob3d
声明原层级（旧 20/21 → root_3d/child_3d，旧 Kind 1/2 → leaf_player/deep_mob；变体模块与
main 单声明差）。生成 scene 的资源/行 id 由 generator/identity 具名映射，id 不是作者业务
代码；注册校验拒绝缺 use/实例环/未知 prop/错资源端口/组绑定 model 等全部 024 具名拒绝面。

## 3. 离线单包

两个完整单包（`gallery.py package g02|g03`）各含全部子入口/变体、src 闭包、generated
产品、g02 原 GLB+许可、g03 的 019 固定链材料与两代回执、锁/工具/tests。A→B 搬迁后
`validate --all`、十一项验收（B 侧含负控族）、各变体公开 launch 全部从包内独立成立；
坏件（src/scene/closure/GLB/license/lock/receipt）具名拒绝→精确恢复→再绿；错误引擎与
未声明变体具名拒绝。历史内容（g02 scene/4、g03-3d scene/4+变体、g03/2d 全链、877 收据）
逐字节指纹保持，不在包内重跑旧引擎（精确旧 runner 不再字节可复现——019 重建实测 PE 不等
533f0568…≠e5f2ec42…，原件随 ag-008 树删除；差距具名保留，不冒充 legacy Run）。

## 4. provenance

本 Spec 由 ag-examples PLAN-011 r1 建立：义务映射/冻结 CLI/身份锁见 Plan §5/§8 与
`engine-locks/auto-ui-027.json`；执行证据（T-02 探针、T-03 二十项、T-05 收据、T-06 包
电池）见 Plan §9 与 `out/` 收据。016..024 既有 Spec 与锁保持原状，不在本文件重述。
