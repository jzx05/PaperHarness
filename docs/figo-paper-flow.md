# `/figo-paper` 全链路

本文把 `/figo-paper` 从敲下命令到交付导出和报告的每一步串起来：谁调用谁、agent 能用哪些工具、依赖什么、每一步往 pack 里写了什么。它是总览，细节在各专题文档里，这里只链接，不重复：

- pi 扩展与协议：[pi.md](pi.md)；planner 与三条强制规则：[agents.md](agents.md)
- 分层、状态机、契约：[architecture.md](architecture.md)；决策理由：[design.md](design.md)
- 表示契约：[representation.md](representation.md)；draw.io：[drawio.md](drawio.md)
- 记忆：[memory.md](memory.md)；技能：[skills.md](skills.md)；检索：[retrieval.md](retrieval.md)；字体与公式：[fonts.md](fonts.md)

本文以代码为准（2026-11-24 对照 `figo/`、`pi/figo/`）。与其他文档不一致的地方列在文末。M3.5（图像模型 blueprint）和 M4（风格与视觉评审）已实现，等待一次确认过的真实运行。

## 1. 总览

```mermaid
flowchart TD
    U["/figo-paper (pi)"] --> X["pi/figo/index.ts: 启动 figo 子进程<br/>figo new|resume --planner pi"]
    X <-->|JSON-lines (fd 1 复制出的协议通道)| P["figo/planner/pi.py"]
    P --> R["figo/figure/pipeline.py: run()"]
    R --> A["A 建 pack 与抽取"]
    A --> B["B spec 会话 + 澄清 (agent)"]
    B -->|spec 冻结| C["C style 会话 (agent, 可选)"]
    C --> D["D blueprint 候选与选择 (harness + 用户)"]
    D --> E["E draw 会话: layout → 精修 (agent)"]
    E --> F["F 画布检查 + 硬门 (每次工具调用后)"]
    F -->|通过| G["G 视觉评审 (consult)"]
    G --> H["H 交付: PDF / PNG / draw.io + report.md"]
    H --> I["I 记忆合并 (仅通过)"]
```

`pipeline.run(pack, agent, renderer, stop_after_spec, stop_after_style, events, images)`（`figo/figure/pipeline.py:319`）按顺序执行：spec 会话，style 会话（可选），`make_blueprint`，`draw`，`deliver`，`learn`。每个阶段发 `stage` 事件：`run, spec, style, blueprint, deliver`。

三个 agent 会话（spec、style、draw）各是一次 `run_session`（`figo/session/runner.py`），在 pi 里各占一个 pi 会话，每次的提示词、工具清单和转录写进 `.figo/runs/<时间>-<phase>/`。blueprint 和交付是 harness 自己做的，没有 agent。

成功由硬门决定，不由 agent 的 `finish` 决定（[design.md](design.md) §8）。

## 2. 入口：pi 扩展（`pi/figo/`）

| 文件 | 作用 |
| --- | --- |
| `index.ts` | 注册 `figo-paper`（`:319`）、`figo-ask`（`:347`）、`figo-stop`（`:364`）；挂 pi 事件钩子 |
| `bridge.ts` | 以管道 stdio 启动 figo 子进程，收发 JSON-lines |
| `phase.ts` | 按 phase 换系统提示、限定当前 phase 的上下文 |
| `ui.ts` / `side.ts` | 对话框、侧问 |
| `commands.ts` / `catalog.ts` | 由 `figo commands` 生成 `/figo-<group>`，以及模型用的 `figo_command` 工具 |
| `jobs.ts` | 后台任务 |

`/figo-paper` 的分支：

1. 无参数：`pickInput`，选一个已有 pack 续跑，或输入论文 / 想法。
2. 参数是含 `pack.json` 的目录：先切到 `pack.json` 里记录的 `pi_session`，再运行 `figo resume <path> --planner pi`。
3. 其他：`figo new <input> [选项] --planner pi`。

figo 可执行文件的查找顺序：环境变量 `FIGO_BIN`，`.venv/bin/figo`，PATH 里的 `figo`。pi 固定 1.6.0，`figo doctor` 会检查版本。

pi 事件和它们做的事：

| pi 事件 | 作用 |
| --- | --- |
| `before_agent_start` | 换成该 phase 的系统提示 |
| `context` | 只保留当前 phase 的消息 |
| `tool_call` | 调 figo 的 `guard`，按路径策略放行或拒绝读写 |
| `tool_result` | 调 `after_edit`：pi 自己的写/改 `figure.svg` 后重新捕获 |
| `agent_before_settle` | 调 `before_stop`：硬门没过就把发现退回给 agent |
| `agent_settled` | 结束 phase |
| `session_start` / `session_shutdown` | 暂停与续跑（`figo-task` 条目） |

扩展用 `setActiveTools` 只启用该 phase 的 figo 工具，加上 pi 自带的 `read / ls / find / grep / write / edit`，并把每个 figo 工具以 figo 给的 JSON Schema 注册成 pi 工具。

## 3. Python 侧与协议（`figo/planner/pi.py`）

CLI 入口是 `figo/cli/groups/figure.py` 的 `_run`（`:222`）。`--planner pi` 在 stdin 是终端时被拒绝（它只能作为 pi 的子进程）。

线格式：每行一个 JSON。请求 `{"id","method","params"}`，回复 `{"id","result"}` 或 `{"id","error"}`；通知 `{"method","params"}`。`connect()` 把 fd 1 复制出来当协议通道，再把 fd 1 指向 stderr，这样误打印的内容不会破坏协议流。

figo → pi：

| 方法 | 内容 |
| --- | --- |
| `session`（请求） | `phase, cwd, system_prompt, user_message, allow_bash, tools[{name,description,input_schema}]`；回复是统计（模型、轮数、费用、`session_file`、错误），在 agent 停下且硬门允许后才返回 |
| `ask`（请求） | 一个 `Question`；回复 `{"option":i,"default":bool}` 或 `{"text"}`；由 `BridgeAsker` 实现 |
| `consult`（请求） | `{prompt, files[{name, base64}]}`；pi 当前选中的模型回一段文字；视觉评审用它 |
| `event`（通知） | `stage, drawing, candidate, candidates, blueprint, session, result` |
| `summary`（通知） | 运行结束的摘要 |

pi → figo（仅会话期间，由 `_handlers(toolkit)` 应答）：`call_tool`（`toolkit.execute_tool`）、`guard`（`guard_read` / `guard_edit`）、`after_edit`（`toolkit.after_edit`）、`before_stop`（`toolkit.before_stop`）。

planner 清单在 `figo/planner/registry.py`：`pi`（默认）和 `scripted`（离线重放，没有视觉评审，因为只有 `PiPlanner` 提供 consultant）。共享运行时在 `figo/planner/runtime.py`（`recorded_session`）。

## 4. 各阶段

### A. 建 pack 与抽取

- 代码：`pipeline.create_pack`、`_extract`；`figo/pack.py`（`Pack`、路径、冻结、历史）；`figo/sources/`（`inputs.py` 的 `classify_input`，`acquire.py`，`arxiv.py`，`paper.py`，`latex.py`，`latex_input.py`，`tex_project.py`，`authors.py`，`figures.py`）。
- agent 工具：无，全是 harness。
- 依赖：PyMuPDF 和 pymupdf4llm（`pdf` extra，PDF 文本、页图、遮罩），pylatexenc（`latex` extra，LaTeX 章节、公式、作者），httpx（arXiv），Playwright/Chromium（把 LaTeX 里的图渲染进 `extracted/figures`）。
- 写入：`input/paper.pdf` 或 `idea.md`、`input/sketch.png`；`extracted/{sections.json, paper.md, pages/pNN.png, figures/figNN.png}`；`references/`（`--ref`）；`pack.json`。评测运行会先把原方法图从 PDF 里遮掉再入 pack。
- 抽取后冻结。带 `--spec` 时 `adopt_user_spec` 立刻冻结用户给的 spec，不跑 spec 会话。

### B. spec 会话与澄清

- 代码：`figo/figure/spec_tools.py`（`SpecTools`）、`spec.py`（`FigureSpec`）、`intent.py`（`Question`、`Answer`、`Brief`、`Asker`、`DefaultAsker`）、`prompts.py`（`spec_prompts`）、`figo/skills/__init__.py`。
- 工具（以注册为准）：
  - 论文：`paper_outline`、`read_paper`（`sources/paper.py`）
  - 文件：`read_text_file`、`write_text_file`、`list_dir`、`view_image`（`tools/common.py`，由 `Toolkit` 基类加入）
  - `read_skill`、`finish`
  - `submit_spec`
  - `use_paper_figure`：仅 `--sketch-figure`
  - `ask_user`、`confirm_brief`：仅存在 asker 时（没有 `--no-ask`）
- 技能（本阶段列出）：`intent`、`image-prompt`、四个 `layout-*`、四个 `style-*`。
- 输入：论文章节与页图、草图、`ImageSettings`（spec 要为几个版式方向写图像提示）。
- 写入：`notes/questions.json`（agent 写）；`input/brief.json`（每答一题追加，续跑从第一个未答的开始）；`notes/brief.md`（用户确认的摘要）；`figure_spec.json`（冻结后只读，哈希记进 `pack.json`）。
- `stop_after_spec`：运行在此暂停，用户可改 spec，`resume` 时采纳；采纳改动过的 spec 会删除 blueprint、layout 和 `figure.svg`。
- 门：spec 冻结即通过（`SpecTools.verdict`）。

### C. style 会话（可选）

- 仅当库里有可用图且某方向还没有集合时运行（`write_style`）。
- 代码：`style_tools.py`（`StyleTools`）、`exemplars.py`（`StyleTools`、`Induction`、`StyleContract`）、`figo/library/*`、`style.py`。
- 工具：`find_exemplars`、`view_exemplar`、`compare_exemplars`、`induce_style`，加 `read_skill`（`induce-style`、`read-exemplar`）、基础文件工具和 `finish`。文件访问只读、没有可写根；`induce_style` 把每个方向的集合复制进 `exemplars/`。
- `induce_style` 的入参形状：`sets[i] = {direction, ids, contract{palette, vocabulary, richness, finish, lines_and_text}}`。风格会话的提示词里带 `preferences.md`，契约与它一致。
- 写入：`exemplars/`、`exemplars.json`、`analysis.md`。
- 风格会话结束后、blueprint 之前（`pipeline.run` 调 `choose_references`，不是 agent 的工具）：每个方向问用户一次，从这一组 6 张里选 1 张作参考图，或选 “None: no reference image”（选项多于 agent 提问的 4 个上限，所以 `Question` 放宽到 9 个，agent 写的问题仍限 4 个）。推荐项是被契约条目引用最多的那张；没有 asker（`--no-ask`）取推荐项。结果存进 `exemplars.json` 的 `reference`（文件名或 null），续跑不再问，重新 `induce_style` 会清掉。
- 门：每个方向都有集合即通过。
- 依赖：pyarrow、Pillow、NumPy（`library` extra）。
- 图像请求里风格输入的优先级（`style.py`）：`references/`（`--ref`）→ 收藏 `<home>/preferences/*.png` → `--style-preset`（`figo/figure/styles.toml`）→ 默认外观 `figo/figure/image_look.md`（只在没有任何风格输入时才加进系统提示）。每个方向若有集合，则把它的契约文字和用户选的那 1 张参考图（长边缩到 1600 px；用户选了“不选”就不带图）一起送给图像模型。

### D. blueprint 候选与选择

- 无 agent 工具，是 harness 加用户对话。
- 代码：`figo/figure/blueprint.py`（`make_candidates`、`screen`、`_edit`、`_redraw`、`choose_blueprint`、`compose_prompt`）；`figo/imagegen.py`（`generate_image`、`ImageSettings`；OpenAI 兼容 `/images/generations` 与 `/images/edits`，Gemini `generateContent`；`config.toml` 的 `[[image.models]]`、`[[image.fallbacks]]`）；`figo/ocr.py`（RapidOCR，进程内加锁）。
- 过程：每个方向 × 每个模型并行出图（`ThreadPoolExecutor`，一次重试）；事件 `drawing`、`candidate`、`candidates`、`blueprint`。OCR 筛选把每张候选的文字与 spec 标签比较、列出多余文字，只标注、不淘汰。`choose_blueprint` 通过 `Asker` 让用户从前 4 张里选、输入反馈（对所选做图像编辑）、或选择重画。没有 asker 时取筛选后最好的一张（`chosen_by: default`）。
- 一次请求的完整输入（系统提示、五层用户提示、参考图）：[image-prompt-input.md](image-prompt-input.md)。
- 依赖：httpx、图像模型接口（gpt-image 或 Gemini，key 在 `config.toml`）、`blueprint` extra（rapidocr、onnxruntime、OpenCV、Pillow、NumPy）。
- 写入：`blueprint/candidates/<name>.{png,txt,json}`（图、发出的完整提示、来源与 OCR）、`blueprint/blueprint.png`、`blueprint/ocr.json`；`pack.json` 里的轮次、所选、`chosen_by`。

### E. draw 会话：layout，然后精修

- 代码：`pipeline.draw`、`toolkit.py`（`FigureToolkit`、`capture`、`verdict`）、`layout_tools.py`、`canvas_tools.py`、`object_tools.py`、`layout.py`、`measure.py`、`compile.py`、`ops.py`、`asset_tools.py`、`figo/assets/*`、`prompts.py`（`draw_prompts`）、指南 `guides/figure_style.md` 与 `guides/svg_conventions.md`、模板 `templates/blank.svg`。
- 工具：
  - 基础：`read_text_file`、`write_text_file`、`list_dir`、`view_image`、`finish`、`read_skill`
  - 画布：`render`、`restore_revision`、`view_revision`、`inspect_objects`、`diff_revisions`（后三个只读）
  - 编辑：`set_attributes`、`place_formulas`
  - 素材：`find_icons`、`place_icon`、`place_crop`、`generate_asset`
  - 评审：`answer_review`
  - layout（仅当 `blueprint/blueprint.png` 存在）：`read_blueprint`、`preview_layout`、`submit_layout`
  - 细看（同样仅当有蓝本，只读）：`compare_region`、`measure_region`
  - 零件（同样仅当有蓝本）：`trace_part`（网格、叠层、圆柱，量完画成矢量；`layout.json` 的 `parts` 漏了的用它补）
  - `read_memory`（仅当有匹配的记忆记录）
  - `paper_outline`、`read_paper`（论文在时）
  - pi 自带的 `read / write / edit` 也能用，但被路径策略限制
- 技能：`layout-*`、`place-icons`、`trace-blueprint`、`write-memory`。
- 第 1 步，layout：agent 用 `read_blueprint`（缩放、取区域内的 OCR 行）看图，写 `layout.json`，用 `preview_layout` 检查，`submit_layout` 提交。`submit_layout` 对照 spec 校验并冻结 layout，从像素测量样式（`measure.py` → `blueprint/style.json`），并确定性地编译出第一版 `figure.svg`（`compile.py`）；blueprint 裁片写到 `assets/blueprint/`。
- 第 2 步，精修：`ensure_source` 装字体（`fonts/`），按 spec 的宽高比从模板起 `figure.svg`。之后每次工具调用或编辑后 `capture()` 做解析、渲染测量、检查，把未通过项反馈给 agent（见 F）。
- 公式：`place_formulas` 用 XeLaTeX + dvisvgm 排版（`figo/fonts/texrender.py`，`tex_available`），缓存在 `assets/tex/`，门检查每个公式都已渲染。
- 图标和图片：`find_icons` / `place_icon` 用精选图标库；`generate_asset` 调第一个图像模型，写 `assets/generated/`；`place_crop` 从 blueprint 裁剪。所有嵌入的图片登记在 `assets/provenance.json`，门要求有这条记录。
- 路径策略（`FileAccess`，`tools/common.py`）：agent 只能写 `figure.svg`、`assets/`、`notes/`，以及冻结前的 spec 和 layout。
- 记忆草稿放 `inbox`。

### F. 画布检查与硬门

每次 `capture()` 产出一个修订 `.figo/revisions/rNNN/`：`figure.svg` 源码、`render.png`、`overlay.png`（标 ID 框）、`compare.png`（blueprint 与渲染并排）、`scene.json`、`report.json`，通过后还有 `print.pdf`、`export.json`。

- 渲染与测量：Playwright + Chromium（`figo/canvas/render.py`）；解析在 `canvas/svg.py`、`scene.py`。
- 检查在 `figo/canvas/checks.py`，`GATE_CLASSES = ("coverage","layout","size","assets","export")`。layout 类包括 `canvas_defined`、`duplicate_ids`、`semantic_ids`、`unknown_roles`、`annotation_coverage`、`edge_references`、`node_overlap`、`text_overflow`、`text_collision`、`edge_anchors`、`group_containment`、`canvas_bounds`、`edge_crosses_node`、`edge_crosses_text`、`edge_label_overlap`、`edge_crossing`、`edge_group_reentry`、`edge_crosses_image`、`text_over_image`、`image_order`；assets 类有 `missing_assets`。
- `figo/figure/gate.py`：`spec_coverage`（coverage）、`aspect_ratio`（size）、`blueprint_regions` 与 `blueprint_fidelity`（layout，警告）；`judge` 再加上导出发现、冻结文件完整性、公式发现和图片来源。导出检查把源码用 Chromium 打印成 PDF，再用 PyMuPDF 检查。
- 拒绝：`Toolkit.stop_decision`、`before_stop`、`finish`（`tools/toolkit.py`）。`MAX_GATE_REFUSALS = 3`，`finish` 与 pi 的 `agent_before_settle` 共用；用完后 agent 可以停下，pack 以 `needs_decision` 结束。

### G. 视觉评审（M4，待真实运行确认）

- 代码：`figo/figure/review.py`（`Review`、`ConsultReviewer`、`answer_review`、`MAX_REVIEW_ROUNDS = 3`、`MAX_POINTS = 6`）。由 `FigureToolkit.critique`（`toolkit.py:396`）调用，`Toolkit._critique_passed` 在产物已通过硬门后触发，无论 agent 调 `finish` 还是自己停下。
- 评审者是经 pi 发出的一次全新 `consult`（pi 当前选中的模型），只看最新渲染和 spec，看不到 blueprint、历史和 SVG。
- 只有重要意见退回 agent，agent 用 `answer_review` 回复（已修，或带理由拒绝）；次要意见进报告。轮次存在 `pack.review_rounds`（`pack.json`）。`scripted` 下没有评审。

### H. 交付与导出

`pipeline.deliver` → `figo/figure/export.py`（`export_figure`、`slim_revisions`、`copy_into_project`）→ `figo/figure/report.py::write_report`。

| 产物 | 来源 |
| --- | --- |
| `exports/figure.pdf` | 门的 `print.pdf`（Chromium 打印）的副本 |
| `exports/figure.png` | 2 倍渲染（`EXPORT_SCALE`） |
| `exports/figure.drawio` | `drawio.py::to_drawio`，由 SVG 和浏览器实测几何生成（`drawio_style.py`）；`drawio_engine.py` + `drawio_engine.js` 在 Chromium 里跑 `vendor/drawio/` 里固定 SHA 的 draw.io 查看器，挂边标签（`attach_labels`）并量公式（`fit_formulas`）；`drawio_check.py::check_drawio` 把 draw.io 渲染与图比对（`regions.py`），差异只是警告（`drawio_warnings`），不影响门 |
| PPTX | 未实现（M7，计划用 python-pptx） |

结果写在 `pack.json`：`status`（`passed` 或 `needs_decision`）、`revision`、`verdict`、`exports`、`copied_to`。通过且给了 `--copy-to` 时按后缀复制进论文工程。之后修剪修订图，只留第一个、最后一个、layout 编译那个、被评审的和被交付的。`figo decide` 记录用户的 `accept` / `reject`（accept 时复制），并重写报告。

`report.md` 由 `pack.json`、spec 和候选记录重建：5 个门类的判定、spec、与草图的差异、blueprint 与候选、评审意见、素材、问题、会话。

### I. 记忆合并

仅当门通过且 `AgentOptions.learns` 为真。评测运行用冻结的只读记忆副本，不学习。`figo/memory/learn.py::learn(MemoryStore(memory_dir()), pack, renderer)`（另有 `store.py`、`evidence.py`、`inbox.py`、`keys.py`、`lifecycle.py`、`verify.py`、`tools.py`）：把修订里的修复当证据合并，合并本次的 layout 家族和论文的任务记录，再处理 agent 的 inbox 草稿（已有记录保留原文，不同的草稿进 `memory/archive/`），最后重新数各记录的等级。draw 会话通过 `read_memory` 和 `memory_section`（由 `memory.tools.select` 选择）读取记忆。

## 5. 外部依赖总表

| 依赖 | 用在哪 | 安装方式 |
| --- | --- | --- |
| pi 1.6.0 | 前端、规划与评审模型 | `pi/` 下 npm |
| Playwright + Chromium | 渲染、测量、PDF 打印、draw.io 查看器、LaTeX 图渲染 | `render` extra |
| PyMuPDF、pymupdf4llm | PDF 文本、页图、遮罩；门的 PDF 检查 | `pdf` extra |
| pylatexenc | LaTeX 工程读取 | `latex` extra |
| RapidOCR、onnxruntime、OpenCV、Pillow、NumPy | blueprint OCR、像素测量 | `blueprint` extra |
| pyarrow（加 Pillow、NumPy） | 范例库导入与读取 | `library` extra |
| httpx | arXiv 与图像接口 | 核心 |
| 图像模型接口 | blueprint 候选；`generate_asset` | gpt-image（OpenAI 兼容）或 Gemini，key 在 `config.toml` |
| XeLaTeX + dvisvgm | 公式 | 系统，可选 |
| `vendor/drawio/` | draw.io 导出检查 | 仓库内，固定 SHA |
| python-pptx | 未使用（M7 计划） | 未安装 |

## 6. pack 目录产物对照

```
input/        paper.pdf | idea.md, sketch.png, brief.json            A, B
extracted/    sections.json, paper.md, pages/, figures/              A
references/   --ref 的风格参考图                                      A
notes/        questions.json, brief.md                               B
figure_spec.json                                                     B（冻结）
exemplars/    exemplars.json, analysis.md, 各方向集合                  C
blueprint/    candidates/, blueprint.png, ocr.json, style.json       D, E
layout.json                                                          E（冻结）
figure.svg                                                           E
assets/       blueprint/, generated/, tex/, provenance.json          E
exports/      figure.pdf, figure.png, figure.drawio                  H
report.md                                                            H
pack.json                                                            全程
.figo/        revisions/rNNN/, runs/<时间>-<phase>/, figo.log         全程
```

状态机：`new` → `spec_ready` → `passed` 或 `needs_decision` → `accepted` 或 `rejected`（见 [architecture.md](architecture.md)）。

## 7. 本文不覆盖

`/figo-<group>` 其他命令（`pack`、`Imager`、`icons`、`memory`、`batch`、`eval`、`library`、`doctor`，见 [pi.md](pi.md)）、`figo eval` 评测、`figo icons build`、`pi/voice` 听写扩展。

## 8. 文档与代码的分歧

以代码为准，下列各处未改动其他文档：

1. `CLAUDE.md` 和 `AGENTS.md`（第 5 行）说导出 PDF、PNG 和 PPTX。代码里没有 PPTX（`figo/` 里没有，`pyproject.toml` 没有 python-pptx），`docs/roadmap.md` M7 和 `README.md` 都标"未开始"。当前实际导出是 PDF、PNG、draw.io。
2. `docs/architecture.md`「一次运行的执行过程」没有写 style 会话、视觉评审和记忆合并。
3. `docs/architecture.md` 的 pack 目录树漏了 `references/` 和 `exemplars/`，`pack.py` 定义了两者。
