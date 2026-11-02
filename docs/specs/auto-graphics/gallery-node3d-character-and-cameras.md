# Gallery G07/G08 三维角色与运行相机 Node 作者形式（ag-examples PLAN-012）

Status: candidate（ag-examples PLAN-012 T-02..T-06 实测交付；本稿为
docs/specs/auto-graphics/gallery-node3d-character-and-cameras.md 的 SD-01
候选文本，merge 阶段按收据落位。只描述实际交付并在本仓验证的内容消费，
不声称任何未实现的引擎能力；引擎侧能力定义见 auto-ui 仓
`node3d-character-and-runtime-camera` Spec（交付 f3dea0d，Spec sha
95a86660…），本仓是其固定内容消费者。）

## 0. 范围

三个既有三维运动入口（`g07/layout-a`、`g07/layout-b`、`g08/3d`）的活源改为
普通 Auto 模块作者形式：作者维护 `src/*.at`（node/character3d/camera3d/
view-3d、局部 model、`on Life.Tick`、具名 `use` 模块），`generated/<stem>/`
（scene/6 + identity.json + world.at + closure/）只由锁定的
`node2d-lower --profile components-3d-runtime` 产物再生成（entry 文件词干
决定 closure 入口模块名与 document_id 后缀
`plan027-components-3d-runtime-<stem>`）。旧 scene/2 JSON 与 main.at/
main-fast.at/main-alt.at 按字节保留为历史，不再是活入口源；`g08/2d` 继续
固定 auto-ui/PLAN-019 链不变（src/generated/锁/回执逐字保持），不整项升到
027；其他入口不跟升。

三入口共用 `engine-locks/auto-ui-027-r2.json`——与 `auto-ui-027.json` 同一
冻结源身份（engine commit f3dea0d、依赖 auto-lang 367258e7a / auto-web
ec9c4ba、SDK 7b987ca8/681 文件/17 包、rustc 1.98.0 88d9e12ae）的 ag-012 组
重建：PE 字节与 ag-011 组构建（generator 9de516dc…/runner 3e57049f…）不同
（嵌入路径随构建位置变化；identity = commits + rustc，沿 023 锁
sha256_note），重建 sha256 = generator 5449f125…/runner 84f141a3…。旧
exact 锁逐字节保留，g02/g03 回执不受影响。

## 1. 作者组织（wiring B 双胞胎模块）

`character3d` 绑定、局部 model（speed/jump/gravity/vy/grounded/face_x/
face_z）与 Life.Tick 控制器都在 Character 节点；root 只放实例、静态
solid 叶与（g08/3d）root `camera3d` 块。速度/参数变体用独立普通模块复用：
layout 各持 `character.at`（speed 4）与 `characterfast.at`（speed 5）、
g08/3d 持 `character.at` 与 `characteralt.at`（speed 5/jump 7/gravity 18）。
带参节点接法（`node Character(speed: float,…)` 经 view 实例化传参）被实测
拒绝：交付 generator 静默接受但 lower 产物引用自由变量（`jump`/`gravity`/
`speed` 无任何 var 声明），参数不落入 model/on 作用域——证据见 PLAN-012
T-02。原 `ok` 累加变量由编译器注入替代（bind/solid/camera 注入序：作者
Life.Start 之后 bind → solids（root 先/声明序=文档 id 升序）→ camera）。

行映射冻结：根叶先声明序，角色 body 恒为场景末行（layout-a id 3、layout-b
id 4、g08/3d id 5；bind=id、solids=升序、camera target=角色 id）；运行观察
位=对象名 `Main/hero/body`。face_x/face_z 状态与其更新规则逐字保留（原样
未画朝向），经生成 identity getters（`get_Main_hero_face_*`）可观察；源级
负控 `neg_face-rule-mutation-changes-product` 证明规则在链上。

## 2. 原 24 项 oracle 逐名保持

原 checks/gyb/gallery_runtime.rs 的 24 项义务逐名迁到新链
（`tools/verify_node3d_motion.py` 物化 `checks/node3d_motion/gallery_runtime.rs`
适配器，经 Storage::load_project + start_selected_play 真 Auto/Host/GPU
执行，回执 `previews/g07-character3d/acceptance-node3d.json` +
`acceptance-node3d-b.json`、`previews/g08-runtime-cameras/acceptance-node3d.json`）：

- g07/layout-a（9）：import_layout_a（3 圆柱）、forward_moves_on_z
  （60 步 |z|>3.5）、supported_on_ground（y=0.5±1e-3）、windowless_png
  （800×400 >10000B）、frozen_input_still（60 中性 tick 逐位不动）、
  speed4_to_5_sensitive（>1.2×）、diagonal_normalized（对角=轴向 1e-3）、
  x_wall_stops（5.498±0.02 接触包络）、jump_edge_once（apex>1.5 落回
  0.5±0.01，按住不二跳）。
- g07/layout-b（2）：import_layout_b（4 对象）、pit_fall_divergence（同源
  几何坑落差 y<−3）。
- g08/3d（13）：orbit_config_from_source（yaw0/45/8/perspective）、
  vp_identity_tick0（==独立 glam oracle 精确）、forward_and_copublished_vp
  （10 tick 真移动+共发 VP 随新位置且非旧）、yaw90_viewport（drag 90° VP
  ==oracle）、world_motion_rotates_with_orbit（前键随 orbit 转 +x，|dz|
  <1e-3）、orbit_changes_pixels（yaw0/yaw90 像素不同）、paused_zoom_dropped、
  zoom_clamps_at_ceiling（8×1.1^8 夹 12）、stop_restores_document（文档逐
  字节一致）、restart_at_original_position、alt_projection_config（6/30/
  ortho16）、alt_vp_ortho（==正交 oracle）、
  neg_world_axis_source_distinguished（冻结世界轴假源反向对照）。yaw0 前
  键实际 +z 的交付源语义保持，不按文档直觉翻向、不迁移时"修正"。

负控另列不抵扣：`neg_simultaneous-keys-still-normalized`（两键同时按下仍
走归一对角）、`neg_layout-b-fast-divergence-kept`（fast 孪生同坑同落，几
何主导速度）、`neg_lifecycle-drift-refused`（每子项 20 轮 fresh
open/frames/stop 文档与 capture 逐字节稳定）、`neg_cold-regen-<choice>-
byte-identity`（仅 shipped closure 冷再生逐字节等，identity 仅
provenance.product 标签差）、`neg_speed-source-mutation-changes-product`、
`neg_face-rule-mutation-changes-product`、`neg_budget-33rd-charge-refused`
（scratch 双 move3d 源被交付链真 fault 拒绝）、`neg_stale-capture-
sensitivity`（布局 a/b capture 对敏感）。

## 3. 预算与来源

每 tick 恰 4 held + 1 pressed + 26 move + 1 grounded = 32 共享池（六变体
全部如此，无额外绑定）；camera3d basis/读取零空间计费；solid 静态 AABB。
32 边界负控=引擎交付的 two-moves fault 10（027 flow 证据）+ 本仓 scratch
双 move 源真跑拒绝；不抬额度、不改预算单位。VM/资源原额（8 有状态 Node、
128 scene 对象、512 潜在 mesh、GLB/资源域、1000 steps/2ms slice、init 30s/
tick 2s、8ms pump）沿 027/024 保持。

来源闭包：src（LF 行尾）↔ generated closure 逐字节互绑（identity
module:* 哈希、world/scene 绑定 sha、closure 副本哈希三重）；冷再生由锁定
generator 唯一完成，字节等值（identity 仅 provenance.product 差）。launch
时 `scripts/<sha>.at` 为引擎加载的暂存拷贝（gitignore，永不提交）。

## 4. 完整单项包

G07 ZIP（layout-a main/main-fast + layout-b main/main-fast，027-r2 链）与
G08 ZIP（3d main/main-alt 027-r2 链 + 2d main/alt 字节冻结 019 链）：
manifest 逐文件哈希、A→B 搬迁后 validate --all + 24-oracle 验收 + 全变体
公开 launch 从包自身绿；坏件（src/scene/world/closure/receipt/r2 锁
runner pin）具名拒绝→精确恢复→同入口再绿；generator 当 runner、未声明变
体拒绝。历史原件仅指纹核对不重跑（861/plan875 精确 runner 不重建，具名
gap）；g08/2d 八项 B08 义务在提供钉定 019 交付（c93adb77）重建 runner 时
于弃置副本上定向复验（新证据，不重绑冻结回执），未提供则记具名 gap，不
静默降级 fingerprint-only、不裁掉 2d 只打 3d 包。
