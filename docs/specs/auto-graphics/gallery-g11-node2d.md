# Gallery G11/2d Node2d 内容迁移消费规范

Status: delivered by ag-examples PLAN-007 r1（实现/验收/独立复审提交见计划归档收据；
本文件只描述实际交付并验证的消费规则，不声称任何未实现的引擎能力）。引擎侧能力
规范见 auto-ui `docs/specs/auto-graphics/node2d-g11-authoring.md`（PLAN-017）；
旧 001 基线知识保持只读（auto-lang `docs/specs/auto-graphics/gallery-runtime-objects.md`
与本仓 `docs/plans/attachments/001/work/gallery-g11-contract.md`），未被本文件改写。

## 1. 双引擎固定与子入口路由

G11 保持一个逻辑项、两个必需子入口，净增 0（Gallery 12 逻辑项/21 入口）：

| 子入口 | 引擎锁 | 链 |
|---|---|---|
| `g11/2d` | `engine-locks/auto-ui-017.json`（auto-ui PLAN-017 delivery `9a8a5be`，SDK pin `7b987ca8`/681 文件，runner `6ceeb384…`，生成器 `node2d-lower 369016e9…`） | 声明 Node 模块工程 → 固定 `node2d-lower --profile g11-2d` → 真实 Auto/Host/GPU（`--behavior-api triggers2d`） |
| `g11/3d` | `engine-locks/auto-ui-002.json`（auto-ui PLAN-002 delivery `0ee5ad0`，逐字节保持） | 原 001 历史链，保持不变 |

- 子入口锁经 `example.json` 的 `variants.engine_lock` 声明；`validate/launch/report/
  catalog/package` 一律按子入口选锁：错 runner 双向拒绝（017 runner 于 3d、002 系
  runner 于 2d 均拒）、缺锁拒绝、锁字段硬化校验（commit/delivery/sdk/runner/generator
  sha 与交付身份 pin 不符即拒）。
- `g11/2d` 回执为 `previews/g11-runtime-objects/acceptance-node2d.json`（strict：51 个
  保留 oracle 名逐项 + 仅 `neg_*` 前缀的具名负控、全 passed、runner 绑定、102 文件
  example-relative 源集精确相等）；`acceptance.json` 逐字节保留为 001 历史收据
  （其中旧 2d 记录仅历史，禁止作为新 2d Ready 证据），g11/3d Ready 继续由它证明。
- 任何被用 src 模块、变体选择或生成器/runner 身份改变 ⇒ 旧 Ready 失效，必须精确
  重新准备（固定生成器再生逐字节等价）并重验收；手编 world/scene/identity、复制
  产物冒充再生、以 hash 检查代替运行验收一律无效。

## 2. 内容布局与准备

```
examples/g11-runtime-objects/2d/
  src/            作者源（唯一编辑面）：main.at / main-alt.at（仅声明参数差异：
                  speed 2.0|2.6、危险基线 2.4|0.9、巡逻初速 0.05|0.08；越界反向
                  赋值恒为 ±0.05）、types/resources、player/coin/hazard/goal/
                  void_zone/patrol 组件、六个受检 oracle 变体入口
  generated/      固定工具只读产物：<world>/world.at + scene.agscene + identity.json
                  + closure/；main/main-alt 与 017 交付产物逐字节一致
                  （06d599d6… / 0f38c461…）
```

- `use` 解析按入口目录平铺：变体入口与共享模块同目录（生成器实测约束）。
- 准备命令：`<node2d-lower> --profile g11-2d --entry <2d/src/<entry>.at> --out
  <2d/generated/<entry>>`；内容仓不实现 lowering、不新增第二套玩法逻辑、不在
  checker 中补计分/胜负。
- 场景为 `autographics.scene/6`：scene 内嵌 world 源 sha/bytes 绑定，identity.json
  复述之，closure/ 逐模块与 `src/<module>.at` 字节一致（校验三元组；
  validate 拒绝任何漂移）。
- **8 世界输出身份的权威绑定位置**是 `acceptance-node2d.json` 的 102 文件源集
  （含全部 generated 产物）加每世界 identity.json 的绑定三元组（终审
  F-007-R1-01 澄清）；引擎锁记录交付身份，不重复列世界输出表。

## 3. 公开启动与变体

```
python tools/gallery.py launch g11/2d --engine <017-runner> [--variant main-alt]
        [--frames N] [--report P]
```

- 只组装公共 CLI（`--open <choice.scene>` / `--behavior <choice.behavior>` /
  `--behavior-api triggers2d`）；`--variant` 仅接受 `variants.choices` 声明的键
  （`main`/`main-alt`，默认 `main`），从不把变体串当 scene 路径；其余入口的旧
  `--variant` 语义保持原样。
- scene/6 启动需 `scripts/<world-sha>.at` 物化（launch 工具自动完成，gitignored，
  不入库）；非交互 `--frames N --report P` 判定 = `error==null` + runner 身份匹配
  + `frames==N`；probe 字段与 `passed` 属验收侧，公开 launch 不要求。
- 用户显式 Run；D/右与 A/左行走，三物品一次计分并真销毁，集齐才赢，危险/左越界
  失败，终局冻结，新鲜 Enter 经 accepted 请求开新 Run。

## 4. 验收分母（冻结，不删不弱化）

原 001 的 2D 51 项 oracle 名逐字保留（`G11-2D-01..51`，映射表见冻结合同
`docs/plans/attachments/007/work/gallery-g11-node2d-contract.md` §5）：模板数字 id
（3/4/5）与 pair 数字（0..5）经声明序具名映射观察（amber/azure/rose/hazard/goal/
void_zone）；几何/输入/阈值/计费语义零改动。预算事实沿 017 实测：32 credits/
callback、8 slots/8 pairs、移动 tick 恰 1 事件读、静止 ≤3、N 产生/N+1 读取、移动
收集 tick 恰 32、第 33 计费调用 = 命名 sticky fault 10、静止三收集 14。变体世界
（triple/stay/bag2/geometry/generation/motion-probes）全部为作者源级受检变体走真
链；hidden-still-triggers 与 stale-handle 两项为 pinned SDK 事实的 engine-fact 探针
（负控单列，不抵扣 51）。主/alt 轨迹敏感性以真实新源码证明（复审对照旧 001 回执：
收集 tick 与终点位置逐值一致）。

## 5. 单项离线包与恢复

`python tools/gallery.py package g11 --output <zip>` 单包双锁：新 2d src 全部 +
generated 八世界全部 + README-node2d + 原 3d 三源 + 两把锁 + 新旧回执 + 所需
tools/tests/checks + 过滤 catalog + manifest（逐文件 bytes/sha，无重复/逃逸/链接；
外部资源 0）。A→B：解包 validate → 新 2d main/alt 真公开 Run/GPU → 搬迁 → 同样
可运行；B 不读源仓/target/网络。旧 3d 在 002-era runner 身份下逐 scene 重开冒烟
（原 `d01085ff…` runner 已不在盘，见下）；坏件（src/产物/锁）拒绝后精确恢复再
Run；closure/ 单独 + 固定生成器冷再生逐字节等于冻结产物。

## 6. D-02 旧 002 runner 身份（记录的未决事实）

原 002 runner（sha `d01085ff…`）二进制已不在盘（PLAN-001 清理曾保留于
plan-artifacts，后被 2026-10-31 delete-at-merge 证据政策清空）。同源忠实重建两次
（commit/SDK 锁/构建命令一致，consumer-package 平铺与 worktree 两种布局）分别得
`2ee5acd5…` / `8ce25c02…`，均 ≠ 原哈希（二进制身份路径/环境敏感）。规则：不冒称
原 runner、不改 `engine-locks/auto-ui-002.json` 一字节；重建物仅以"重建身份"具名
使用；3D 25 项主证据 = 源码/锁/回执逐字节保持 + 适用性复用。"旧 3d 在其原
runner 下 inspect" 子项待用户裁决（接受具名重建 / 提供原二进制 / 明示豁免），
裁决记录归档于计划 §10。

## 7. 历史保持与共享触面

逐字节保持：`previews/g11-runtime-objects/acceptance.json`、
`engine-locks/auto-ui-002.json`、`examples/g11-runtime-objects/3d/*`、
`examples/g11-runtime-objects/2d/{main.at,main-alt.at,scene.agscene}`（001 历史
输入，无新链消费路径）、`engine-lock.json` 及其余示例元数据/锁。
`tools/verify_g11.py` 与 `checks/g11/*` 不改（旧链原样可用）；`tools/gallery.py`
仅做 g11-node2d 子入口路由最小扩展；`tools/verify_packages.py` g11 分支要求双
engine、把 node2d 世界的重开交给专用包工具、漂移控制翻转被消费的
`2d/src/main.at`；新 `tools/verify_g11_node2d.py`（5 再生控制 + oracle 驱动）、
`tools/verify_g11_node2d_packages.py`（A→B 双锁包验证）、
`checks/g11_node2d/gallery_runtime.rs`（51+负控 oracle）、
`tests/test_g11_node2d.py`（路由/篡改/回执负控）为本期新增。
