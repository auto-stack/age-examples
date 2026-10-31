# Gallery 二维基础五入口 Node 作者形式（ag-examples PLAN-008）

Status: delivered by ag-examples PLAN-008 r1（实现/验收提交见计划归档收据；本文件
只描述实际交付并在本仓验证的内容消费，不声称任何未实现的引擎能力；引擎侧能力
定义见 auto-ui 仓 `node2d-basic-authoring` 与 `node-authoring-consumption` 两
Spec，本仓是其固定内容消费者）。

## 0. 范围

首批五个 Gallery 入口（`g01/main`、`g03/2d`、`g06/layout-a`、`g06/layout-b`、
`g08/2d`）的活源改为普通 Auto 模块作者形式：作者维护 `src/*.at`（node/model/
view-2d/on、`shape2d`/`group2d`/`character2d`/`solid2d`/`camera2d`、具名资源、
普通 `use`），`generated/<variant>/`（scene/6 + 可选 world.at + identity.json +
closure/）只由锁定的 `node2d-lower` 源码重建产物再生成，手改被
scene/identity/closure 三重绑定拒绝。旧的 scene JSON 与直写脚本按字节保留为
历史，不再是活入口源。

入口与 profile：g01 五状态与 g03 三状态为 `scene-2d`（behavior=null 纯场景
play，无 VM、不占 runtime 槽）；g06 两布局与 fast 为 `character-2d`（一个共享
Player 定义经普通 use 被两个布局消费——同一文件，不是拷贝）；g08 主/alt 为
`camera-2d`（显式声明 camera2d，主 bounds x[0,30] y[-4,12] 视口 12x8，alt
bounds x[4,26] y[-2,10] 视口 8x6）。所有原几何/颜色/坐标/固体成员/输入次序/
相机参数为 dbb4b75 基线原值；生成的场景 id 与 roles 由 identity.json 具名映射，
id 不是作者业务代码。

## 1. 36 项原验收义务映射

原 verify_examples/plan875 的 36 个检查义务逐项迁到新链（oracle 名称即义务
ID；`checks/node2d_basics/gallery_runtime.rs` + `tools/verify_node2d_basics.py`
执行，回执 `previews/<slug>/acceptance-node2d.json`）：

- B01-01..12（g01/main）：base 运行、五 capture 两两不同、蓝/半透明红/绿可见、
  黄隐藏、等 alpha 混合、order 翻层、v-color 蓝消绿增、v-position 混合消蓝留
  红增、v-visible 黄现——经真实 GPU 像素类（019 校准的相对类与 stride-4 网格）
  保持原比较式。
- B03-01..06（g03/2d）：深叶 world=(35,5) 逐层 f32 和（不手工展平）、父移
  (55,5)、祖先 AND 隐藏（身份保留）、两运行成功、隐藏 capture 不同、Run 后文档
  不变。
- B06-01..06（g06 两布局各 3 项）：完整走跳交互结果、阶段序列完整性、输入事件
  集完整性。OS 证据边界（T-02 冻结）：历史 OS 探针（--character-check，抢焦点）
  回执仍绑定旧字节，本轮不重跑；新链以真实公共 Host 输入回放关闭同一义务——
  阶段映射 started→started、d-down→input-right-held、moved-right→moved-right、
  jumped→jumped、blur-cleared→input-cleared、stopped→stopped、completed→
  completed，并以独立离散 f32 轨迹 oracle（静止高度=面+半宽+0.002、apex 离散
  界、无双跳/无缓冲跳、layout-b 真掉坑）比旧浅探针更深。
- B06-07..10（g06/layout-a 回执）：两布局几何真不同（文档+几何逐值）、layout-a
  位移原范围、fast 完整结果、speed4→5 位移差恰 30·dt。
- B08-01..08（g08/2d）：tick0 clamp、follow 留在 clamp 内、同 tick 共发布、
  115px letterbox、windowless PNG、暂停无运动、alt 投影、alt letterbox 不同。

另加命名正项 V05-tick-cost-exactly-thirty / V05-lifecycle-twenty-run-cycles-
fresh（原 32/33 额度与生命周期）与 neg_* 负控（33rd 调用 fault 10、篡改
world 拒绝）；负控另计不抵扣旧项。

## 2. 来源模式与身份

迁移入口显式选择 `engine-locks/auto-ui-019.json`（PLAN-019 r1 交付，实现
8209713、Specs 落地 c93adb7）：source-build 模式——本机受控重建的
node2d-lower 与 autographics-authoring 二进制 sha + workspace Cargo.lock +
rustc 记录于 plan-008 source-build record，消费者核二进制/记录/再生等价；不
fallback、不冒充历史 exact-binary。旧锁（root/002/875/004/006/012/017）与旧
回执字节不动；g03/3d、g08/3d 及全部未迁移入口沿原链。SDK 恒为 pinned
7b987ca8/681 文件。

## 3. 单项离线包与恢复

g01/g03/g06/g08 各一个完整包（`gallery.py package`）：新二维 src/变体/产物/
来源、原对应三维（G03/G08）、新旧锁/回执、工具/check 源、过滤 catalog 与
manifest。包内 A 解包→validate→真实 Run 全部声明变体→搬至 B→同样 validate+
Run；closure/ 单独冷再生字节等价；src/world/锁 pin 篡改被拒、精确还原后同入口
恢复。G03/G08 三维内容与历史回执随包保留；若旧 exact 二进制不在盘则具名 gap
（不删内容、不以历史 passed 冒充本次 Run）。

## 4. provenance

本文件由 ag-examples PLAN-008 r1 建立并验证（收据见计划归档）；引擎能力边界
以 auto-ui PLAN-019 两 Spec 为准；总迁移波次见
`auto-ui/docs/design/autographics/gallery-node-authoring-migration.md`（本波
后迁移进度 6/21）。
