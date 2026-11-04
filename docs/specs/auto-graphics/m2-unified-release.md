# AutoGraphics M2 统一发行候选（SD-01 候选）

status: candidate（沿仓库既定约定；canonical 落位由 PLAN-019 merge 阶段执行）

## 1. 候选身份

- 引擎：auto-ui `fc82061cd12a77b8422c4d4b47d5862ee9af7b37`（PLAN-040 r1 实际交付 commit，
  独立 fresh-context final pass 绑定同一 commit；17/17 历史锁 pin 均为其祖先）。
- 语言：auto-lang `2f558fc93f7a287307cab001d48f9fe4966f9eb9`（含 835816fa3/8717bd5d3）。
- SDK：`7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467` / 681 文件 / 17 本地包（sdk/frozen 快照冷物化）。
- 语言依赖：全部活锁 `generator.language_dependencies.auto-lang` 钉 `2f558fc9…`
  （T-07 修复 F1 后由 `verify_m2_release` gate 强制覆盖；021 冷冻锁的语言依赖保持
  023 时代值作 provenance，具名）。
- 工具链：rustc 1.98.0 (88d9e12ae 2026-08-18)，windows-x64。
- 重建身份（per-build hash variance 先例，实际使用值）：generator `2139ac15…`、
  runner `7896725d…`、resource_meta `f32a9b24…`。

## 2. 分母与证据

- Gallery 12 逻辑项 / 22 子入口 / 47 声明变体；两游戏（platformer-2d 九项、
  platformer-3d 八项）；全部活锁 + node-authoring REGISTRY + 工具内嵌 pin 钉候选。
- 活回执全部由 verifier 在候选上真跑重写；`verify_m2_release --controls` 77/77
  （锁→候选、registry==锁、活回执→候选、分母、provenance 保持）。
- 发行模式：(b) 固定源码闭包真离线重建（`--locked --offline`；B 侧=rustc 1.98.0
  + cargo registry 缓存；禁生产者面）。两游戏 B 侧冷建实测（125.6s/134.2s+115.7s）。

## 3. 具名未解决边界（不写成 ready 阻断项之外的隐藏债）

- OS 层 20/34 编辑阶段：具名 pending（焦点获取/物理滚轮/键post/text-focus隔离/
  双按钮跨捕获；owner=auto-ui/OS 政策，沿 009/040）。关闭=手工按原阶段绑定
  新工程/runner 取证或用户明确授权 OS 自动化。
- 历史 M1 tag 映射（11911a4a… vs peel 679681b…）：未核等价；不重打标签/不换 SHA。
- 034/035/039 final 为同实现会话复核（历史限制；040/016/017/018 已有独立 final 先例）。
- 旧 runner 498ce814 本机缺失（AG009 D-03）；021 launcher fefbd349 随 009 树清理移除。
- 批门 D-05：owner=regress（`.last-batch-regression.json`），本档不宣称其关闭。
- g05 包门内 021 锁保持冷冻（负控腿设计）；example 级历史回执（012/006/004 例锁）
  保持历史身份。

## 4. 非目标

不新增语言/引擎能力、不改玩法/预算、不跨端/ACE/AOT、不远端发布/打 tag。
本地候选目录与索引见 `tools/package_m2_release.py` 产物（manifest/index/RECIPES）。
