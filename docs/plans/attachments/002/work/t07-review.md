# PLAN-002 r1 · T-07 最终复审

## 基线与范围

- 范围：final；复审人身份：同一实现会话，未另开独立 review 会话。已从主 checkout 的当前 Plan、固定实现提交、实际源码、上游已交付证据及新鲜运行结果重建结论；这不是独立会话复核。
- Plan revision：1；实现树：`D:/autostack/.wt/ag-002/ag-examples`；分支：`codex/plan-002-dev`；reviewed commit：`5b3f4b9a0f7008a7beecf2a9dcf0993563ce5aae`；base：`df4e4f014a21bd7a7fe4a847b183bc551b328e1d`。复核前后实现树干净。
- 依赖：auto-ui PLAN-004 内容交付 `0ee5ad0747ec3bb67e1288401fcc31daf3901c6e`，身份修复提交 `0261ae9dacf786beb6dceb630be6af267f242625`，固定 Runner `c960febaf741e4a896d48be13ad62c8ebea257523c72160e4b97347726d847c4`，fresh consumer identity manifest SHA-256 `f59502b49d40338e3b2c8b24f332afb449bca4ef06dcc0b60afab6be7d9cfdeb`（1431 entries）；PLAN-001 delivery `cb4e23cfb3840f2fa9e822b19cf474b7d8a309be`；auto-lang Spec 基线 `dc28204370eded3aad203ef4f53a8c3dc89c4126`。
- 已核对 Spec 输入（在该 auto-lang 基线上与当前 checkout 字节一致）：
  - `docs/specs/auto-graphics/overview.md` SHA-256 `4c7fec8c4dcde9235c7245c51f7a534f94dfa6873df96a2b85706cc937e63a18`
  - `docs/specs/auto-graphics/gallery-basic-six.md` SHA-256 `dac0550244797728508d6520628a4d05e7181fdf88aa11729e0d6739b7333c3e`
  - `docs/specs/auto-graphics/gallery-character-and-cameras.md` SHA-256 `e42edf7cdf14dc5f7e12ecf9419806a1b93b406acdff49e5d5b383ca0d07ae70`
  - `docs/specs/auto-graphics/gallery-runtime-objects.md` SHA-256 `583abcd36f3b9af9a4f3e567d6f3b4670de5cff8ee853a053455708f6354f741`
  - `docs/specs/auto-graphics/sprites-and-image-resources.md` SHA-256 `a3a6a108898682762d3f81fca04359780985186829fed084e8f9d1358e14fd5e`
  - 新目标 `docs/specs/auto-graphics/gallery-sprites-and-frame-animation.md` 在基线上不存在；`GOAL-008` 存在。SD-01 是新增 Gallery 消费知识，不替代/改写 PLAN-004 引擎 Spec；元数据的空 supersedes、单一新目标与 GOAL-008 均正确。
- 冻结的 SD-01 提案副本：[`t07-frozen-spec-delta.md`](t07-frozen-spec-delta.md)，SHA-256 `5d176e8e4018854007da06213f9d1f8b4a84a4ae6bd05ce69b6f2bb1ac3ecf34`。仅为复审快照，未发布 canonical Spec 或更改 ledger。

## 验收映射

| ID | 结果 | 证据 / 覆盖边界 |
|---|---|---|
| AC-01 | pass | PLAN-008 修复后的原路径与 fresh consumer `verify_source.py` 均 PASS；锁绑定 1431-entry identity、681 SDK files、479 packages/29 path edges 与固定 Runner。T-02 的 public `sprites2d`、scene/5、32/33-credit 探针在案。 |
| AC-02 | pass | `gallery.validate --all` 在新鲜 G09 验收预检中通过；T-06 记录 10 IDs/18 entries、4 locks。G09 manifest/scene/PNG/license/runner/source checks 及负控用例已核；旧示例和旧锁无 diff。 |
| AC-03 | pass | 新鲜 atlas 真实 Auto/GPU 验收 9/9；帧 0/1/2、左右翻向、透明底色、CPU/GPU 半透明合成、alt cadence 与 alpha/flip 对照通过。nearest/clamp 像素语义由同一固定 PLAN-004 consumer 的已交付 `sprite_resources`/`public_sprite_frames` 像素用例复用。 |
| AC-04 | partial | character 7 个运行 oracle 通过，实际 idle/jump/fall/land GPU captures 可读且轮廓可辨；但缺少 run 状态 capture 和 character GPU pixel/轮廓断言，见 F-PLAN-002-R1-01。 |
| AC-05 | pass | T-06 单 ZIP 为 31 files/75,614 bytes，SHA-256 `0b6915d4c9a8cc97f06ff471d768edb339b14c2e040ead4c52cd2a0be3982900`；A/B 各 16 个实际 Auto/GPU oracle。tampered PNG、license、选中锁、行为源均拒绝，精确恢复后通过。 |
| AC-06 | needs_fix | F-PLAN-002-R1-01 尚未关闭。 |
| V-01 | pass | Gallery 静态负控、严格 acceptance/oracle/source/license binding、公开 CLI 选择、错 pin/缺 runner/package 路由检查均有在案证据；`verify_g09.py --check-only` 对两入口重新运行。 |
| V-02 | pass | fresh atlas GPU captures 与 9/9 oracle 证明帧/flip/alpha/层序可见；PLAN-004 同一已固定 renderer 的像素单测覆盖 nearest/clamp、裁剪与帧翻转。 |
| V-03 | partial | 状态/位置/Alt motion 比较及 wrong-air-run mutant 已通过；角色截图仅 idle/jump/fall/land，未捕获 run，且角色视觉 oracle 读取已解析 frame rect/位置，不比较实际 GPU 像素。见 F-PLAN-002-R1-01。 |
| V-04 | pass | G09 运行验证覆盖 Pause/Step/Stop/fresh Run、slot destroy/respawn 默认值、stale handle 拒绝。候选 prepare failure/整组 last-good/修复后恢复由精确锁定的 PLAN-004 已交付测试复用：归档计划 T-05 `fail_resource` 注入与 final review V-04 pass；锁的实际内容交付为 `0ee5ad0`，PLAN-008 只修身份生成器。 |
| V-05 | pass | T-06 A/B receipts：`t06-final-ab5/A/receipt.json` SHA-256 `b01fd722cb29664460138e20fe983a887e7f7759a495b2ee9349dfe5d3a48c6f`；`B/receipt.json` SHA-256 `2eb178f31236f877b3e90e599e65fc396af6e15942ef2f9354c7b543b30066e2`。两个目录各 16/16 oracles、8 source hashes/subentry、2 license hashes；ZIP manifest 每文件 digest 已核。 |

## 新鲜复核证据

- 命令：`python tools/verify_g09.py --engine-root D:\autostack\plan-artifacts\ag-examples\plan-002\consumer-plan008-r2\experimental --runner D:\autostack\plan-artifacts\ag-examples\plan-002\target-g09-t02\debug\autographics-authoring.exe --runner-sha c960febaf741e4a896d48be13ad62c8ebea257523c72160e4b97347726d847c4 --out D:\autostack\plan-artifacts\ag-examples\plan-002\review-t07-check --check-only`
- 结果：exit 0；16/16 oracles（atlas 9、character 7）、16 source hashes、两个 license hashes；与已提交 acceptance 精确相符。receipt SHA-256 `f5624d41c89016f740659d6b44f218e704cb5cf804934837aa960f02f4ef1414`；提交 acceptance SHA-256 `f8b96dd376a262df888b08efd30f5d0846891fb662ef0e7d5b9faf764c16dda2`。
- 同一新鲜运行的 character captures（reviewer 已查看 idle/jump/fall/land；这些截图仅本地保存，不是仓库产品）：idle SHA-256 `3ce4b37f8d84d5fe328cfaf0e119863ebb43047b5e13102d3aa2e879e1b94b28`；jump `a1572c9d2e4c3d41e1ecc1f646b01136c5618b60dc989f40dd307f11df1118ce`；fall `528cb1d8f2bfcaedc129f00073f7ba3b50d5c420a4a8058ea5da141b58eb8f66`；land 与 idle 相同（同一 idle pose/位置）。capture 路径在 `D:/autostack/plan-artifacts/ag-examples/plan-002/review-t07-check/artifacts/`。
- T-06 同提交的基础回归在案：`python -m unittest discover -s tests -p test_gallery.py` 60 pass/1 pre-existing skip；`gallery validate --all` 10/18/4 locks。全量 Gallery/AG 仍是计划标注的里程碑项，不冒充本复审通过。

## Finding

**F-PLAN-002-R1-01 — major，原验收覆盖缺口，AC-04 / V-03 / T-05（并使依赖它的 T-06 需重做）**

- 现有规则：PLAN-002 V-03 要求角色状态与真实 Auto/位移对应的帧像素/轮廓 oracle，并要求截图复用对照可区分；AC-04 要求四状态以可辨识姿态呈现，不能用 frame 数字或日志代替画面。
- 重放输入/命令：固定 worktree commit `5b3f4b9…` 与上述 `verify_g09.py --check-only` 命令。`checks/g09/gallery_runtime.rs::run_character` 的 `frame_and_position()` 只读 Host 的解析 frame/flip 与 actor 坐标；`save_capture()` 只把 GPU bytes 写入文件。角色仅在 idle/jump/fall/land 保存截图，没有 run capture，也没有对角色 GPU ROI/轮廓作期望值比较。最终 receipt 中 `character_jump_fall_land` 记录的是 frame rect 和坐标而非图像像素。因此现有 7/7 PASS 可在角色 sprite 未正确渲染但 metadata 正确时仍通过。
- 预期：idle、run 两帧、jump、fall、land 的实际 GPU 像素/轮廓和对应 Auto 状态、位置/相机同 tick 可判定；有一个错误帧或复用旧截图的负控能使相同 oracle 失败，恢复产品脚本后恢复通过；receipt 绑定该图像 oracle 和消费源。
- 已确认原因：验收器没有读取/比较 character capture；不是推测的引擎或产品素材故障。当前截图仅覆盖 idle/jump/fall/land，run 视觉尚无本项实际 capture。新鲜验收仍 exit 0（16/16），证明缺口在 oracle 本身。
- 关闭检查：只需扩展 `checks/g09/gallery_runtime.rs`/`tools/verify_g09.py` 里角色 V-03 图像断言及 stale-capture/错误帧对照；重跑 `verify_g09.py --no-write` 与 `--check-only`。之后重建 acceptance、单项 ZIP，并在 T-06 重跑损坏拒绝/修复和实际 A→B 两次运行。覆盖边界仍为固定 Windows x64 consumer / GPU，不新增平台或滤镜承诺；nearest/clamp 与 candidate last-good 继续按锁复用 PLAN-004 已有像素和失败注入证据。

## 待办门与路由

- T-07：needs_fix，不授予 `reviewed`，不合并。
- Work：回到同一树修复 F-PLAN-002-R1-01，重新打开 T-05、T-06 和依赖验收；先目标性验证再提交新代码基线。
- Merge-owned：新基线通过 review 后才运行/复用受影响的冻结门、合入 master、更新 canonical Spec/ledger/index、执行 clean guard 并清理唯一工作树。
- 全量 Gallery/AG 回归依然按 Plan 留作后续里程碑；本次 fresh consumer/GPU 验收不替代它。
