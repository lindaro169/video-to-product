# 方法论与踩坑记录（video-to-product 深层参考）

本文件存放 `video-to-product` skill 的详细技术细节、真实踩坑与"参考视频还原"的方法论。
SKILL.md 只保留流程与命令骨架，细节在此，按需读取。

---

## 一、从参考视频 OCR 还原出的真实流水线（Yangyi 视频复盘）

视频是屏幕录制，屏幕上显示的是真实工程日志，不是口播故事。用逐帧 OCR 还原出：

1. **搜索（免 API）**：`yt-dlp --flat-playlist --dump-json "ytsearch80:make money with AI 2025"`
   —— 30 个关键词 × 80 条 → 日期过滤后得到 **561 个视频**。
2. **字幕（免 key）**：对比 6 条路线后选 `youtube-transcript-api`（直连 YouTube 公开
   `/api/timedtext` 端点，免 cookie、比 yt-dlp 快 5–10 倍）。534/561 成功（95.2%）。
3. **给 AI 的核心 Prompt**（写进 `AGENT_PROMPT.md`，子代理自己 Read）：
   "给我一张英文 sheet 和一张中文 sheet，表头和之前的一样；相同类别的尽量把视频内容放在一起……"
   最终定型 **534 视频 → 21 列 × 中英双 sheet**。
4. **工具权限（最关键）**：环境是 Claude Code，子代理用 **Read / Write / Edit / Bash / WebSearch**。
   但 **Write 和 Bash 被环境拦截过**（"环境又把 Write 和 cat << EOF 拦了"）——子代理分析完却写不进盘，
   workaround 是从 agent 的 JSONL transcript 里用脚本抽取。复刻时**必须 ALLOW 这些工具权限**，否则断流。
5. **20 个并行 sub-agent**：分批跑，遇 socket 断开重试，用 `ScheduleWakeup` 让 agent 定时醒来。
6. **类目归一化**：子代理自创 ~50 个长尾类目，正则归并回 9 大主类——自认"正则没全覆盖"
   （与我们两张表都踩过的 NORM 坑一模一样）。
7. **出表 + 变现**：752 行 × 26 列中英双 sheet → Gumroad（Discover 抽 30% 佣金 + 联盟），
   定价 **$29/$39/$49/$69**。

---

## 二、yt-dlp 与 youtube-transcript-api 的关系（最容易搞混）

它们是**前后两道工序**，缺一个都不行：

| 工具 | 角色 | 能否搜索 | 输入 |
|---|---|---|---|
| `yt-dlp` | **找书**：搜视频、拿目录卡片 | ✅ 能 | 搜索词 `ytsearchN:关键词` |
| `youtube-transcript-api` | **读书**：拉字幕正文 | ❌ 不能 | 视频 ID |

`yt-dlp` 给你标题/播放量/UP主/时长/链接/发布日期/ID；`youtube-transcript-api` 凭 ID 拉字幕。
本机已有脚本 `scripts/search_yt.py`（封装 yt-dlp 多关键词搜索+去重+日期过滤+按播放量排序）。

---

## 三、覆盖原理（核心认知）

YouTube 搜索是"按相关度取前 N"，单关键词 `N≈80~100` 是可靠上限（再大重复/翻不到）。
**扩量靠"关键词广度 × 去重"，不是加大 N**。想搜全 → 列 20–30 个关键词（英文+中文，含年份变体），
各自取前 80–100，再按视频 ID 去重。

**年份要"2026"不能只写进关键词**（那只是搜索提示）。必须抓回 `upload_date` 后筛 `>= 2026-01-01`。

---

## 四、关键坑总览（都真实踩过）

- **八爪鱼不是免费的**：点数付费云服务，多数模板消耗点数；公开库 YouTube 模板只能"按频道扒"
  不能"按话题搜"。别再走它，用 yt-dlp。
- **本机 YouTube 抓取极慢**：这台 Mac 上每个 `ytsearch100` 关键词约 5 分钟（YouTube 响应慢）。
  12 词全跑≈1 小时。对策：① 从已有 CSV 直接按 `upload_date` 过滤拿年份子集（秒级）；
  ② 把搜索脚本放后台/过夜跑满 30 关键词。
- **类目归一化 NORM 坑**：子代理自创长尾类目，正则归并常漏。**不要丢弃原行**——
  错误写法 `(NORM[r0],)+tuple(r[1:])` 会丢掉条目名并整行左移、把最后一列挤掉；
  正确写法 `(NORM[r0],)+r`（整行保留，仅前插主类）。引擎 `scripts/build_table.py` 已内置硬断言：
  字段数不符 / 首列无法归类 / 计数不等，立即报错。
- **yt-dlp 单关键词上限**：别写 `ytsearch500`，不可靠。靠多关键词。
- **tiny 模型中文转写同音错别字**（牛马→牛买、私域→思域），是量化代价；要更准升 base/small（内存涨到 1–2GB）。
- **tesseract 中文包必须完整**：不完整则 chi_sim 和 eng 同时加载失败，删了干净重下。

---

## 五、whisper.cpp 本地低内存 STT（阶段一 1B 详解）

选 whisper.cpp 理由：C/C++，CPU+Metal 可跑；tiny 量化仅 ~77MB，峰值内存约 330MB。
对比：faster-whisper（CTranslate2）内存尖峰大、易 OOM（exit 137）。

部署步骤：
1. `git clone https://github.com/ggml-org/whisper.cpp`
2. 装 cmake（系统通常没有，用当前 venv 的 pip，不要 brew）：
   `pip install cmake`
3. 编译（只编 whisper-cli，关测试，开 Metal）：
   ```bash
   cd whisper.cpp
   CMAKE="$(command -v cmake)"
   "$CMAKE" -B build -DGGML_METAL=ON -DWHISPER_BUILD_TESTS=OFF -DWHISPER_BUILD_EXAMPLES=ON
   "$CMAKE" --build build --config Release --target whisper-cli -j "$(sysctl -n hw.ncpu)"
   ```
4. 下模型：`bash models/download-ggml-model.sh tiny` → `models/ggml-tiny.bin`
5. 抽音频（无需 brew ffmpeg，用 imageio-ffmpeg 静态二进制）：
   ```python
   import imageio_ffmpeg, subprocess
   exe = imageio_ffmpeg.get_ffmpeg_exe()
   subprocess.run([exe, "-y", "-i", src, "-ar", "16000", "-ac", "1", out])
   ```
6. 转写并核验内存：
   `/usr/bin/time -l ./build/bin/whisper-cli -m models/ggml-tiny.bin -f audio16k.wav -l zh -otxt`
   `maximum resident set size` ≈ 3.3e8 字节即 ~330MB。

---

## 六、tesseract 中文 OCR（阶段一 1A 详解）

前置：`tesseract` 通常在 `/opt/homebrew/bin/tesseract`，macOS 自带一般只有 `eng/osd/snum`，缺中文包。

1. 下载中文包：`https://github.com/tesseract-ocr/tessdata/raw/main/chi_sim.traineddata`（约 42MB），
   放到项目内 `tessdata/`，同时把系统 `eng/osd/snum.traineddata` 也拷进来。
   ⚠️ 沙箱常把大文件下载中断产生**不完整文件**，导致 chi_sim 和 eng 都加载失败。
   务必先删坏文件再干净重下，不要在坏文件上续传。验证：`tesseract --tessdata-dir <dir> --list-langs` 能看到 chi_sim。
2. 抽帧：`ffmpeg -i in.mp4 -vf "fps=0.25" -q:v 3 frames/f_%04d.jpg`（每 4 秒 1 帧）。
3. 逐帧 OCR（批量全帧，兜底单帧空白）：
   ```python
   import subprocess, os, glob
   env = dict(os.environ, TESSDATA_PREFIX=os.path.abspath("tessdata"))
   for p in sorted(glob.glob("frames/f_*.jpg")):
       r = subprocess.run(["tesseract", p, "stdout", "-l", "chi_sim+eng", "--psm", "6"],
                          capture_output=True, text=True, env=env)
       lines = [l.strip() for l in r.stdout.splitlines() if l.strip()]
       if lines: print(f"\n=== {p} ===\n" + "\n".join(lines))
   ```
4. 屏幕文字小/抗锯齿时，先 PIL 上采样 2x（`Image.LANCZOS`）再 OCR，识别率更高。

---

## 七、环境约定

- Python：优先用当前环境已装依赖的 python；缺失 openpyxl / yt-dlp / youtube-transcript-api / imageio-ffmpeg 时用 `pip install` 装进当前 venv。
- ffmpeg：**别用 brew**（慢、易被中断）。用 imageio-ffmpeg 静态二进制，运行时 `imageio_ffmpeg.get_ffmpeg_exe()` 取得。
- 视频分析工作目录：使用当前对话的工作目录（例如本项目的 `video_analysis/` 子目录）；skill 自带脚本不依赖任何固定目录。
