# Gallery G10b/G12a/G12b共同规划输入（2026-10-30）

本轮只规划，没有新素材/转换/实现/验收结果。

- 固定原件字节、声音/font许可、代码观察、资源/32credit/接受失败边界见[共同基线](../../../../../../auto-ui/docs/plans/attachments/012/planning/service-baseline.md)及[引擎设计](../../../../../../auto-ui/docs/design/autographics/m2-public-audio-and-hud.md)；两份都不是已发布新能力Spec。
- 本仓004 G10b硬等UI006，整个G10固定006并重验旧textures，005历史锁/原报告保持。
- 本仓005 G12a硬等UI012与本仓004落地，只登记audio入口与HUD pending；本仓006硬等UI013与005落地，将G12整项升013并重验audio。
- 这样每个example仍只有一个当前按项锁/完整单包，不新增子入口锁系统，不让旧引擎的receipt冒充新引擎已验。
- G10a原素材与脚本保持；新G10b保原character四clip/phase/yaw真实输入和新鲜GPU独立轮廓。G12必须真实Auto驱动可分辨PCM/本native stream和HUD字形，同candidate事件/文本/视觉一致，不用日志或Iced面板代替。
- 每项当前source/字体/PCM bank/GLB/PNG/closure与安全root-relative license_sources绑定；exact必需oracle集合/过期pin/空或partial/素材漂移不能Ready。单包A→B要实际Run/保存/关闭重开再Run及坏件修复，不只hash/inspect。
- 原始PCM/PNG/trace/探针输出本地plan-artifacts，attachments仅md摘要；产品小资源及完整许可放examples/assets，非证据目录。必要新AC正反例不抽掉，旧受影响约1/10可复现抽样，全AG另里程碑，OS抢焦点暂停。

预计inventory：当前11逻辑项19入口 → 004后11/20 → 005后12/21 → 006后12/22；最终发行/统一版本矩阵/完整游戏和全AG仍后继。所有实际文件、来源派生SHA、converter/codec/atlas与包大小在各自T-02/T-03/T-06实测，不预填未来runner或资源hash。
