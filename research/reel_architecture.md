# ResearchStudio-Reel 的实现方式（供 PaperHarness 参考）

- 核查日期：2026-11-09
- 来源：
  - 论文 v2：[arXiv 2607.04438](https://arxiv.org/html/2607.04438) §1、§2.1–§2.5；
  - 仓库：[microsoft/ResearchStudio](https://github.com/microsoft/ResearchStudio/tree/main/ResearchStudio-Reel) 下的 `ResearchStudio-Reel/`，MIT 许可，3,555 star，最近推送 2026-09-21。
- 核查方式：只读了下表列出的文件，未运行任何代码。
- 能力与评测见 `neighbors_capability_matrix.md`。

## 形态

5 个 skill，没有自建 agent 框架。每个 skill 是一份长 `SKILL.md`（海报那份 651 行、86 KB），加一组确定性 Python 脚本，在 Claude Code 或 Codex 里用斜杠命令调用。

- 官方用法：一条 `claude -p --model claude-opus-4-8 "Run the full pipeline … /paper2assets … /paper2poster … /paper2blog, /paper2video, and finally /paper2reel"`（README §Usage）。
- 批量运行：每篇论文起一个 `claude -p` 会话（`paper2poster/SKILL.md` 的 Parallel-safety 一节）。
- 依赖的确定性组件：
  - headless Chromium：HTML → PDF；
  - LibreOffice + ffmpeg：幻灯片 → 视频；
  - python-docx：生成博客 DOCX；
  - Edge TTS：配音。

```
paper.pdf
  │  paper2assets（只解析一次）
  ▼
<paper>/manifest.json + assets/{figures, logos, qr, audio, fonts, meta/}
  │  meta/: text.txt, captions.json, figures.json, metadata.json,
  │         paper_spec.md（9 节）, sections.json（稳定节 ID）, narration.json
  ├─► paper2poster → poster.html / .pdf / .png / .pptx
  ├─► paper2video  → video.pptx / video.mp4（委托外部 skill ppt-master、pptx2video）
  ├─► paper2blog   → blog_zh.docx / blog_en.docx
  ▼
paper2reel → reel.html + content_alignment.json
```

## 关键文件

| 文件（相对 `ResearchStudio-Reel/skills/`） | 内容 |
|---|---|
| `paper2assets/SKILL.md` 的 Output Contract | bundle 布局、各 skill 的交付物、抽取流程图 |
| `paper2assets/scripts/build_package.py` | 生成 `sections.json`、`narration.json`、`manifest.json` |
| `paper2poster/SKILL.md` 的 Mandatory finishing gates、Step 4、Key rules | 两道硬门禁、填充循环、"不整读不整写"等规则 |
| `paper2poster/references/staged_fill.md` | slack 报告的 JSON 格式、修改方法目录、回退顺序 |
| `paper2poster/scripts/check_poster.py` | 子命令 `slack`、`pack`、`preflight`、`polish`、`verify-final`、`autofit`、`deliverables` |
| `paper2poster/html2pptx/` | 从实时 DOM 生成原生 PPTX |
| `paper2reel/assets/section_modal_contract.json` | 查看器契约（必须出现的 HTML 标记等） |
| `paper2video/SKILL.md` | 委托 ppt-master 出幻灯片、pptx2video 渲染 |

## 机制

1. **共享抽取层**（§2.1）。
   - bundle 是 paper2assets 与下游之间唯一的接口，下游不重新打开 PDF。每一步是独立、幂等的脚本，可以单独重跑。
   - 配图优先取 arXiv 源文件里的原图，失败才从 PDF 裁剪。裁剪后的清洗链：确定性规则 → 视觉模型判定紧凑框 → 全新上下文的子 agent 对照原图复核 → 提交。
   - 9 节摘要：Problem、Motivation、Contribution、Method、Dataset/Benchmark、Key Result、Ablation、Headline Numbers、Takeaway。每节有必要条目、备用条目和口播稿。
2. **组合代替模板**（§2.2.2 A1）。
   - 版式由四个正交维度拼成：栏布局、CSS 主题、标题带、扫码区。
   - 只有栏布局由硬规则决定（看 Method 图的形状），其余维度可复现地抽样。
   - 每个 section 必须带一种不同的视觉组件（`content_patterns.md` 列了 12 类）。
3. **分档填充循环**（§2.2.2 A2）。
   - 度量：`fullRatio = 内容高度 / 卡片高度`，用 `getBoundingClientRect` 测。
   - 五档及对应动作：EMPTY（<0.70）补备用内容；SPARSE（0.70–0.90）扩写；FULL（0.90–0.98）不动；SPILLAGE（0.98–1.10）压缩；OVERFLOW（>1.10）删除。SKILL.md 中 FULL 写作 0.90–1.00。
   - 防振荡：按测出的像素差 `needPx` 决定改动量；不重复已经过冲的动作；磁盘轮数计数器到上限就熔断，交付最好的一版并标为 degraded。
   - 门槛放宽到 90%，最后由渲染期扩展把行距撑到约 98%。
   - 图片下限：每张图至少在一个方向上占满卡片的 90%。
   - 退出条件：`check_poster.py slack --with-polish --strict` 返回 0。
4. **不整读、不整写**（A3）。海报 HTML 约 100 KB。测量结果附带偏离档位的那几个 section 的源码片段，agent 只就地编辑这些片段，避免上下文压缩和单轮输出上限。
5. **门禁**（§2.2.4、§2.3.3、§2.4.3、§2.5.3）。
   - 海报：deliverables 门禁要求四个文件齐全、未截断；最后有确定性的画布尺寸检查。原因是模型有时会以"其他检查都过了"为由跳过渲染。可选的 RRP 门禁要求留出的读者模型仍能从海报答题。
   - 视频：MP4 能播放、有音轨、时长在容差内，字幕、高亮提示和 PPTX 版面都要检查。
   - 博客：中英两版的图片、数字和术语要一致。
   - Reel：用无头浏览器实际操作交互。
6. **可编辑导出与对齐记录**（A5、§2.5.2）。
   - `html2pptx` 按 DOM 中的位置和样式生成原生 PPT 对象：文本框、可替换的图片、原生公式、形状。
   - `content_alignment.json` 把每个节 ID 映射到海报块、幻灯片、视频起止时间、字幕和博客段落。

## 它没做的（与 PaperHarness 的差异）

- **人工修改不读回。**
  - 论文：作者在 PowerPoint 里修改后，"re-export without re-running the fill loop"（§2.2.2）。
  - 代码：`html_to_pptx.py` 每次都新建 PPTX。
  - 作者承认 "when three artifacts are edited independently, their content and navigation can drift"（§1），但没有处理。
- **没有图元级 ID。** ID 只到节、图和论断这一级。视频幻灯片里另有供高亮用的对象锚点，但它们不用于跨修订追踪，也没有 diff。
- **不生成新图。** 海报的图都取自论文原图。
- **评测缺口。** 没有消融；评审模型与生成模型同家族；PaperQuiz 细节题得分低于所有自动基线。

## 对照 PaperHarness（2026-11-09）

- 海报检查：`POSTER_CHECKS` 有 11 项，只查溢出，不查填不满。
- 观察：检查结果不附带出问题片段的源码。
- 模板：只有一个 `poster.html`。
- 抽取层：没有共享抽取层（路线图第 4 项）。
- 借鉴方式待用户决定，见 grill 第 3 轮 Q6。
