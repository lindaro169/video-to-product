# video-to-product

**Turn a reference video or a keyword/topic into a source-traceable, evidence-graded spreadsheet product.** Run locally — **no API key, no points, no login.**
**把「参考视频」或「关键词/行业」变成可溯源、带证据分级的数据产品。** 本地运行，**免 API key、免点数、免登录**。

> This is a WorkBuddy Skill — an execution manual written for AI. You just say "make me an XX industry guide table" or "research this keyword into a table"; the AI does the rest end-to-end: design the schema, multi-source research (web + YouTube), summarize into rows, grade evidence, and export the spreadsheet.
> 这是一个 WorkBuddy Skill，是写给 AI 的执行手册。你只需说「帮我做 XX 行业的指南表」或「研究 XX 关键词做成表」，AI 会全程自动完成——设计表结构、多源研究（网页 + YouTube）、归纳成行、标证据等级、出表。

---

## What it does / 它能做什么

| Input / 输入 | Output / 输出 |
|---|---|
| A reference video (screen recording / tutorial) / 参考视频（屏幕录制/教程） | Read the real steps in the video (OCR + local transcription) and turn them into a same-topic data product / 读懂视频里的真实步骤，做成同主题数据产品 |
| A keyword / industry / niche / 关键词/行业/赛道 | Multi-source research (web + YouTube subtitles + optional hot comments) into a filterable table / 多源研究，产出可筛选表格 |
| Video hot comments (optional) / 视频热门评论（可选） | Aggregate "audience feedback / demand signal", never as facts / 聚合「观众反馈/需求信号」，不作事实结论 |

---

## Evidence grading (core rule) / 证据分级（核心规则）

Every record must carry one evidence grade / 每条记录必须带一个证据等级：

| Grade / 等级 | Meaning / 含义 |
|---|---|
| `A：直接来源已验证` (A: verified primary source) | Fully supported by a primary source / 一手来源完整支撑 |
| `B：明确原文证据` (B: clear original evidence) | Readable transcript/excerpt or credible secondary / 可读转写/摘录/权威二手 |
| `C：有限公开证据` (C: limited public evidence) | Partial source, needs follow-up / 部分来源，需跟进 |
| `D：候选线索` (D: lead only) | Title/snippet/metadata only — never a conclusion / 仅标题/摘要/提及，不作结论 |

- Video content = restate what the author says, graded, never converted into personal advice / 视频内容 = 转述作者说法，标等级，不转化为个人建议。
- Hot comments = `D` grade, demand signal only / 热门评论 = `D` 级，仅作需求信号。
- Regulated domains (medical/legal/finance) research is fine, but never converted into personal advice / 受监管领域（医疗/法律/金融等）研究照常做，但不转化为个人建议。
- Default deliverable is the **product table** (AI-designed lean columns, no irrelevant headers); the 18-column traceability table is generated only on request / 默认交付**产品表**（AI 按主题精简列，无无关表头）；18 列溯源总表仅在需要时生成。

---

## Local dependencies / 本地依赖

- Python 3.13+ with `openpyxl`, `yt-dlp`, `youtube-transcript-api`, `imageio-ffmpeg`
- ffmpeg (use the imageio-ffmpeg static binary, not brew / 用 imageio-ffmpeg 静态二进制，不用 brew)
- Optional / 可选: tesseract (Chinese OCR), whisper.cpp (local transcription)

Scripts auto-detect tool paths (`shutil.which`) — **no hardcoded machine paths** / 脚本自动探测工具路径，**不硬编码任何机器路径**。

---

## Directory structure / 目录结构

```
video-to-product/
├── SKILL.md                      # Main execution manual / 主执行手册
├── scripts/
│   ├── search_yt.py              # yt-dlp multi-keyword search (no API) / 多关键词搜索
│   ├── build_table.py            # Config-driven → product table xlsx (3 sheets) / 产品表引擎
│   ├── merge_keyword_records.py  # TSV → evidence-graded research table xlsx / 溯源总表
│   └── fetch_comments.py         # Fetch video hot comments → TSV (optional) / 热门评论
├── references/
│   ├── evidence-standards.md     # A–D evidence grading / 证据分级标准
│   ├── research-workflow.md      # Query-lattice research workflow / 研究流程
│   ├── table-schema.md           # 18-column unified schema / 统一表规范
│   ├── methodology.md            # Deep technical details & gotchas / 技术细节与踩坑
│   └── example_config.py         # Config format example / 配置格式范本
└── assets/
    ├── research_records.tsv      # A/B/C record template / 记录模板
    └── research_leads.tsv        # D lead template / 线索模板
```

---

## How to trigger / 使用入口（对 AI 说）

- 「研究一下 XX 关键词做成表」 / "Research this keyword into a table"
- 「做 XX 行业的指南表，能卖的那种」 / "Make an XX industry guide table I can sell"
- 「把 YouTube 上 XX 视频的做法整理成表」 / "Turn this YouTube video's method into a table"

---

## Privacy & safety / 隐私与安全

- Contains **no personal paths, usernames, secrets, or credentials** / 不含任何个人路径、用户名、密钥或凭据。
- Never bypasses paywalls/login walls/anti-bot; comments fetched sparingly, respecting platform rules / 不绕过付费墙/登录墙/反爬；评论克制抓取，尊重平台规则。
