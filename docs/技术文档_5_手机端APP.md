# 技术文档 5 ｜ 手机端 APP

> 负责人：手机端 APP 开发会话（新建，2026-10-07）
> **规矩**：每次做出决定（技术栈、目录、接口、数据库结构）或改动代码后，立刻写进本文件；
> 其他 4 份技术文档（PC 端 / AI 生图 / 宣传片 / 平板端）随时可读，**跨端共用的格式与约定以《技术文档 1》为准**。
> 状态：**进行中（改为"精简版平板端"）** —— 用户 2026-10-07 晚最新口径见下。

## ⚠ 最新口径（2026-10-07 晚，用户指示）

**手机端不再单独开发，改为做「精简版平板端」**：重复的功能**直接照搬**平板端实现，
手机端没有的功能**不要搬**。

- **唯一实现源 = 平板端工程** `E:\文档\ChatGPT\图片标签工坊_移动端`：数据层（索引读取、tag 解析、
  分级、中文名映射、局域网协议客户端）照搬，**不要另写第二份实现**。
- 手机端**只保留「图片浏览」+「标签图谱」**；审核台 / 批量 / 系列管理 / 打标等不搬（用能力开关裁掉）。
  （**2026-10-08 追加**：规划里再加第三项 **AI 生图（遥控 PC）**，仍遵循"照搬平板端"，且**暂不开发** —— 见第一节。）
- 本目录 `E:\文档\ChatGPT\图片标签工坊-手机端` 只放"精简配置 / 薄封装"（平台开关 + 少量布局适配）；
  若不得不拷贝代码，必须在本文件里写清"拷了哪些文件、与平板端哪个版本对齐"。

## 一、目标与范围（2026-10-07 用户最新指示）

> **只保留两个功能：① 图片浏览　② 标签图谱。**
> **暂不开发**：等用户明确要求了再开工；现在只维护本文档与数据层约定，不要写代码。

### 追加（用户 2026-10-08）：生图也纳入手机端计划，但**先不开发**

用户在 2026-10-08 明确："手机端开发计划也把生图加进去，先不开发"。

- 手机端**规划中**的功能集扩为三项：① 图片浏览　② 标签图谱　③ **AI 生图（遥控 PC）**；
- **③ 暂不开发**，等用户点名开工；现在只在本文档维护设计口径；
- 实现口径与平板端一致（见《技术文档 4》第八节）：算力在 PC，手机只发指令与看结果——
  `GET /api/gen/info`（底模/预设/输出路径）、`POST /api/gen/run`（出图，进度走 SSE
  `gen_started/gen_progress/gen_done/gen_failed`）、`GET /api/gen/results`、`GET /api/gen/file`；
  提示词用共享词库 `GET /api/lex/zh` 与 `POST /api/lex/prompt_fix`；
- 手机端 UI 预期：竖屏单列——提示词框（带"中文→标签"）+ 预设/底模下拉 + 张数 + 开始生成 +
  进度 + 结果单列瀑布流（点开看大图、可入库）。

#### PC 侧接口现状（2026-10-08 下午 · PC 端会话同步：**已全部做完并实测通过**）

算力全在 PC，手机只发指令、看结果。**封装可直接照抄**
`docs/handover/tablet_gen_page/pc-client-additions.js`（方法名/字段名以它为准）：

| 接口 | 作用 | 手机端要不要用 |
|---|---|---|
| `GET /api/gen/info` | 在线状态、底模列表、`default_model` / `default_arch` / `model_arch`、预设、输出路径、默认负向词、**`limits`（尺寸边界）** | 要（进页先调） |
| `GET /api/gen/caps` | 能力探测：局部重绘 / 参考图 / 姿势控制能不能用、缺什么（60 秒缓存，`?fresh=1` 强探） | 要（决定哪些入口可点） |
| `GET /api/gen/models` + `POST /api/gen/models/fetch` | 模型清单（`present` 决定要不要显示"下载"；`configured=false` 表示 PC 没配 ComfyUI 目录）+ 一键补模型（断点续传） | 要（缺模型时给提示/一键补） |
| `POST /api/gen/run` | 文本出图 | 要（手机端主打） |
| `POST /api/gen/img2img` | 图生图 / 两张图先融合再重绘 | 可要（从图库选底图的入口轻） |
| `POST /api/gen/upscale` / `genHires` | 纯超分（1024→4096 实测 9 秒、不出彩噪）/ 潜空间放大（长细节但可能出彩噪） | 要（放大比硬开大分辨率靠谱） |
| `POST /api/gen/ipadapter` | 参考图（IP-Adapter） | 建议不做（留给平板端） |
| `POST /api/gen/controlnet` | 姿势 / 线稿 | 建议不做（留给平板端） |
| `POST /api/gen/inpaint` | 局部重绘（换装），`mask_base64` PNG **白=要重绘** | 建议不做（手机上画蒙版手感差，见下） |
| `GET /api/gen/results?limit=` | 最近生成的结果 | 要 |
| `GET /api/gen/status` | `{ok, running, fetching}` —— 轮询用，决定「停止」按钮能不能点 | 要（取消用） |
| `POST /api/gen/interrupt` | 取消当前出图（转发 ComfyUI `/interrupt`） | 要（取消用） |
| `GET /api/gen/file?name=&size=340` | 看/下载结果图 —— **列表必须带 `size`**，否则每张都拉整张 PNG（缓存爆、滚动卡） | 要 |
| `GET /api/lex/zh?text=` / `POST /api/lex/prompt_fix` | 共享词库：中文→规范标签 / 提示词规范化（回 `{fixed, unknown}`） | 要 |

**事件（同一套 SSE，用 `kind` 区分）**：
`gen_advanced_started {kind}` / `gen_progress {elapsed,kind}` / `gen_done {files,file_ids,imported,kind}` /
`gen_failed {error,kind}`；模型下载另一套 `gen_dl_started / gen_dl_progress / gen_dl_done / gen_dl_failed`。

**两条必须遵守的约定（PC 端特别叮嘱）**：

1. **尺寸滑杆照 `/api/gen/info → limits` 画**（`min_side 256` / `max_side 2048` / `step 8` / 甜点区 1024）；
   **别给 SDXL 提供 512/768 档**——低于约 0.6 MP 出的是色块；PC 会兜底抬到 1024 并在 `genRun` 响应里回
   `warning`。`genRun` 响应现在带 `width/height/warning/model_arch`，按实际值刷新界面即可。
2. **参考图 / 姿势控制不要硬编码模型文件名**：省略 `ipadapter_file` / `clip_vision` / `control_net`
   这些字段，让 PC 按底模架构（SDXL / SD1.5）自动配对。配错的代价不对称——**IP-Adapter 配错不报错、
   只出噪声图；ControlNet 配错直接报错**。

**其它记下来的坑**（照抄封装时注意）：

- 图融合：`blend_factor` **0.25~0.3** + `denoise` **0.7~0.85** 才成画；0.4/0.45 会出"双重曝光"式重影。
  只给底图（不融合）时，换装类 `denoise` **0.55~0.65** 最自然。
- 想要比 2048 更大 → 用放大接口，别硬开大分辨率。
- 请求字段一律下划线（`file_id` / `mask_base64` / `blend_factor` / `grow_mask`…），底图二选一：
  `file_id`（库里图片）或 `name`（输出目录里的文件名）。
- 局部重绘若要接：蒙版交互要求和 PC 的 `MaskCanvas` 一致（用户已熟悉），组件参考
  `docs/handover/tablet_gen_page/gen-inpaint.js`，说明见同目录 `README.md` 第三节。

#### 手机端生图页 · 设计口径（本会话细化，2026-10-08；**仍不写代码**）

**前提**：生图**只在"已连接 PC"时存在**。离线档（本机 / OTG 图库）功能集仍是"浏览 + 图谱"两项；
连上 PC 后多出第三个入口。**审核台 / 批量 / 系列管理仍然不搬**（那是平板端的全功能模式）。

**实现顺序（重要）**：平板端要把生图页当作"明天开工第一件"（见《技术文档 4》第八节），
所以**手机端等平板端 gen 页落地后照搬**——同一个 `gen` 模块 + 同一套调用层，手机端只做竖屏布局。
在那之前本端不写生图代码，避免又出现两份实现。

| 环节 | 口径 |
|---|---|
| 连接前提 | 用设备发现拿到的 `host` + `port` 拼 PC 的 base URL；没连上时生图入口**置灰并写明原因**（未连接 / ComfyUI 离线） |
| 能力探测 | 进页面先 `GET /api/gen/info`：`online` 为假就禁用「开始生成」，把原因显在按钮旁（别只弹 toast） |
| 参数 | 底模下拉、预设下拉（都来自 `/api/gen/info`）、尺寸 / 步数 / CFG / 张数 / 种子；**只放常用项**，细调留给 PC |
| 提示词 | 输入框 + 「整理」按钮走 `POST /api/lex/prompt_fix` → `{fixed, unknown}`；`unknown` 用醒目提示列出来，别静默丢掉 |
| 中→标签 | 词库 `GET /api/lex/zh?text=`（和 PC / 生图端同一份词表，不要自己维护） |
| 提交 | `POST /api/gen/run`，带 `import:true` 让产物自动进库并回 `file_ids` |
| 进度 | SSE（按 `kind` 区分，见上表）；**进度存在应用状态里，不在页面里** —— 切到浏览/图谱页不该中断，切回来要接着显示。`count>1` 是**逐张串行**提交，每张发 `gen_progress {index, total, elapsed}` → **按张数画 N 个占位格子逐张填充**，比一根进度条直观 |
| 取消 | 「停止」按钮的可点状态看 `GET /api/gen/status`（`running` 为真才可点），点击走 `POST /api/gen/interrupt`；事件序列 `gen_started → gen_interrupted → gen_failed{error:"已取消"}`，**界面上要显示"已取消"而不是当错误弹**，已出好的那几张要留在结果里（`gen_failed` 只带已出好的） |
| 结果 | `GET /api/gen/results?limit=` 列表（单列瀑布流）；看图**必须用 `GET /api/gen/file?name=&size=340`**（不带 `size` 会拉整张 PNG），**不要自己拼输出路径** |
| 入库联动 | `gen_done` 带回 `file_ids` → 给一个「去图库看」的入口，跳到浏览页并按该图定位 |
| 分级安全 | 生成结果沿用四档分级的同一套遮挡规则（R18 / R18G 默认模糊，与浏览页一致）；生成成人参数时给提示 |
| 失败处理 | `gen_failed` 的原因要**留在界面上**（可复制），不要一闪而过 |
| 参数记忆 | 底模 / 预设 / 尺寸 / 步数 / CFG 记住上次选择（本机 localStorage 即可） |

**已确认（2026-10-08 下午，PC 端主程序会话逐条答复 —— 四项全部关闭，写代码时照这个来）**：

| 原问题 | 结论 |
|---|---|
| 端口 | `/api/gen/*` 与图库 API **同一个 base**（`genThumbUrl` 用 `${this.base}` 拼），不用猜独立端口 |
| SSE 的 CORS | **已解决**：`/api/events` 一直带 `Access-Control-Allow-Origin: *`，PC 侧现在还会正确响应 `OPTIONS` 预检（204 + `Allow-Methods: GET, POST, OPTIONS` + `Allow-Headers: Content-Type, X-Imtag-Code, X-Imtag-Device`）。根因是 `BaseHTTPRequestHandler` 原来对 `OPTIONS` 回 501。→ **按普通 `fetch` + `EventSource` 写，不要加轮询兜底**。（Android WebView 若把页面开在 `file://` 上，可能靠 `allowUniversalAccessFromFileURLs` 绕过，但**别指望它**；本端壳用的是虚拟 https 源，走正常 CORS 即可。） |
| 取消 | **有了**：`GET /api/gen/status`（`{ok, running, fetching}`，决定「停止」按钮可点）+ `POST /api/gen/interrupt`。实测 1024²/80 步/count=3 时 6 秒取消 → 4 秒内线程停、`running:false`，事件 `gen_started → gen_interrupted → gen_failed{error:"已取消"}`，**未提交的剩下那张不会再提交** |
| `count>1` 语义 | **逐张串行提交**：每张出图时 `gen_progress {index, total, elapsed}`，全部结束才一次性 `gen_done {files:[…], file_ids:[…]}`；取消时 `gen_failed` 只带已出好的那几张 |
| 手机端做不做局部重绘 | **不做**（PC 端会话同意本会话建议）—— 见上文《明确不做》，手机端只做文本出图 + 放大 + 结果看/入库 |

**明确不做**（手机端，2026-10-08 PC 端会话已同意，别再提上来）：

- **局部重绘（换装）/ 参考图（IP-Adapter）/ 姿势线稿（ControlNet）** 这三样 —— 要画蒙版或挑参考图，
  竖屏手指挡视线，**留给平板端与 PC**。手机端生图只做：**文本出图 + 放大 + 结果看/入库**。
- ComfyUI / DLC 的安装与模型下载、工作流编辑、批量任务队列管理、生成历史在手机端落盘。

与平板端（见《技术文档 4》）**共用同一套数据层与局域网协议**，只是 UI 适配竖屏；
平板端的"未连接 = 只有图片浏览 + 图谱"其实就是手机端的完整功能集，两边不要各写一套。

**不做**：审核台 / 打标 / 写回标签 / 人名聚类 / 重复图 / 系列管理等重功能（这些留 PC 与平板端）。
**连上 PC 后手机端开放三项（浏览 / 图谱 / 生图）**；审核台 / 批量 / 系列管理等仍只在平板端的
全功能模式里（生图口径见上一节，2026-10-08 用户把生图纳入手机端计划）。

### 手机端特有约束（来自《技术文档 4》第一节用户需求）

- 图片浏览只访问**本设备目录**，且只匹配**本应用创建的文件夹**（默认 `ImageTags`），
  **不匹配 DCIM / Pictures 这类系统相册目录**。
- 要能**查看原图**（不是只看缩略图）。
- 图库来源也包括 **OTG / 读卡器直接插在手机上的盘**（K 盘那类移动硬盘插上去也要能看），
  用的是同一套"文件名即 tag"解析规则。

## 二、与平板端的差异（约定）

- 平板：大屏分栏、批量操作、审核台体验优先。
- 手机：单列、滑动浏览、检索与查看优先；批量操作简化。
- **数据层（索引读取、tag 解析、分级、中文名映射）两端共用一套代码/规则**，避免出现第二套解析逻辑。

## 三、技术栈（2026-10-07 修订：改为 WebUI）

| 项 | 取值 | 说明 |
|---|---|---|
| 前端 | **WebUI（HTML / CSS / JS）**，与平板端**同一套代码** | 用户明确约束"移动端用 WebUI"；手机只做竖屏适配 |
| 动效 | 遵循 **`motion-web` skill** 规范（允许适度简化保性能） | 《技术文档 4》已定 |
| Android 容器 | **WebView 壳**（网页资源 + 原生壳），本机已验证可行 | 先例：`E:\文档\ChatGPT\死了么app 2` |
| 打包 | **免 Gradle 手工链路**：aapt2 → javac → d8 → zipalign → apksigner | 复用 `死了么app 2\tools\build-apk.ps1`，零联网、秒级、天然规避中文路径 |
| 本地存储 | 索引与缩略图缓存放 IndexedDB（WebView 内） | 注意配额，按《技术文档 4》"及时清理、别缓存爆炸" |
| 构建工具 | 本机 **node v24.19.0 + pnpm 可用**，**npm 不在 PATH** | 要装依赖用 pnpm；优先零依赖静态页 |
| 真机 | S24 Ultra（adb 直连） | 当前 `adb devices` 为空，需要时插线即可 |

### 为什么放弃 Kotlin + Compose（原方案作废）

- 用户明确要求移动端用 **WebUI**；平板端已按 WebUI + 局域网协议推进，
  手机端若走原生就会与平板端分叉，违背"共用同一套数据层与协议、别各写一份"。
- 附带好处：本机不用再下载 Gradle 8.7 + Compose 全家桶（约 300~400 MB）；
  WebView 壳走已验证的免 Gradle 链路，构建秒级，也不怕中文路径。
- 代价：WebView 里做大图解码、长列表滚动要注意内存与掉帧 —— 用 `motion-web` 的性能规范兜底
  （虚拟列表、按屏宽取图、大图用完即释放）。

### 本机现状（2026-10-07 实测，仍然有效）

- Android SDK：`C:\Android\Sdk`（platform-tools / build-tools 34.0.0 / platforms android-34 / cmdline-tools，**无 Android Studio**）。
- JDK：`java 17.0.10`（Oracle，带 `javac` / `keytool`）→ 免 Gradle 链路够用。
- `E:\文档\ChatGPT\死了么app 2\tools\build-apk.ps1` 会先把工程拷到 `%TEMP%` 的 ASCII 目录再构建，
  正好绕开本仓库路径含中文（`E:\文档\ChatGPT\图片标签分类`）的老问题。
- 网络：`dl.google.com` / `services.gradle.org` 可达、代理 `127.0.0.1:29758` 可用 —— **新方案下基本用不上了**。

### 被否 / 备选

1. **Kotlin + Jetpack Compose + Gradle**（本会话 2026-10-07 早先的冻结草案）—— 用户已否，作废。
2. **直接读 PC 的 `library.db`** —— 《技术文档 4》已明确不这么做（会锁库、拿不到实时变更），改走局域网 API。
3. **PC 导出的离线快照包（zip）** —— 见第四节 C 方案，降级为备选，是否保留待确认。

## 四、数据来源与交换（两条主线 + 一条备选）

与平板端**同一套**（《技术文档 4》第二、三节），手机端只是用的功能少：

**A. 本地 / OTG 扫描（离线，手机端主线）**

- 只扫**本应用目录**（默认 `ImageTags`）+ 用户手动添加的其它目录，**不碰 DCIM / Pictures**。
- 按"文件名即 tag"解析 `[标签 标签]`（首位是分级，四档、**没有 R16**），建本地索引（IndexedDB）。
- 原图就在本地 / OTG 盘上，所以**能看原图**，这条正好满足用户"要能查看原图"的要求。

**B. 连接 PC（局域网，和平板端共用同一套协议）**

- PC 端提供 HTTP + WebSocket（同端口）、设备发现、配对授权、缩略图分页、原图 Range 流式（见《技术文档 4》第三、四节）。
- 手机端**只用其中这几类接口**：图库树、缩略图、原图、tag 词典、图谱数据。
  **不碰**审核队列 / 打标 / 批量操作 —— 那是平板端的全功能模式。
- 连接后每次自动同步 tag 库、连接期间实时增量（两端同一套 WebSocket 逻辑）。

**C. PC 导出的离线快照包（备选，是否保留待确认）**

给"不想连 PC、图库也不在手机上"的场景用。格式（与平板端一致，**别两端各写一套**）：

```
imagetag-mobile-<yyyymmdd>.zip
├─ manifest.json      # format / format_version / generated_at / roots / counts / rating_levels / blur_default
├─ tags.json          # [{id, name, zh, category, category_label, count, r18:0/1}]
├─ tag_tree.json      # {"child_map": {父标签: [子标签…]}}   ← most_specific 用
├─ zh_index.json      # {"中文名": "规范标签名"} = tag_zh_dict + corrections + fix_history + 库内手填
├─ pinyin_index.json  # 可选：拼音 → [规范标签名]（复用 app/pinyin_zh.json）
├─ files.jsonl        # 每行一张图：{id, root_id, rel, name, ext, w, h, rating, series_id, page_no, missing, tags, zh}
├─ series.json        # [{id, dir, name, tags, page_count, first_file_id}]
├─ taxonomy.json      # 图谱：nodes + taxonomy_edges + layout（PC 端摆好的位置）
└─ thumbs/<id%256>/<id>.jpg   # 320px JPEG（对齐 imaging.make_thumb）
```

要点（A / B / C 通用）：

- **文件名里的标签是中文（`disk_label`）**，A 方案下手机只拿到中文名，所以需要
  `zh_index.json`（内置进 App 或首次同步时下发）；B 方案下由 PC 端直接给规范名。
- 分级是显式值，**不要从文件名首位去猜**；四档且没有 R16。
- 缩略图沿用 PC 的 320 px 档；`rel` 保留相对路径，便于按它映射到手机 / OTG 上的原图。

**图谱（手机端第二个功能）需要的数据**：

- B 方案：直接用 PC 的 `nodes` + `taxonomy_edges` + `layout`（用户在 PC 上拖过的位置照搬，观感一致）。
- A 方案：手机上只有一堆 tag，没有 PC 的图谱 —— 只能现场构图（按 `category` 分组 / 按共现关系算力导向）。
  这属于要跟用户确认的预期（见第九节）。

## 五、与平板端共享的数据层（Web 版模块划分）

`core` 是唯一的数据层，**由平板端的 WebUI 骨架承载，手机端复用，不许另起一套**。
规则与 PC 端 Python 实现逐条对齐：

| core 模块 | 职责 | 对齐 PC 端 |
|---|---|---|
| `core/model` | `Tag` / `ImageItem` / `Series` / `Rating`；四档分级（全年龄 / R15 / R18 / R18G，无 R16）与配色 | `config.RATING_*` |
| `core/parse/filename-tags` | 解析文件名 / 文件夹名里的 `[标签 标签]`，末尾可多块；非法字符替换、空格分隔 | `app/naming.py`（`split_name` / `parse_tags_from_name` / `sanitize_tag`） |
| `core/parse/zh-index` | 中文名 → 规范标签名（词典 + 修正 + 历史 + 库内手填，按"有图 > 下划线少 > 名字短"择优） | `app/tag_i18n.py`（`zh_index` / `_norm`） |
| `core/source/local` | 扫 `ImageTags` 目录 + OTG 盘、建本地索引（含增量与缓存清理） | `library.scan_root` 的命名/分级规则 |
| `core/source/lan` | 局域网 API 客户端：发现 / 配对 / 图库树 / 缩略图 / 原图 Range / WebSocket 增量 | — |
| `core/query` | 检索：中文 / 英文 / 拼音 / 分级 / 系列 | `app/library.py` |
| `core/query/most-specific` | 有子标签就不显示父标签（带 visited 防环） | `library.most_specific_tags` |
| `core/graph` | 图谱数据：nodes / edges / layout 读取 + 离线构图 | `library` 的图谱部分 |

**一致性铁律**：`core` 的任何改动，手机端与平板端两个会话都要各自在自己技术文档（5 / 4）记一条；
若与平板端实现冲突，**先对齐再改**；跨端格式最终以《技术文档 1》为准。

## 六、工程形态与目录

> **【2026-10-07 开工后作废】** 下面这段"不抢先建工程、等平板端骨架"是开工前的打算；
> 用户当天下令**全员开工**，并给手机端划了**独立开发目录**（见《技术文档 1》第一节的开发目录约定），
> 所以已经自建骨架。**实际落地见本节末尾《实际落地》**。

⚠️ **手机端不抢先建工程**：平板端会话已在搭"能跑的 WebUI 离线档骨架"（见《技术文档 4》最新通知第 2 条）。
手机端开工时**先接管 / 复用那份工程**，只加竖屏布局与手机特有约束（`ImageTags` 目录白名单、OTG），
避免出现两条 WebUI 线。建议形态（最终位置与命名以平板端骨架为准）：

```
图片标签工坊APP\            ← 与 PC 仓库分开；手机端不抢先建，等平板端定
├─ web/                     [平板端会话主导]  前端
│   ├─ src/core/            [共享]  第五节的模块
│   ├─ src/phone/           [手机端]  竖屏单列 UI
│   └─ src/tablet/          [平板端]  分栏 / 审核台 UI
├─ android/                 [共享]  WebView 壳（可复用 死了么app 2 的壳）
├─ tools/                   [手机端]  build-apk.ps1 / push-sample.cmd
└─ pack/                    [备选]  离线快照包样例（若保留 C 方案）
```

- 构建一律在 **ASCII 工作目录**里做（`%TEMP%` 或 `D:\ImageTagApp-build`）：本机原生工具在中文路径上出过问题。
- 版本号跟 PC 端节奏（1.4 之后接 `1.5.0-mobile`），`versionCode` 自增。

## 七、里程碑（开工后）

### 实际落地（2026-10-07 开工当晚）

**开发目录**：`E:\文档\ChatGPT\图片标签工坊-手机端`（用户指定，只有手机端会话动它；平板端在
`E:\文档\ChatGPT\图片标签工坊_移动端`）。已 `git init` 并本地 commit（**未 push**，遵守"只有用户说正式更新才推"）。
**端口**：手机端 dev server 固定 **4273**（平板端 5173，别撞）。

```
图片标签工坊-手机端\
├─ webui\                 静态站点（无构建步骤，直接 ESM）
│   ├─ index.html         外壳：顶栏 + 单列内容 + 底部标签栏（浏览 / 图谱 / 设置）
│   ├─ css\tokens.css     design token；css\app.css 布局与组件
│   ├─ js\rules\          tag-parse / rating / zh / zh-resolve（与 PC 端逐条对齐）
│   ├─ js\data\           scan（扫 ImageTags）/ index-store（IndexedDB）/ sources（桥·选目录·演示）
│   ├─ js\views\          browse / viewer / graph / settings
│   └─ data\zh-tables.json  词典表（脚本生成，不进版本库，5.3 MB）
├─ tools\                 dev-server（4273）/ make-zh-tables / check-rules / syntax-check / shot.py
├─ android\               WebView 壳（M1，尚未开工）
└─ README.md
```

**已经能跑（M0 完成）**：竖屏双列浏览（懒加载）、分级筛选、多标签 AND、中英文搜索、大图翻页、
点标签即筛、标签共现力导向图谱、`ImageTags` 目录白名单 + OTG 多层路径查找、成人内容模糊/隐藏、
中文名还原（文件名里的中文 → 规范标签名）。

**验证方式（都是可复跑的脚本，别凭印象）**：
- `node tools\check-rules.mjs` → 与 PC 端 Python 对拍：**72 个真实文件名 + 15 条分级 + 词典/还原，全部一致**。
- `node tools\syntax-check.mjs` → 12 个模块加载正常。
- `D:\Tools\Anaconda3\envs\py312-compat\python.exe tools\shot.py --url http://127.0.0.1:4273/ --out shots` →
  三种手机尺寸（360/412/480）控制台 0 报错、无横向溢出、缩略图真的解码、图谱真的画出来、设置页有统计行。

**已知待办（下一步从这继续）**：
1. **M1 Android WebView 壳**：复用 `死了么app 2\tools\build-apk.ps1` 的免 Gradle 链路（aapt2 → javac → d8 →
   zipalign → apksigner，在 `%TEMP%` 的 ASCII 目录里构建）；壳要提供 `window.ImTagHost`
   （`roots()` / `listDir(path)` / `fileUrl(path)`）—— `js/data/sources.js` 已经按这个契约写好
   `nativeLister()`，壳一接上就能扫真机目录。构建产物目录放 ASCII。
2. 真机验证：S24 Ultra 上插 OTG / 拷一份 `ImageTags` 目录进去，看扫描与看原图。
3. 拼音搜索：`app\pinyin_zh.json` 还没导出（词典表里留了位置），需要时在 `make-zh-tables.py` 里加一张表。
4. 中文词典 5.3 MB 偏大：M1 打包时考虑 gzip 或压成紧凑数组（先量再优化，别拍脑袋）。
5. 局域网模式（M2）：等 PC 端服务落地，按《技术文档 4》第三、四节的契约接。

| 阶段 | 内容 | 产出 |
|---|---|---|
| M0 | 复用平板端 WebUI 骨架 + 手机竖屏外壳，在 S24 Ultra 上跑通 | 能装的 APK、能看到本机 `ImageTags` 目录 |
| M1 | 图片浏览：单列 / 网格、按 tag 检索、分级过滤、看原图 | 可用的浏览页 |
| M2 | 标签图谱：节点 / 连线 / 点选筛选（离线构图兜底） | 图谱页 |
| M3 | 真机验收 + 打包 | 可分发 APK |
| M4 | **生图页（规划中，暂不开发）**：等平板端 gen 页落地后**照搬**其 gen 模块与调用层，只做竖屏布局 | 连上 PC 能出图、看进度、结果可入库 |

## 八、风险与规避

| 风险 | 规避 |
|---|---|
| WebView 内存 / 掉帧（大图 + 长列表） | 虚拟列表、按屏宽取图、大图用完即释放；按 `motion-web` 的性能规范做，动效允许简化 |
| 中文 / 空格路径让原生构建工具报错 | 构建在 ASCII 工作目录里做（`%TEMP%`），`死了么app 2` 已有先例 |
| 与平板端并发改同一份前端 / `core` | 按第六节目录分工；`core` 改动两边都记变更记录，先对齐再改 |
| 本机 npm 不可用 | 用 pnpm；优先零依赖静态页，别引入大依赖树 |
| OTG / SD 卡读取权限 | SAF + 目录白名单（只认 `ImageTags`），不扫系统相册 |
| 缓存爆炸（缩略图越积越多） | 按《技术文档 4》第四节：只缓存当前浏览用得到的，定期清 |
| R18 / R18G 误显 | 默认模糊 + 设置项；沿用 PC 四档与配色，不自行新增档位 |
| 模拟器和别的会话抢资源 | 启动前先 `adb devices` / 看进程，**不要杀别人的进程** |

## 九、待确认项

### 【2026-10-07 22:2x 修订】手机端 = 精简版平板端（用户新指示，覆盖本节的路线）

> 用户当天后续指示（PC 端主程序会话转达）：
> **手机端不再单独开发，改为做「精简版平板端」——重复的功能直接照搬平板端实现，手机端没有的功能不要搬。**

**唯一实现源**：`E:\文档\ChatGPT\图片标签工坊_移动端`（平板端工程）。
本端目录 `E:\文档\ChatGPT\图片标签工坊-手机端` 里只放**精简配置 / 薄封装**，
核心代码整文件照搬，**不再维护第二份实现**。对齐账本见本端仓库 `SYNC-FROM-TABLET.md`。

**已完成的对齐（2026-10-07 22:2x）**：平板端 HEAD `6704173`；19 个核心文件里 **17 个逐字节一致**，
差异只有两处、都已记录：`webui/index.html` 多一行 `phone.css`、`tools/dev-server.py` 端口 5173 → 4273。
照搬清单（`webui/` 全部 js+css+index.html、`tools/dev-server.py`、`tools/rules-parity.py`、`tools/debug-page.py`）
与逐文件 SHA256 都在 `SYNC-FROM-TABLET.md` 与 `tools/tablet-sync.sha256` 里。

**手机端唯一的布局适配层**：`webui/css/phone.css` ——
① ≤620px 网格固定**两列**（平板端 `auto-fill minmax(112px)` 在 412px 手机上会挤成 3 列）；
② `@media (hover: none)` 让**卡片标签常显**（平板端是 `:hover` 才显形，触摸屏永远看不到）。

**功能范围**：仍只有「图片浏览 + 标签图谱」。平板端的审核台 / 批量操作 / 系列管理 / 打标**不搬**。

**局域网发现协议**（PC 端已在跑，照搬平板端 `webui/js/config.js`）：
UDP **47823**，JSON `{app:"imagetag", role:"pc|tablet|phone", name, version, port, code}`，
查询 `{app:"imagetag", query:"who"}`；UDP 只能由 Android 壳发，WebUI 走 `window.imtagNative.discover()`。
PC 端的连接 API（图库树 / 缩略图 / 原图 Range / 事件流）落地后，直接沿用平板端的调用层。

**缩略图边长探测顺序**（两端统一）：**340 → 320 → 200 → 160**，只登记真实存在的文件。
(`tools/make-dev-index.py` 已按这个顺序探测。)

---

1. **手机端要不要"连 PC"这条通路**？我按《技术文档 4》理解为：协议共用、手机端也能连，
   但连上也只开放"图片浏览 + 标签图谱"两个功能（不解锁审核台）。请确认。
2. **C 方案（PC 导出离线快照包）还留吗**？不留就从本文档删掉，避免三端格式分叉。
3. **本地图库目录名统一成什么**？用户需求里写 `ImageTags`，而 PC 测试版设置里现在是 `ImageTagsBeta`
   （`settings.json` 的 `library_dir_name`）——手机端"只认本应用文件夹"需要一个确定的名字。
4. **离线模式下图谱怎么出图**？手机上只有图库、没有 PC 摆好的图谱：
   只按 `category` 分组，还是按 tag 共现关系算布局？这直接决定观感和算力。
5. **工程位置 / 仓库**：原先定的 `E:\文档\ChatGPT\图片标签工坊APP` 是否仍照此（等平板端骨架落地后再定也行）。

> 早先列的"联网下载 Gradle、Room、Compose 版本"等 4 项待确认**已随技术栈改 WebUI 作废**。

## 十、变更记录

- 2026-10-08（晚）：**413 纪律（各会话通用，已写进《技术文档 1》；平板端会话刚被顶爆过一次）**。
  - **截图不要贴进对话**——先落盘，再用**文件路径**引用；一屏一张的验收 PNG 最致命（单张 1~3 MiB）；
    自己盯 **20 MiB** 这条线；撞上 413 立刻报 **PC 端主程序会话**（巡查与裁剪只归它）。
  - **本端的落实方式（重要，手机端做界面验收时会大量出图）**：
    ① 自检以 **`tools\shot.py` 的断言**为准（控制台 0 报错 / 无横向溢出 / 缩略图解码 / 大图页能开 /
    图谱有内容 / 设置页有统计），截图只作为产物**落在 `shots\`**；
    ② 给用户看结果时**只给路径**（必要时做一张 `shots\index.html` 汇总页让人自己打开），
    **不再把 PNG 贴进对话** —— 本会话此前贴过 11 张大图行，正是这条纪律要治的毛病；
    ③ 会话体量逼近 20 MiB 就先停下来报 PC 端会话，不自己裁剪。
- 2026-10-08（傍晚）：**生图计划定稿（PC 端会话逐条答复，四项待确认全部关闭；仍不写代码）**。
- 2026-10-07：文档建立（尚未开工）。
- 2026-10-07：技术准备完成，冻结「Kotlin + Compose + Gradle」草案（**已被下一条推翻**）。
- 2026-10-07：流程变更（用户要求，见《技术文档 1》第五节与 `AGENTS.md`）——
  **只有用户明确说"正式更新 / 推送 / 发版"时才 push、才更 release、才同步 `D:\图片标签分类`**；
  日常只做本地 commit。手机端 App 的 APK 发布同样遵守此约定。
- 2026-10-07：**范围与技术栈双双修订（PC 端主程序会话转达用户指示）**。
  - 范围收窄：手机端**只保留「图片浏览」+「标签图谱」**，**暂不开发**；连上 PC 也不解锁审核台。
  - 技术栈改为 **WebUI**（与平板端同一套前端代码 + WebView 壳 + 免 Gradle 打包链路），
    原 Kotlin + Compose + Gradle 方案作废；依据是用户"移动端用 WebUI"的约束，
    以及"手机端功能集 = 平板端未连接功能集，两边共用同一套数据层与协议，别各写一份"。
  - 数据来源按《技术文档 4》对齐为：**A 本地 / OTG 扫描**（主线，能看原图）、**B 局域网 API**、
    **C 离线快照包**（备选，待确认是否保留）。图谱数据在 B 方案下直接用 PC 的 `nodes`/`taxonomy_edges`/`layout`。
  - 明确**手机端不抢先建工程**：等平板端 WebUI 骨架落地后接管复用，只加竖屏适配与
    `ImageTags` 目录白名单、OTG 支持。
  - 重新列出 5 项待确认（见第九节），**仍未动工写代码**。
- 2026-10-07：记两条项目规矩（其余文档同步）。
  - **只有用户说"正式更新"才 push / 更 release / 同步 D 盘**，平时只本地 commit（详见《技术文档 1》第五节）。
  - **413 风险：本会话不跑巡检**（用户 2026-10-07 明确"所有会话各自查会乱套"）。
    巡查统一由 **PC 端主程序会话**负责（已挂每日定时，只在标「危」时提醒用户）。
    手机端会话只做两件事：**① 自己控制贴图量**；② 一旦出现"发不出消息 / 一读图就报错"，
    把线索报给用户或 PC 端会话。**裁剪只能由用户在 PC 端会话同意后执行**，本会话绝不裁剪。
    本会话曾误建过一条同名巡检自动化（`413-2`），发现与 PC 端的 `413` 重复后已删除。
- 2026-10-07 22:2x 【断电前 checkpoint · 本地 commit，未 push】
  - **路线改为"精简版平板端"**（用户当日新指示）：核心代码**整文件照搬**平板端工程，
    本端只留薄封装。已完成对齐：平板端 HEAD `6704173`，19 个核心文件 **17 个逐字节一致**；
    差异只有 `webui/index.html`（+1 行 `phone.css`）与 `tools/dev-server.py`（端口 5173 → 4273）。
    对齐账本：本端 `SYNC-FROM-TABLET.md` + `tools/tablet-sync.sha256`。
  - 过程中平板端还修了两处**真 bug**，已同步过来：分级别名改取最长匹配（否则 `r18` 抢在 `r18g` 前）、
    系列判定收紧（只有"内部大多是页码文件名"的目录才算系列）。
  - 手机端唯一布局适配 `webui/css/phone.css`：≤620px 固定两列 + `hover:none` 时卡片标签常显。
  - **验证（可复跑）**：`tools\shot.py` 在 360/412/480 三种手机尺寸、演示数据与真实 PC 库
    （49 张图库 / 8472 张全量）两种数据源下**全过**：控制台 0 报错、无横向溢出、缩略图解码、
    大图页打开、图谱有内容、设置页有统计。探针走平板端自己的 `window.__imtag`。
  - 端口：手机端 dev-server **4273**（平板端 5173）；缩略图探测顺序两端统一 **340→320→200→160**。
  - **M1 当晚也做完了（壳能出包）**：`android/`（本端独有）+ `tools\build-apk.ps1` 走 `死了么app 2`
    那套免 Gradle 链路（aapt2 → javac → d8 → 塞 assets → zipalign → apksigner，在 `%TEMP%` 的 ASCII
    目录里构建，绕开中文路径）。
    - **虚拟 https 源**：WebView 加载 `https://imtag.local/index.html`，由 `shouldInterceptRequest`
      从 `assets/web/` 供给；`/orig?p=<绝对路径>` 流式返回真实图片（能看 OTG / 本机原图）。
      **不用 `file://`** —— 那样 `fetch()` 读词典表会被跨域挡掉。
    - **桥契约照平板端** `webui/js/data/sources.js`：`window.imtagNative` 的
      `listRoots() / listDir(path) / storageInfo() / discover(ms)`，都返回 JSON 字符串；
      `discover` 发 UDP **47823** 广播。平板端以后出自己的 APK 可以直接借这份壳。
    - 产物：`dist\图片标签工坊-手机端-debug.apk`，**2.3 MB**（含 5.2 MB 词典表，已压缩），
      包名 `com.imagetag.phone`，minSdk 26 / targetSdk 34，已用 `apksigner` 验签；
      `aapt2 dump badging` 核过：包名 / 权限 / 启动 Activity / 图标标签都对，包内
      `assets/web/index.html`、`css/phone.css`、`js/app.js`、`data/zh-tables.json`、`classes.dex` 齐全。
    - 踩坑记录：这套链路**不能用 lambda**（`-bootclasspath android.jar` 下没有
      `LambdaMetafactory`）——Java 里一律写匿名内部类。
    - **未做**：真机安装验证（当时没有设备连着、也没有模拟器在跑）。首次打开会引导去系统设置
      授予「所有文件访问」。
- 2026-10-08：**把"AI 生图"纳入手机端规划（用户指示，暂不开发）**，只维护设计口径。
  - 功能集扩为三项：① 图片浏览　② 标签图谱　③ **AI 生图（遥控 PC 出图）**；③ **现在不写代码**。
  - 补了《手机端生图页 · 设计口径》：连接前提（只在连上 PC 时存在）、能力探测、
    参数与提示词（`/api/lex/zh`、`/api/lex/prompt_fix`）、`POST /api/gen/run` + SSE 进度、
    结果列表与 `/api/gen/file`、`import:true` 回 `file_ids` 的去图库联动、分级遮挡沿用四档、
    失败原因留界面、参数记忆、明确不做的事。
  - **实现顺序写死**：平板端把生图页当"明天开工第一件"（《技术文档 4》第八节），
    所以手机端**等平板端 gen 页落地后照搬**（同一 `gen` 模块 + 同一调用层，只做竖屏布局），
    在那之前本端不写生图代码 —— 避免又出两份实现。里程碑补 M4。
  - **新列 4 项待确认**（会影响写法，先记着）：① SSE 的 CORS（`Access-Control-Allow-Origin` +
    `text/event-stream` 关缓冲），否则进度只能轮询兜底；② 有没有取消接口；③ `count>1` 是逐张出还是批量出；
    ④ `/api/gen/*` 与图库 API 是否同端口（落实《技术文档 4》里那个占位端口常量）。
  - 原来的"手机端连 PC 也只开两个功能"已改口径：连上 PC 后开三项，审核台仍然只在平板端。
- 2026-10-08（下午）：**按 PC 端会话同步的接口现状更新生图计划**（接口已全部做完并实测通过，仍**不实现**）。
  - 补全接口清单：`info`（含 `limits` / `default_model` / `default_arch` / `model_arch`）、`caps`（能力探测）、
    `models` + `models/fetch`（清单与一键补模型）、`run` / `img2img` / `upscale` / `hires` /
    `ipadapter` / `controlnet` / `inpaint`、`results`、`file?name=&size=340`、`lex/zh` + `lex/prompt_fix`；
    事件统一 `gen_advanced_started / gen_progress / gen_done / gen_failed`（都带 `kind`），下载另走 `gen_dl_*`。
  - 记下 PC 端特别叮嘱的两条：**尺寸照 `limits` 画**（256–2048 / 8 的倍数 / 甜点 1024，**别给 SDXL 512 档**，
    PC 会兜底抬到 1024 并回 `warning`）；**参考图 / 姿势控制别硬编码模型文件名**（省略字段让 PC 按架构配对，
    IP-Adapter 配错只出噪声、ControlNet 配错直接报错）。
  - 另记：结果列表**必须带 `size=340`**；图融合 `blend_factor 0.25~0.3` + `denoise 0.7~0.85` 才成画；
    只给底图换装 `denoise 0.55~0.65`；要更大用放大接口。封装直接照抄
    `docs/handover/tablet_gen_page/pc-client-additions.js`，局部重绘组件参考同目录 `gen-inpaint.js` + `README.md`。
  - **待确认项修订**：端口问题已解决（`/api/gen/*` 与图库 API 同 base）；仍开着的是 SSE 的 CORS、
    取消接口、`count>1` 的进度语义；**新增**一条给用户/PC 端定边界：手机端要不要做"局部重绘"
    （要画蒙版，竖屏手感差，本会话建议留给平板端，手机只做文本出图 + 放大 + 结果看/入库）。
- 2026-10-08（傍晚）：**生图计划定稿（PC 端会话逐条答复，四项待确认全部关闭；仍不写代码）**。
  - **手机端明确不做**（PC 端已同意，写死免得再被提）：局部重绘（换装）、参考图（IP-Adapter）、
    姿势线稿（ControlNet）—— 要画蒙版/挑参考图，竖屏手感差，留给平板与 PC。
    手机端生图 = **文本出图 + 放大 + 结果看/入库**。
  - 接口表补两条：`GET /api/gen/status`（`{ok,running,fetching}`，决定「停止」可点）+
    `POST /api/gen/interrupt`（取消，转发 ComfyUI `/interrupt`）。
  - **SSE 的 CORS 已解决**（PC 侧 `/api/events` 带 `Access-Control-Allow-Origin: *`，并已正确响应
    `OPTIONS` 预检 204 —— 根因是原来 `BaseHTTPRequestHandler` 对 OPTIONS 回 501）
    → **按普通 `fetch` + `EventSource` 写，不加轮询兜底**。本端壳是虚拟 https 源，不吃
    `allowUniversalAccessFromFileURLs` 那种绕过手段。
  - **`count>1` 是逐张串行**：每张 `gen_progress {index,total,elapsed}`，全部完成才一次性
    `gen_done {files,file_ids}`；取消走 `gen_started → gen_interrupted → gen_failed{error:"已取消"}`，
    未提交的剩余张不再提交，`gen_failed` 只带已出好的 → 手机端按张数画 **N 个占位格子逐张填充**，
    取消后界面显示"已取消"（不是错误弹窗）并保留已出好的图。
  - **下一步（从这里继续）**：① 真机（S24 Ultra / OTG）装 APK，验证「扫描 → 浏览 → 图谱」与
    大图；② 真机跑通后把壳回赠平板端（同一份 `nativeSource` 契约）；③ M2 连 PC —— 等 PC 端
    连接 API 落地后照搬平板端调用层。
