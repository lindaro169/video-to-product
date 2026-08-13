# video-to-product

把「参考视频」或「关键词/行业」变成**可溯源、带证据分级**的表格数据产品。本地运行，**免 API key、免点数、免登录**。

> 这是一个 WorkBuddy Skill。它是写给 AI 的执行手册：你只需说「帮我做 XX 行业的指南表」或「研究 XX 关键词做成表」，AI 会全程自动完成——设计表结构、多源研究（网页 + YouTube）、归纳成行、标证据等级、出表。

## 它能做什么

| 输入 | 输出 |
|---|---|
| 一个参考视频（屏幕录制/教程） | 读懂视频里的真实步骤（OCR + 本地转写），做成同主题数据产品 |
| 一个关键词/行业/赛道 | 多源研究（网页 + YouTube 字幕 + 可选热门评论），产出可筛选表格 |
| 视频热门评论（可选） | 聚合「观众反馈/需求信号」，不作事实结论 |

## 证据分级（核心规则）

每条记录必须带一个证据等级：

| 等级 | 含义 |
|---|---|
| `A：直接来源已验证` | 一手来源完整支撑 |
| `B：明确原文证据` | 可读转写/摘录/权威二手 |
| `C：有限公开证据` | 部分来源，需跟进 |
| `D：候选线索` | 仅标题/摘要/提及，不作结论 |

- 视频内容 = 转述作者说法，标等级，不转化为个人建议。
- 热门评论 = `D` 级，仅作需求信号。
- 受监管领域（医疗/法律/金融等）研究照常做，但不转化为个人建议。
- 默认交付**产品表**（AI 按主题精简列，无无关表头）；18 列溯源总表仅在需要时生成。

## 本地依赖

- Python 3.13+（含 `openpyxl`、`yt-dlp`、`youtube-transcript-api`、`imageio-ffmpeg`）
- ffmpeg（用 imageio-ffmpeg 静态二进制，不用 brew）
- 可选：tesseract（中文 OCR）、whisper.cpp（本地转写）

脚本会自动探测工具路径（`shutil.which`），不硬编码任何机器路径。

## 目录结构

```
video-to-product/
├── SKILL.md                      # 主执行手册
├── scripts/
│   ├── search_yt.py              # yt-dlp 多关键词搜索（免 API）
│   ├── build_table.py            # 配置驱动 → 产品表 xlsx（3 sheet）
│   ├── merge_keyword_records.py  # TSV → 证据分级研究总表 xlsx
│   └── fetch_comments.py         # 抓视频热门评论 → TSV（可选）
├── references/
│   ├── evidence-standards.md     # A–D 证据分级标准
│   ├── research-workflow.md      # 研究流程（query lattice）
│   ├── table-schema.md           # 统一表 18 列规范
│   ├── methodology.md            # 深层技术细节与踩坑
│   └── example_config.py         # 配置格式范本
└── assets/
    ├── research_records.tsv      # A/B/C 级记录模板
    └── research_leads.tsv        # D 级线索模板
```

## 使用入口（对 AI 说）

- 「研究一下 XX 关键词做成表」
- 「做 XX 行业的指南表，能卖的那种」
- 「把 YouTube 上 XX 视频的做法整理成表」

## 隐私与安全

- 不含任何个人路径、用户名、密钥或凭据。
- 不绕过付费墙/登录墙/反爬；评论克制抓取，尊重平台规则。
