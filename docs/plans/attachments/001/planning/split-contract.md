# auto-ui/002 → ag-examples/001 拆分契约（2026-10-29）

用户批准只拆责任归属，暂不实施。auto-ui/002 r4只做引擎；ag-examples/001 r1只做G11。两个Plan分别独立review/merge，唯一硬顺序为auto-ui/001实际交付→auto-ui/002实际交付→ag-examples/001实施。

## 固定观察

- 原混合稿：auto-ui提交`a9e8d7070ddefcf485bc6bbc664516a1c081dabe`内002 r3。
- 原稿Git文本LF规范化SHA-256：`0d0c3c9f57e7f833fdc34033e96aa4f14708ed089750308decd2abcae49b2570`。
- 本次逐字核对：002 §5.2/5.3/5.4几何/事件/事务/新局规则与原稿恒等；仅职责/验收归属/合入范围改变。
- ag-examples内容基线c36c412（8项14入口/两锁）；当前管理HEAD668f896。gallery.py支持按项锁，但VALID_APIS仅九个现有selector；verify_packages硬编码8项和双runner，G11需最小显式接线。
- auto-ui/001已有唯一ui-001工作树，002尚drafting；不接管001、不创建002或G11实现树，不把树存在当交付。

## 分母映射（不是删验收）

| 原002 r3责任 | 拆分后owner/关闭条件 |
|---|---|
| 有界几何/时序/一次事件/代次、新局与失败owner，V-01..04 | auto-ui/002 r4 V-01..04，原引擎规则保留 |
| T-05的fresh SDK消费/资源/current identity/fmt/引擎提交 | auto-ui/002 T-05、V-05、AC-01/05 |
| 两维最小样板证明引擎可用 | auto-ui/002 §5.5引擎夹具，不能用Gallery结果替代 |
| G11两维产品工程/说明/Auto业务与真实内容 | ag-examples/001 T-04、AC-03/04、V-02/03 |
| G11目录/按项锁/API选择/旧八项兼容/Ready源绑定 | ag-examples/001 T-03/05、AC-02/05、V-01/04 |
| G11两维单包/独立引擎/离线A→B/坏包拒绝与修复 | ag-examples/001 T-05、AC-05、V-05 |
| 原混合V-05 | 引擎消费→auto-ui/002 V-05；产品锁/旧项/包→ag-examples/001 V-01/04/05 |
| 原SD-03 Gallery知识 | ag-examples/001 SD-01；002 frontmatter/SD表删除该项 |
| 原T-09 ag-examples合入 | 从002当前任务表移交ag-examples/001 T-08；不标完成，旧任务ID留历史 |
| 双仓独立review/冻结门/知识归档/guard | 两份各自owner review/merge；002不写内容仓、不等G11；G11须读取002真实delivery |

## 无循环依赖与交付输入

- auto-ui/002不依赖G11目录Ready、ZIP或ag-examples验收，不能用“内容未完成”阻止引擎合入。
- ag-examples/001 T-01硬等002 merge完成、确切交付SHA及公开API/限额/SDK/两锁/identity/冷准备/runner来源收据；work完成/review pass/开发tip不算。
- G11实施冻结自己的runner/项目/资源/验收身份；不把上游测量exe hash、历史报告或夹具绿直接冒作新仓外结果。
- 上游不支持必需内容时反馈带反例回new，不在ag-examples修引擎或删分母。
- OS自动化暂停、原预算/有限支持集、真实Auto、无专用Rust业务、证据政策保持。

## 本轮状态

只修计划、编号簿记与引用；无源码/素材/运行探针/构建/OS/GPU/agent/发布。所有新T/AC/V均未执行。
