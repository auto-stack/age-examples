# AGE 国风种田第一可玩切片（`games/farming`）

单份普通多模块 Auto 源码（`src/{resources,save,farm,field_view,farmer,main}.at`）+ 确定性自绘像素图集（`assets/atlas.png`，160×160 / 25 帧），零回退同源运行于 **AV**、**AC (`ac.mod/1`)** 与 **A2R (`a2r.mod/1`)** 三端。

## 玩法与操作

- **移动**：`W/A/S/D` 或方向键（8 向移动，对角归一化，遇墙停在接触点）
- **交互**：`Space` 或 `E`（单次按下边沿触发：面向最近目标田块，空地播种 / 熟地收获）
- **存档 / 读档**：`F5` 原子保存 Save v1（`save.json`）；`F9` 校验后原子提交恢复
- **暂停 / 退出**：`P` 暂停，`Esc` 退出

## 目录结构

- `src/`：`resources.at`（资源表与校验）、`save.at`（Save v1 校验）、`farm.at`（纯规则辅助）、`field_view.at`（田块表现节点）、`farmer.at`（移动/朝向/边沿锁存）、`main.at`（主 `Farm` 节点与 6 行场景）
- `assets/atlas.png` & `assets/atlas.frames.json`：MIT 确定性 5×5 像素图集（`tools/make_atlas.py` 生成）
- `runner/`：薄宿主执行器 `age-farming-runner`（零玩法逻辑）
- `tools/`：`run.py`、`oracle.py`（独立 f32 Python oracle）、`verify_farming.py`（永久门禁）、`package_farming.py`（冷运行包）

## 快速运行与验证

```powershell
# 1. 显式准备（一次）
python games/farming/tools/verify_farming.py --prepare-only --out <scratch>

# 2. 零编译全后端门禁（AV + AC + A2R，每项 <= 10s）
python games/farming/tools/verify_farming.py --backend all --controls --out <scratch>

# 3. 打包并验证冷运行闭环
python games/farming/tools/package_farming.py --verify-b --out <scratch>/cold
```
