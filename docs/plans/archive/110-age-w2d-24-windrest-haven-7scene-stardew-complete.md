# PLAN-110: Phase 5 P2 (`W2D-24`) — 《风栖桃源》7 场景扩容、P1 底座全量接入与单包全流程门禁

> **Owner**: `age-examples` (`games/windrest-haven`, `examples/2d/verify_w2d_23.py`)  
> **Depends On**: `auto-ui` `PLAN-248` (`W2D-23` + Phase 5 P1 `CanvasBatcher2d` / `StretchMode2d` / `ChunkStreamer2d` / `LayeredBgmMixer`)  
> **Worktree**: `D:\autostack\age-examples-w2d24` (`branch: plan-110-w2d24`)  
> **Status**: `COMPLETED`

---

## 1. Objectives

1. **高精像素新图集（`assets/pasture_festival.png` + `.json`）**：
   - 补齐鸡/鸭/牛双帧动画、奶酪压榨机、焙茶炉、蛋黄酱机、农舍灶台、谷仓、食槽、灯会牌坊、丰收展台、摊位及好感/增益特效。
2. **7 场景互联扩展（`tools/build_map.py`）**：
   - 在既有 `farm`、`cottage`（追加灶台 `kitchen_hearth`）、`qingxi_town`、`shop_interior`、`spirit_cave` 基础上，新增 **场景 6 `bamboo_pasture`（翠竹牧场：`30×22`）** 与 **场景 7 `moon_festival`（月华灯会广场：`28×20`）**。
3. **第 5 个 AutoLang 模块（`src/ranch.at` + `src/main.at` + `auto_vm.rs`）**：
   - 增加 `livestock_quality_tier`、`artisan_bonus_price`、`fair_rank_code` 实时经 ACE AutoVM 编译执行。
4. **Phase 5 P1 + P2 底座与商业玩法全量接入**：
   - `CanvasBatcher2d` 实时合批统计、`StretchMode2d::CanvasItems + StretchAspect2d::Keep`（含 `1600×720` 等比黑边演示）、`Camera2d::snapped_subpixel_origin()`、`ChunkStreamer2d` 分块流式、`LayeredBgmMixer` 四轨自动交叉淡变。
   - 接入 `LivestockBook`、`ArtisanWorkshop`、`CookingBook` / `BuffTracker2d`、`FestivalBook` 及 4 套自适应 `UiTree2d` 面板（`PastureBoard`、`Cooking`、`FestivalFair`、`WorldMap`）。
5. **单包闭环验证（`examples/2d/verify_w2d_23.py`）**：
   - 编译 `WindRestHaven.exe`、`build_pck.py` 打包 `WindRestHaven.pck`，在空隔离目录实机运行 7 场景完整星露谷循环，截图 6 张并视觉检查，串联 `verify_w2d_22.py --skip-chains` 与 `verify_w2d_18.py --skip-chains`。

## 2. Acceptance Checklist

- [x] `cargo test --jobs 1 --manifest-path games/windrest-haven/runner/Cargo.toml -- --test-threads=1` 全通过（`84 passed; 0 failed`, 0 warnings）。
- [x] `python examples/2d/verify_w2d_23.py --save-shots ...` 全通过（`zones=7, batch=519->12 (0.974), animals=3, artisan=2, cooked=1, fair=100 First, bgm_fest=1.00`，含 6 张截图视觉检查、`verify_w2d_22` 与 `verify_w2d_18` 串联）。
- [x] 更新 `WindRestHaven.exe`、`games/windrest-haven/README.md`，归档并 `--no-ff` 合并，清理 worktree。
