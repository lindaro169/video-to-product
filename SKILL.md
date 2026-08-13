---
name: video-to-product
description: "Use when a user wants to turn a reference video or a keyword/topic into a source-traceable, evidence-graded spreadsheet product (industry guide, competitor research, video breakdown), or needs local offline Chinese speech-to-text, or wants to scrape YouTube videos, subtitles, and hot comments without an API key. Local pipeline: (1) understand reference video via ffmpeg frame OCR + whisper.cpp transcription; (2) multi-source research via yt-dlp no-API search, youtube-transcript-api no-key subtitles, and public web query lattice; (3) export evidence-graded xlsx with A-D evidence grades, source URLs, category normalization, and multi-sheet layout; optional hot comments aggregated as audience signal. AI executes end-to-end; the user only supplies the keyword/video and answers clarifying questions. No user-facing code or config editing."
version: 1.1.0
agent_created: true
---

# 参考视频 / 关键词 → 证据分级数据产品 完整本地流水线

将"复刻某个参考视频的做法"或"研究某个关键词/行业/赛道"落地为一条免费、免 API、免点数、可本机离线的流水线：多源收集（网页 + YouTube）→ 每条记录带证据等级与源链接 → 产出可筛选、可追溯、可上架的表格产品（典型产出：《XX 行业指南表 2026》xlsx，可上架 Gumroad）。

**核心设计原则（务必遵守）**：本 skill 是写给 AI 的执行手册。用户只需说"帮我研究 XX 做张表"或"复刻这个视频做成数据产品"并回答澄清问题，**AI 负责全部执行**——动态设计列与主类、跑多源研究（网页 + YouTube 字幕 + 可选热门评论）、归纳成行、按证据分级、写配置、出表。用户绝不创建、复制或修改任何配置文件。

流水线总览：

```
用户表达意图（"研究 XX 关键词 / 做 XX 行业指南表 / 复刻这个视频"）
  → [AI] 澄清主题/规模/语言/研究深度/是否要热门评论
  → [AI] 为本主题动态设计 schema（列 + 3–9 个主类）
  → 阶段一（可选）读懂参考视频：1A 抽帧OCR  1B whisper.cpp 转写
  → 阶段二 多源研究：2A yt-dlp 搜视频  2B 拉字幕  2C 网页多源检索
                      2D AI 归纳成行 + 证据分级  2E 类目归一化
  → 阶段三 出表：3A merge_keyword_records.py 出证据分级总表
                 3B build_table.py 出产品化行业指南表 + 变现建议
```

---

## 调用方式（AI 第一步就做）

当用户表达"想做某主题的指南表 / 研究某关键词 / 把 YouTube 上某内容整理成表 / 复刻某个视频的做法"时：

1. **先用 AskUserQuestion 澄清**（不要上来就跑），每项给推荐默认值：
   - **主题/关键词**：具体领域（如"AI 副业""远程工作""宠物用品降本"）或具体视频链接。
   - **规模**：先出骨架试水，还是直接搜 100+/500+ 视频做数据集。
   - **语言**：中英双语双 sheet，还是只中文。
   - **研究深度**：只搭表结构（用 AI 已有知识填示例行），还是真去多源检索 + 拉字幕归纳。
   - **是否要热门评论**（可选增强）：是否抓取视频热门评论作为"观众反馈/需求信号"。
2. 拿到答案后**全程自动执行**，仅在"研究很慢 / 需要 cookies"时回头问用户。用户不碰任何文件。

---

## 证据分级体系（所有记录都必须带，核心规则）

每条记录必须且只能有一个证据等级，写入对应列：

| 等级 | 含义 | 典型来源 |
|---|---|---|
| `A：直接来源已验证` | 直接读到的来源完整支撑该记录 | 官方页面、源文档、完整视频/访谈、一手数据 |
| `B：明确原文证据` | 可读到的转写/摘录或可信二手中介含细节 | 字幕、报告摘录、权威文章 |
| `C：有限公开证据` | 部分来源支撑线索但缺细节 | 简短描述、不完整预览、间接引用 |
| `D：候选线索` | 只有元数据/标题/摘要/提及 | 搜索结果、打不开的页面、标题；**不得当作已验证结论** |

**视频与评论的等级规则**：
- 视频内容 = 转述作者说法：标等级（通常 B）、注明来源视角，**不转化为个人建议**。视频里的金额/效果类数据一律标"来源声明"。
- 热门评论 = 用户生成内容，可信度最低：一律 `D：候选线索`，标注"评论观点，未经核验"，仅作"观众反馈/需求信号"聚合，不逐条当卖点。
- 受监管领域（医疗/法律/金融/税务/保险/房产等）**研究照常做**，输出保留来源和事实语境、标证据等级，**不转化为个人建议/推荐**（如"你应该买这个""这个适合你"）。

详细证据标准、来源层级、访问失败阶梯、护栏清单见 `references/evidence-standards.md`；研究流程见 `references/research-workflow.md`；统一表 schema 见 `references/table-schema.md`。

---

## Schema 设计框架（AI 为每个新主题动态生成，最核心的可复用能力）

换行业真正要换的不是代码，而是 **schema（列 + 主类）**。按以下思路设计，不要套死"AI 副业"的列。

- **列设计**：先定"这张表要回答什么决策问题"（选方向 / 选工具 / 选平台 / 估投入产出），再倒推列。
  - 通用基底列（多数主题都有）：`分类(主类)`、`条目名/玩法名`、`介绍/玩法`、`难度★`、`核心工具`、`工具成本`、`变现/产出方式`、`变现潜力`。
  - **行业专属列必须替换**，不要硬塞无关列。例：AI 副业 → `引流平台/引流方式/是否需物流/是否需客服/内容地区`；远程工作 → `时区要求/合同形式/平台抽成/所需技能`；宠物降本 → `品类/供应链/物流时效/毛利区间`。
  - 列数建议 12–18。
- **主类设计**：3–9 个**互斥且穷尽**的主类（任意一条数据能且只能归入一个）。长尾子类型用 `norm` 映射归并，不要当主类。
- **配置来源**：AI 在运行时**自己写一个配置模块**（如 `run_<主题>_<日期>.py`），把设计好的 columns / categories / norm / methodology / rows 写进去，再交 `scripts/build_table.py`。`references/example_config.py` 是格式范本（AI 读，用户不编辑）。

---

## 通用前置

- Python：优先用当前环境已装好依赖的 python（含 openpyxl、yt-dlp、youtube-transcript-api、imageio-ffmpeg）；不确定时先运行 `python -c "import openpyxl"` 探测，缺失则 `pip install` 到当前 venv。脚本内已用 `shutil.which`/`expanduser` 自动探测工具路径，不硬编码任何本机路径。
- ffmpeg：**别用 brew**。用 imageio-ffmpeg 静态二进制，运行时用 `imageio_ffmpeg.get_ffmpeg_exe()` 取得，不依赖固定路径。
- 详细技术细节、踩坑记录、whisper.cpp / tesseract 完整部署步骤见 `references/methodology.md`（按需读取，勿全部塞进上下文）。

---

## 阶段一 · 读懂参考视频（可选，仅当参考视频是屏幕录制/教程）

屏幕上显示的真实 prompt、UI 工具名、agent 日志才是核心操作步骤，光听口播会漏。

- **Step 1A 抽帧 + tesseract 中文 OCR**：下载 `chi_sim.traineddata`（约 42MB）到项目内 `tessdata/`，连同系统 `eng/osd/snum` 一起；`ffmpeg -i in.mp4 -vf "fps=0.25" -q:v 3 frames/f_%04d.jpg` 抽帧；逐帧 `tesseract p stdout -l chi_sim+eng --psm 6` 聚合。⚠️ 中文包不完整会导致 chi_sim 和 eng 同时加载失败，务必删坏文件干净重下。
- **Step 1B whisper.cpp 本地低内存转写**：克隆 → managed venv 装 cmake → cmake 编译 `whisper-cli`（开 Metal、关测试）→ `download-ggml-model.sh tiny` → imageio-ffmpeg 抽 16k 单声道音频 → `whisper-cli -m models/ggml-tiny.bin -f audio16k.wav -l zh -otxt`。峰值内存约 330MB。tiny 中文有同音错别字，要准升 base/small。

---

## 阶段二 · 多源研究（网页 + YouTube）

> `yt-dlp`（找书：搜视频拿目录卡片）与 `youtube-transcript-api`（读书：凭视频 ID 拉字幕）是**前后两道工序**，缺一无用；网页检索负责补齐视频外的公司/工具/报告/趋势证据。

- **Step 2A 搜视频**：运行 `scripts/search_yt.py`，传多关键词 + `--per 100` + `--since YYYY-MM-DD` + `--out csv`。
  覆盖原理：单关键词可靠上限 ≈80–100，**扩量靠"关键词广度 × 去重"而非加大 N**；年份按 `upload_date` 过滤，不只写进关键词。
- **Step 2B 拉字幕**：`pip install youtube-transcript-api`，对 Step2A 得到的视频 ID 逐个 `api.fetch(vid, languages=["zh","en"])`，拼成字幕正文。比 yt-dlp 拉字幕快 5–10 倍、免 cookie（年龄限制/会员视频需 cookies）。
- **Step 2C 网页多源检索**：按 `references/research-workflow.md` 的 query lattice 检索公开网页（官方页、报告、文章、产品页），补证据等级 A/B 的一手来源。视频标题只当发现元数据，不按标题推断内容。
- **Step 2D AI 归纳（AI 自己就是 sub-agent）**：把每条字幕/网页证据按**本主题 schema 的固定字段** prompt 归纳成一行，边归纳边归入主类，并**标证据等级**。提示词要点：给空表 + 本主题表头 + 样本行 → "做 2026 版本，搜主题、拉字幕、总结、填表、标等级" → 输出中文(+英文)双 sheet。
- **Step 2E 类目归一化**：AI 自创的长尾类目用 `norm` 映射归并回主类。**不要丢弃原行**——正确写法是 `(NORM[r0],)+r`（整行保留、前插主类），错误写法 `(NORM[r0],)+tuple(r[1:])` 会丢列、挤掉末列。`scripts/build_table.py` 已内置硬断言捕获此类问题。
- **Step 2F（可选）热门评论**：需要"观众反馈/需求信号"时运行 `scripts/fetch_comments.py <video_id> --limit 100 --out comments.tsv`（封装 yt-dlp `--write-comments`，不需要登录）。评论一律标 `D：候选线索`，仅聚合需求信号，不做事实结论、不做卖点。

---

## 阶段三 · 出表（两条产出路径，按用途二选一或都出）

- **Step 3A 证据分级研究总表**（内部研究/可溯源交付）：
  1. 把 Step2 的收集结果规范化为 `templates/research_leads.tsv`（D 级线索）和 `templates/research_records.tsv`（A/B/C 级记录）两个 TSV。
  2. 运行：`python scripts/merge_keyword_records.py --output 研究总表.xlsx --input record:research_records.tsv --input lead:research_leads.tsv`（用 managed venv 的 python）
     引擎生成 18 列统一表（含证据等级、来源链接、内容状态、风险/局限），自动按等级排序、去重线索、表头样式、冻结首行、自动筛选、超链接。
- **Step 3B 产品化行业指南表**（可上架售卖）：
  1. AI 写出配置（格式见下方「配置格式」，范本见 `references/example_config.py`）。
  2. 运行：`python scripts/build_table.py run_<主题>_<日期>.py`（用 managed venv 的 python）
     引擎读取配置 → 三道硬校验 → 生成 3 sheet xlsx（总表 / 分类汇总 / 说明与方法论），含表头样式、冻结首行、自动筛选。
  3. 变现建议：上架 Gumroad（Discover 抽 30% 佣金 + 联盟），定价分层 $29/$39/$49/$69。

---

## 配置格式（AI 运行时自己写）

```python
CONFIG = {
  "meta": {"title": "XX行业指南表2026", "out": "XX行业指南表2026.xlsx"},
  "columns": ["分类","条目名","介绍","难度★","核心工具","工具成本","变现方式","变现潜力"],  # ← 为本主题动态设计
  "categories": ["主类1","主类2","主类3"],            # ← 3–9 个互斥主类
  "norm": {},                                         # 可选：子类型名→主类 修复映射
  "repr_map": {"主类1":"代表赛道示例"},
  "methodology": "这张表怎么做出来、用了什么工具、覆盖原理……",  # 写入「说明与方法论」sheet
  # 每行字段数必须 == len(columns)；首列必须是 categories 之一（或通过 norm 映射）
  "rows": [
    ("主类1","条目A","玩法介绍…",3,"工具X","免费","卖服务","高"),
    ("主类2","条目B","玩法介绍…",5,"工具Y","$20/月","卖货","中"),
  ],
}
```
首列约定：写【主类】最清晰；若 AI 批量产出时首列是【子类型名】，把它加进 `norm` 即可，引擎自动前插主类、不丢列。

---

## 打包与分发

本 skill 自带 `scripts/`（可独立执行的 search_yt.py、build_table.py、merge_keyword_records.py、fetch_comments.py）与 `references/`（methodology.md、example_config.py、evidence-standards.md、research-workflow.md、table-schema.md）与 `templates/`，不依赖任何外部目录，**可直接分发给其他用户**，他人用 AI 调用即可跑任意行业，无需改代码。

---

## 关键坑（速查，细节见 references/methodology.md）

- 八爪鱼不是免费的（点数付费、YouTube 模板只能按频道扒）→ 用 yt-dlp。
- 本机 YouTube 抓取极慢（每关键词约 5 分钟）→ 用已有 CSV 按日期过滤，或后台/过夜跑满多关键词。
- 类目归一化 NORM 坑 → 用 `(NORM[r0],)+r`，引擎硬断言校验。
- yt-dlp 单关键词别写 `ytsearch500`（不可靠）→ 多关键词。
- tiny 中文同音错别字 → 升 base/small。
- tesseract 中文包必须完整 → 删坏文件干净重下。
- 视频标题只是发现元数据，**禁止按标题推断内容/事实**（证据标准 D 级规则）。
- 评论是用户生成内容，只算 `D：候选线索`，不拿评论当事实或卖点。
- 受监管领域照常研究，保留来源与等级，**不转化为个人建议**。
