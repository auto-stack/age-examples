# G10a内容/素材/验收规划合同（ag-examples/003 r1）

当前执行合同见[003](../../../archived/003-autographics-gallery-textured-models.md) §5..8；本附件是来源与验证细化，不是第二份任务清单。本轮只规划/只读身份核验，没有复制/转换/生成资源，也没有新入口可运行。

## 1. 基线与前置

ag-examples HEAD6e49ab945301f1bf1e40eb0112c980afc101aeeb，10项18入口、四项锁；002内容/Spec已落地，主Plan T-10收尾记录仍待owner核。auto-ui/005在执行r3，T-03已闭合，当前还没有005 delivery SHA/runner/identity可冻结。本计划只能先备文档，实际work T-01须等005已审查合入及完整消费收据，不追ui-005开发tip。

与auto-ui/011预算研究无完成依赖；011固定旧004＋008，本项等005，两者不能互换runner或共用准备/target。G10b再等006，不能因G10a截图有动作就声称GLB节点动画已交付。

## 2. 固定素材

固定Git源kenneyNL/Starter-Kit-3D-Platformer，commit3fa8a04b1c01ab23db43123d4ce814a34c3fc7f0。005已恢复本地只读原件`D:/autostack/plan-artifacts/auto-ui/plan-005/kenney-source`，来源收据`auto-ui/docs/plans/attachments/005/work/fixed-source.md`，原始manifest由其owner保留。本轮重新读原件核hash，只核元数据/身份不作纹理支持验收。实施时复制到本Plan自己的素材准备目录，不改/链接005原件路径。

| 固定原件 | 原始字节 | SHA256 |
|---|---:|---|
| `models/platform.glb` | 13352 | `78c5ed4da30c5a97f0747a54248bc9de05ba1b3fb6b94be527dd48599f5ef44c` |
| `models/coin.glb` | 22124 | `a3fb8f779a6af1cd75e5a02da77a87546ca8a59f6fe52f79f25179c4a68fd0e5` |
| `models/flag.glb` | 13276 | `0ba84ff43f0fea0a9f0b080cfa1be54ebda36c8c35174d1ac2553ae6da9f65ae` |
| `models/Textures/colormap.png` | 10108 | `106cf02e0d6dccded6d9f90c2ae6a51eb94c6301645fea159e834c44ed4708a3` |
| `README.md` | 1688 | `d8f51d172d58e62d289105a5a1561e02e54cccc4c6d1215472169bc50ff2f91f` |
| `LICENSE.md` | 1062 | `f755bf8f21002f8d5baedaf75564141d363971f3f7bc8c4062956b0b15a6f04f` |

前三GLB＋色图原始运行并集58860字节，含两份源说明为61610字节；这不是最终ZIP/下载/显存值。README图像/模型/音效CC0与代码LICENSE MIT不同，逐asset许可/源commit/blob/SHA/依赖必须分列。character原件有static/idle/walk/jump/no skin，留G10b，不在G10a载入或删clip转静态顶替。

| 新自制候选（未生成/无SHA） | 用途/限制 | 来源/封装 |
|---|---|---|
| uv-material-probe.glb | 有界UV0三角形、多材质/primitive比较基准与KHR offset/rotation/scale/正背面/遮挡；不含skin/动画 | 自制CC0，小型可复现制作源/配方，原始root字节/SHA随成品记录 |
| asymmetric-checker.png | 非对称色块与标记，不透明alpha255，8bit/非交错、小尺寸（建议64×64） | 自制CC0，PNG/制作源/许可/尺寸/hash随Git |
| checker-alt.png（仅需要时） | 同root不同图closure敏感性与坏图/恢复对照，不能增加新材质通道 | 与基础图同域、可判别不同色/标记，仍算union预算 |

正常六个原始身份（platform/coin/flag/colormap/自制GLB/checker），保留合法alt图时最多七个；history/pending/current/不同closure所有原始内容仍去重合计≤8，不是每closure另给8。每GLB≤8MiB、单JSON≤1MiB、图片/几何/UV/节点/材质/CPU+GPU沿005交付，disk共享8文件/32MiB；目标运行资源总量≤1MiB。T-02/03按真实文件和包布局测量，不用计划数字作性能/内存通过证据。

## 3. 单入口、阶段与公开运行

新目录`examples/g10-textured-models/`，仅本期必需`g10/textures`。公共CLI以005实际交付为准，候选使用已有v1平移/显隐小Auto main/alt，展示资源状态或参数变化；UV变换写在GLB材质，不能伪造运行UV writer。两者都在真实Auto执行，Rust adapter只投递/观察。固定相机采用既有编辑/静态取景，不能把它写成新的3D游戏相机/角色能力。

当前inventory完成后11逻辑项19已登记必需入口；标题/notes/static JSON/HTML必须写G10a textures ready与G10b animation/facing pending，不能把当前唯一子入口Ready推成C10整体完成。优先在已支持title/subentry.notes/platform_note保留阶段说明，导出若不带notes应T-04补接线；不添加缺scene的假blocked动画入口，不擅自扩大global schema。

G10b真实项目与计划待006交付后另建，G12与首12项全体仍pending。G10a的单项ZIP只能宣称纹理/UV部分齐全，不伪称完整G10离线产品已齐。

## 4. 接缝与必需反例

- 005候选scene6/closure/root与child身份表示必须等实际delivery再冻结。完整PNG依赖属于model，不适用G09“PNG必须sprite绑定/帧表”的专用校验；新分支不能放宽旧schema或旧G09边界。
- 正常运行公开CLI，按项锁005真实SHA/runner/SDK/两锁/current identity；validation/launch/package/checker同一锁。source binding涵盖Auto/scene/原GLB/PNG/依赖清单及安全root-relative license_sources字节；根SHA相同而外图不同必须是不同closure/cache绑定。
- 图像准入支持域沿005 r3（opaque/UV0/baseColorTexture/KHR、单双面、未使用TANGENT先检；minFilter含mip语义明确归一基础采样/LOD0），不主张完整PBR或mipmap。三固定原件证明原件消费，自制非均匀图证明UV变换/采样/背面/深度，不能只用colormap截图过门。
- T-02冻结必需oracle集合/坐标tick/颜色空间/像素ROI与容差：缺纹理/去UV变换/错图/冻结Auto等负控必红还原绿；empty/duplicate/missing cases、错runner、partial、过期源不Ready。坏输入失败保完整last-good，Stop/修复重开恢复。
- 一个G10a ZIP、一个textures入口与完整模型/图片closure/许可/锁/过滤catalog，独立引擎另带。隔离A→B两地均真实Auto/GPU＋保存关闭重开再Run，不把inspect/hash当整链；manifest逐文件byte hash校验，坏PNG/许可/边/源/锁→拒绝→精确恢复同入口可用。
- --only g10须显式G10a runner/consumer且无需旧四个runner；缺G10a runner非零不能跳过。验收harness可单独固定带入，用户正常运行不要求编译checks；旧10项项目/四锁/acceptance保持原字节。

## 5. 调查指纹（非实现证据）

| 仓/相对路径 | SHA256 |
|---|---|
| `ag-examples/tools/gallery.py` | `3cb7838b2fbc078cd0cc1fb27f76e9364d2580793f0a9e80ab0b8c5b95c7bdb5` |
| `ag-examples/tools/verify_packages.py` | `764cf6dfcf6638f56cbb3e1a0a23701d2a98a6bce6c762b5c24e075a42362751` |
| `ag-examples/tools/verify_g09.py` | `4fef6b9bed62da82da47a837dcc12ea62108e911d214374060fce87554029c47` |
| `ag-examples/tests/test_gallery.py` | `11e622ac5f6f863cf2c47dda06f3b0b324b1559ab2eb54e745de0e820fab60da` |
| `ag-examples/checks/g09/gallery_runtime.rs` | `9d7ce60243e3b373f689c458a1f08bd0c5229b5ba55aaf76f908a2e89a3bd7a8` |
| `ag-examples/catalog/index.json` | `4919b2480875fd51f105981d30323a0045bae140b2ba3f3faea120e43e1a1678` |
| `ag-examples/engine-locks/auto-ui-004.json` | `f8b3bf2047bc0e7d515075cbb27d12d302436dbb938a747879b8fd44e48d5038` |
| `auto-ui/docs/plans/005-autographics-textured-models-and-uv.md` | `7cb554b0cea3e5d79106b99b9453433ef3245446d7e18fd3cb36a28db2ef69ee` |
| `auto-ui/docs/plans/attachments/005/work/textured-model-contract.md` | `c7305e88855688c9b272a23f1d6b2e0be6b97febd075222acccb7822587f15b2` |
| `auto-ui/docs/plans/attachments/005/work/fixed-source.md` | `7705fff6a3cd9e5ee4d67ffb04fa1ead7207952502e7b8399bef015912061e5d` |
