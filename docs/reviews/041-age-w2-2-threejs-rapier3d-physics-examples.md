# PLAN-041 r1 独立复审

首轮候选 `33b10c4d10ae92d8990682bd5ba108534b0df9f2` 的只读审查为 `needs_fix`。两个负控原从空输出开始，刹车原比较有符号速度。修复后仅改判据与规范，以下为通过复审的独立记录。

**`PASS`。** 两项原 Oracle 发现已关闭，未发现剩余审查阻断。复审绑定 `age-examples@d2ec46ae6c8159dfc231c2b02b542d944a1e9e41`、冻结父提交及观察时主线 `bc2a746af01605b5c370e13abc2fd44fdfc02c97`。工作树干净，`git diff --check` 通过。从首轮候选到本候选只修改 W2-2 验证脚本和 SD-01。批准 SD-01 Git blob `4e623a3b5548ed448ace0cf39a2da582e6c1d7aa`。[验收合同](../plans/archived/041-age-w2-2-threejs-rapier3d-physics-examples.md) · [SD-01](../specs/auto-graphics/threejs-w2-2-rapier3d-physics.md)

## AC-04 负控在既有成功输出上执行

脚本先在 `invalid` 与 `over-budget` 各自的最终路径用合法源码生成 PNG、物理、相机和统计四件产物。负控复用相同路径，运行前逐件读取 SHA-256，运行后同时校验非零退出、约定诊断和四个 SHA-256 等值。缺少任何一个文件会直接失败。损害输入分别为负半尺寸 `-0.1` 和 `4097` 个实例。发布日志显示每一前缀先 `exit=0`、再 `exit=1`，全套脚本最后 PASS。独立读取八个文件均存在且非空。超预算反例保留下来的四件文件与单独的 instancing 初始正控产物均逐字节相等。[保旧断言](../../tools/verify_threejs_w2_2.py#L107) · [负控构造](../../tools/verify_threejs_w2_2.py#L236)

| 已存在的产物 | 负尺寸检查后的 SHA-256 | 超预算检查后的 SHA-256 |
|---|---|---|
| PNG | `e0fe0bb29a13598d5ce764fa50b88dd2acd3b8d856d9acfb24284947a9001b8a` | `1d379dd214baafcde48a5645d68b20e2883174fb5337c77bbce57cf2c903f5fd` |
| 物理 | `605f783d49a45f4d8196aca23766c3a16671f766dfbb0daf2a50c65bb134b868` | `c60eaec0ca1cd3d9a0d35654c720a607915f87d986eec20e189d7b02a5a2517d` |
| 相机 | `c530cc0abb4eb347303075775abd6682a5eb7be207c32f0c990c2584a0cd7554` | `d8fd1de6749dc35862f7694e991ae9edc71702ac7887b5c99a424666707bf8bd` |
| 统计 | `a000b10379eeab42da98e92073724f72a7e84ebacec065853e4929c7f4311709` | `d8fe69ce7d08aa3364700de67b1343f8042adc09209ffa080fccd55e0053cbdd` |

## AC-03 刹车速度与 256 实例静止

刹车断言比较绝对速度，先前的高速倒退反例会拒绝。按实际见证重算，刹车后 `1.4862344 m/s`，右转 `6.17334 m/s`，比值 `0.24075045`，低于 `0.4` 上限。实例 Oracle 新增每个速度分量绝对值小于 `0.01 m/s`，原高度、方差和 1 draw 条件继续执行。第 128 Tick 的 256 个实例共有 768 个速度分量，最大绝对值为 0。[实例和刹车断言](../../tools/verify_threejs_w2_2.py#L153)

## 发行身份与交付边界

重新计算播放器和窗口 SHA-256，与 PLAN-176 release lock 精确一致。修复版 W2-2 的 20 次原生调用总耗时 6.614166 秒。既有 W2-1 6.229 秒、Wave 1 188.541 秒和 Gallery 4.224 秒的结果继续适用。示例、引擎文件、旧验证器和 Gallery 输入相同，Gallery 维持 `12/22/6`，r187 全覆盖保持 `0 / 621`。本轮独立复核源码与实际 JSON/PNG，未改实施树或运行构建套件。T-08 合入阶段仍负责最新主线检查和主仓复跑。
