# G10a执行合同（r1，T-02待实际可行性关闭）

输入：auto-ui正式delivery 351919c76b4ef1d940fc7b8120254e321c41cba2，独立consumer位于D:/autostack/plan-artifacts/ag-examples/plan-003/consumer/experimental。1456项identity与SDK681/两锁/479包29边保持。只读引擎，任何所需引擎变更回报上游。

公开路径：gallery launch g10/textures --engine <lock runner> → --open scene/6 --behavior main.at --behavior-api v1；编辑/Run沿Host Storage/SourceSnapshot Api::V1。scene仅GLB资产，closure images包含source uri、PNG SHA/length/dimensions。PNG属于模型依赖，非sprite。运行时只平移/显隐，UV配置固定GLB。

素材：三固定Kenney原件与共图保持原SHA/58860B；第四个自制GLB含多primitive，用非对称不透明8×8 PNG。多primitive分别演示baseline、90° KHR offset/scale、repeat/clamp、nearest/linear、双面和遮挡，单GLB避免原件union额度扩大。正常6身份，alt PNG后7身份；所有history/pending/current联合<=8/32MiB，CPU/GPU<=64MiB，目标运行资源<1MiB。

V-01/03：严格scene/closure/root/依赖PNG/尺寸/许可/来源/source及按项锁；完整必需oracle集合必须恰好相等、不重复。坏PNG/缺图/错边/路径逃逸/错锁/过期源/空报告须红，恢复原字节绿。

V-02：原件分别实际GPU可见并换图敏感；自制资产经Storage实际解码后按primitive正交64×64渲染，CPU根据制作配方独立计算UV/采样/sRGB×factor×lighting，多ROI tolerance<=2。少纹理/冻结UV/去KHR/错图反控须失败。Host真实Auto同tick main/alt位置和像素均不同；冻结Auto对照须可区分。

V-03/05：Host Pause/Step/Stop/新Run初态、失败候选保完整last-good和像素/恢复；同root不同PNG闭包与实际像素不同。底层20轮/owner等只复用交付005的未变输入证据，本项新内容全链必实测。

V-04：单ZIP完整manifest逐文件hash；隔离A→B各次载入真实Auto/Host/GPU、保存、关闭重开Run。引擎单独固定，本项接受harness不作用户运行必需。缺新runner非零、不依赖旧runner。新负控全部执行，旧共享工具定向约1/10样本；旧10项/四锁/acceptance字节不变。

阶段：11逻辑项/19入口仅inventory。G10a通过才Ready，G10b animation/facing pending、G12 pending、首12项未齐须保留至JSON/HTML。无OS抢焦点操作，本次无OS人工证据。

2026-10-30 T02已通过，最终实现52c6e84462bd2fcee4c5718b325fbb2b943d69d7。公开v1与scene6真实可组合；六mesh24ROI最大误差1，主计划T02..06收据完整关闭本合同work域。正常6raw62880B，alt后7raw63159B，实际union CPU1089221/GPU1094312B。独立review及merge门仍pending。
