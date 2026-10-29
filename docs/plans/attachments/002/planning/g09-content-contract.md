# G09示例、素材与验收规划合同（PLAN-002 r1）

唯一当前执行合同见[Plan §5—8](../../../002-autographics-gallery-sprites-and-frame-animation.md)。本附件把示例/素材/入口说清，不表示文件已经制作，也不建立另一份任务清单。用户本轮只授权规划；新PNG/scene/Auto/runner/验收报告均未生成。

## 1. 实际输入与进入条件

- ag-examples基线 `15498109fcb917eaa129787ecf81fabda7251171`；001已经交付并归档，内容合入 `cb4e23cfb3840f2fa9e822b19cf474b7d8a309be`。9逻辑项/16入口；三旧锁（861/875/auto-ui002）不升级。
- 初读时auto-ui HEAD为207e4bf、004 reviewed；最终核对时已有实际delivery `e0fce13810f9e1af28182950d62cfce8722aa30a`，master 17ff639，归档收据记代码与reviewed 0e6e361逐字节等价、Spec/ledger v134已落地，清理另行收尾。公共知识已发布auto-lang docs/specs/auto-graphics/sprites-and-image-resources.md。内容锁必须绑定e0fce138实际交付或其明确等价已交付闭包，不绑定0e6e361 review候选；T-01核冻结门回执/SDK/两锁/consumer/runner，不从archived单独推断所有门，不等005/006。
- 现有gallery VALID_SCENES只有2/3/4，Asset只处理GLB，VALID_APIS未含sprites2d；scene5/PNG尺寸字段/绑定/帧校验与按项runner包路由都需要本计划工具接线。verify_packages旧source篡改逻辑写死2d/main.at或layout-a/main.at，不适合新atlas/character目录；T-04必须按本项metadata定位而非复制硬编码。
- 旧研究858原始素材清单当前可见路径缺失；本项选择自制图，因此不以该清单为前置，不使用当前上游/Kenney下载、不冒称正式M2角色图已制作。005恢复3D原件来源的责任不变。

## 2. 两个必需入口与可观察结果

| 子入口 | 内容/普通操作 | 真Auto输出与画面判据 | 参数对照 |
|---|---|---|---|
| g09/atlas | 单PNG三格，明显背景揭示透明；Run自动逐帧/左右镜像，Pause/Step可逐格看 | x/y/w/h+flip来自Auto，帧标记、左右红蓝、透明/半透明层序/nearest与裁剪ROI可判；UV变化不改变节点/碰撞矩形 | main-alt.at将帧保持8 ticks改为4（T-02可据固定dt等价冻结），相同采样tick内容不同 |
| g09/character | A/D或方向键移动，Space跳跃；一个角色/平地/墙/平台/跟随相机 | idle站立、run交替双姿态、rise跳姿、fall下落姿；运动方向flip/停止保留方向，触地切回idle/run；同输入几何轨迹不受图像影响 | 仅改变合法run换帧周期；不能倒置flip或空中用run冒充正常变体 |

每入口都带独立完整scene.agscene、main.at、main-alt.at、assets及公开启动说明。一个G09目录/一个按项锁/一个完整ZIP，两个入口均必需；旧9项不重做，完成后10项18入口，G10/G12仍pending。运行图形/Auto代码本轮不存在，不以预览/文字演示占完成分母。

## 3. 素材候选清单（未制作、无SHA）

| 素材ID/角色 | 计划格式/尺寸/帧 | 来源/许可与制作要求 | 使用/验收 |
|---|---|---|---|
| G09-A diagnostic-atlas | 非交错8bit RGBA PNG，96×32，3格32×32；非对称红蓝/各格标记/全透明和半透明像素 | 新自制；采用CC0-1.0并随文件附完整许可与作者/制作工具版本/导出参数；不抄无许可素材。保留小型矢量源或确定性绘制配方 | atlas使用；character仅需要时可复用，不复制为新身份；像素期望独立于shader实现 |
| G09-B character-sheet | 同域PNG，160×32，5格32×32：idle、run-A、run-B、jump、fall；透明背景 | 新自制简洁角色轮廓、五格有可辨识姿态；同样CC0/真实制作来源。不是Kenney转换，不声称正式游戏美术交付 | character使用；左右只翻UV。不能用五个纯色方块/数字代替角色四状态 |
| 本仓制作资料 | 拟`artwork/g09/`的源/配方/帧表/README，T-03创建 | 标明作者与来源、确定性生成/导出命令；若用第三方工具不把工具许可冒充图像许可 | 可重建PNG并核hash；制作说明和运行资源分别计字节 |

设计尺寸对应RGBA解码像素12288+20480=32768字节（不含引擎/文档/其他缓存），这是尺寸推导，**不是实际PNG、ZIP或实测显存大小**。运行必要图预计两个原始身份，素材总量目标<=1MiB；真实长度/SHA/色型/IHDR/帧表需T-03实际生成/验图后记录，不能写全零或虚构hash。超过目标或必须外源时回new明确来源/范围，而不是缩掉fall等验收。

最终素材清单每行至少：稳定素材ID、项目相对规范路径、作者/源版本、许可原文路径、制作源/命令/工具版本、原图或派生关系、raw SHA256/byte_length/width/height/color type、帧矩形/姿态含义、各入口用途；实际`licenses/<sha>.LICENSE`逐图对应。仅允许本Plan采用的自制CC0，若改用第三方必须另核明确可发行许可/固定来源，不能沿本表声称自制。

项目资源文件使用`assets/<实际sha>.png`；每入口拥有完整本地闭包，跨项目相同字节可以复制但不能缺任何入口闭包。两个本地引用/同一图身份与单包存储字节分别计量；Registry8身份/32MiB raw/64MiB CPU+GPU、磁盘共享预算等沿004实际交付，不给Gallery另抬限。

## 4. 已交付公共API与预算（消费时核验）

004已交付合同：`autographics.sprites2d/1` profile20/number109、CLI sprites2d、scene/5；sprite绑定在文档/编辑期，Auto只调用`ag_sprite_frame(id,x,y,w,h,flip)`、`ag_sprite_slot(token,...)`与`ag_sprite_bound(id)`。frame/slot每次1credit，w/h>=1、矩形在图内、flip仅0/1；身份有完整Run/slot/generation。本节以已发布Spec为知识依据；实际runner/consumer身份和整链预算仍由T-01/T-02核验。

角色现有样本G06用公开ag_action_pressed/held、ag_char_move/grounded。预计每移动callback：26 move + 2 held + 1 jump edge + 1 grounded + 1 sprite =31/32 credits；这是规划算式，T-02须真实Auto整链复算（初始化/绑定成本另核），不能加若干额外getter后仍引用31。atlas独立轻负载；槽/故障补充控制用有限可控源变体，不强加完整收集状态机到日常角色回调。

004源码character2d_v1.at::_ag_char_freeze在未绑定角色时设error25；sample/sprite_frames/main.at亦在app_start绑定角色/固体/相机。因此atlas场景也声明合法的静止角色叶/地面与固定跟随相机（图片展示叶可另设），保留组合profile的必要配置；不能只写ag_sprite_frame就声称公共路径成立。这是源码观察，T-02仍须在已交付consumer整链复核。

phase来自Auto fixed tick，flip变化不写碰撞shape，真实position/camera/sprite同次prepare/accept/publish。对照输入/tick/场景coords、PNG边缘采样、颜色空间/alpha合成及读回容差由T-02先冻结；独立CPU期望不能调用被测shader的UV或合成函数后自证。

## 5. 验收完整性与离线关闭

- 每入口sources继续只允许example-relative安全路径；根licenses逐文件绑定使用root-relative license_sources或等价受检manifest，不以../路径绕过原check_relative。新的validator与package必须校验实际许可字节/hash；缺失/漂移均使Ready失效。
- T-02先冻结Plan V-01..05/S-01..05的命名oracle集合与两入口映射；adapter输出必须集合完整且每项通过。仅非空oracles或passed=true不足以Ready。源码/PNG/scene/实际帧常量/alt/许可清单变化使旧acceptance失效。
- V-02/03真实Auto与GPU像素双证据，故意冻结帧、反翻向、去透明、空中错用run、替静态截图等代表负控必须被门检出；不是靠状态字符串/命令计数证明画面对。
- Pause/Step/Stop/新Run、候选prepare失败、实例代次/模板默认帧等按Plan V-04闭合；底层20轮owner可绑定004未变证据复用，不用内容仓私有修改引擎制造通过。
- 一项ZIP包含两个入口/所有运行素材/许可/按项锁/过滤目录/启动工具；Manifest实核每个file bytes，不能只确认zip成员存在。固定引擎独立带入，A→B隔离生产者路径，真实运行/保存/关闭/重开再运行两入口，再坏图/源/锁/缺许可→拒绝→还原→同入口恢复。inspect文档hash只是辅助。
- 正常launch只公共CLI；验证adapter单独位于checks/g09+verify_g09，需独立测试依赖可建在本地out，不成为用户运行包必需工具。若声明离线复验，也必须随验收包固定依赖/配置，不能依赖源码仓或网络。
- 新AC直接正反例不抽掉；共享工具旧case用固定seed约1/10受影响样本，G01..08/G11内容/锁/acceptance逐文件SHA保持。OS抢焦点自动化暂停，真实GPU单实例；根Cargo/AG全量均不跑。

## 6. 调查时SHA-256

本表只绑定规划观察，执行先核差异；不要求实现后继续等于旧工具hash。现有未修改引擎/锁/旧项与计划附件不混作测试结果。

| ag-examples相对路径 | SHA-256 |
|---|---|
| `tools/gallery.py` | `0a18bc1558014184ef95b5c07b632129018f9f06298895c13018fd29738579cc` |
| `tools/verify_packages.py` | `9bb60fad0dc184b889f6612dcbede1cfc166c713bddec24a886b014ebb5984b6` |
| `tools/verify_g11.py` | `0e2351c6ff88652aa0d0687fd64d91e40d673277b32a45f38f5210a994c360c3` |
| `tests/test_gallery.py` | `a658c93e4443180e12ef4fc674066f2871400ff3dac13a2500316b243206374d` |
| `checks/g11/gallery_runtime.rs` | `fae22bd4cdc2e3071e7c35004d75b4976b8a5bc158715be7b914993fecc9f90f` |
| `catalog/index.json` | `52113e30d407c6540a654937faae4c609b5c9a82dd0ab107062bbef32aa9ccd6` |
| `engine-lock.json` | `73e8d724be33047207585e8b09de0fb9526c68466d4d86024d0886416bf28754` |
| `engine-locks/plan875.json` | `3b667d525f9c723a82cb607c42916a4808c17d06cb3e5a223b3dc7887dd4e55f` |
| `engine-locks/auto-ui-002.json` | `99d92326a01594270d79b91da927df966bd67afa006a63cfc22dddf05c7591c6` |
| `examples/g06-character2d/layout-a/main.at` | `c2155ae3722c9d92ba5c2d8f78ee34a7dbb356cb9d012b291f6befb719df4d9b` |
| `docs/plans/archived/001-autographics-gallery-runtime-objects.md` | `394cb71bd91a0d92f1c9d284f512876b483cb86c762b91feeed5e50ad20cab10` |

004工作冻结合同（auto-ui docs/plans/attachments/004/work/sprite-resource-contract.md）调查SHA256：`fc3bd10178d527971c80a3db0d56e393ffb9c13089079ba909f019eda461b517`；T-01只接受实际delivery时的合同/identity/runner，不把此hash当交付包身份。

本轮新发布canonical图片/精灵Spec SHA256：`a3a6a108898682762d3f81fca04359780985186829fed084e8f9d1358e14fd5e`（auto-lang提交b4c371678d2117be493c5ceecbbe0e310e332db6）。本轮仅阅读，未修改上游实现/收据/Spec。
