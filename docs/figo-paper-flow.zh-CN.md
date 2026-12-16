# `/figo-paper` 全链路

本文把 `/figo-paper` 从敲下命令到交付蓝本和报告的每一步串起来：谁调用谁、agent 能用哪些工具、依赖什么、每一步往 pack 里写了什么。它是总览，细节在各专题文档里，这里只链接，不重复：

- pi 扩展与协议：[pi.md](pi.zh-CN.md)；planner 与三条强制规则：[agents.md](agents.zh-CN.md)
- 分层、状态机、契约：[architecture.md](architecture.zh-CN.md)；决策理由：[design.md](design.zh-CN.md)
- 表示契约：[representation.md](representation.zh-CN.md)；转 SVG 与编辑：[edit.md](edit.zh-CN.md)
- 技能：[skills.md](skills.zh-CN.md)；检索：[retrieval.md](retrieval.zh-CN.md)；字体与公式：[fonts.md](fonts.zh-CN.md)

> **2026-11-26 调整：** `/figo-paper` 现在停在选定的 blueprint，`result.status` 是 `blueprint_ready`，只写蓝本报告，不再运行 draw、视觉评审或 SVG/PDF/draw.io 交付。paper 项目在 `packs/paper/<paper>/`，里面有 `project.json`、共享的 `input/` 和 `extracted/`，以及 `figures/fig-method/`。可编辑 SVG 统一由 `/figo-edit <project>` 的 `reconstruct` 生成，自动读取 `context/`；那条路径的门槛、精修和导出见 [edit.md](edit.zh-CN.md)。

本文以代码为准（2026-11-26 对照 `figo/`、`pi/figo/`）。M3.5（图像模型 blueprint）和 M4（风格与视觉评审）已实现；paper 线只用 M3.5 和风格输入，视觉评审留给旧 draw 路径和 `reconstruct`。

## 1. 总览

```mermaid
flowchart TD
    U["/figo-paper (pi)"] --> X["pi/figo/index.ts: 启动 figo 子进程<br/>figo new|resume"]
    X <-->|JSON-lines (fd 1 复制出的协议通道)| P["figo/planner/pi.py"]
    P --> R["figo/figure/pipeline.py: run()"]
    R --> A["A 建项目、figure pack 与抽取"]
    A --> B["B spec 会话 + 澄清 (agent)"]
    B -->|spec 冻结| C["C style 会话 (agent, 可选)"]
    C --> D["D blueprint 候选与选择 (harness + 用户)"]
    D --> E["E 蓝本交付: report.md，status = blueprint_ready"]
    E -.->|之后由用户运行| F["/figo-edit <project>: reconstruct → 可编辑 SVG"]
```

`pipeline.run(pack, agent, renderer, stop_after_spec, stop_after_style, stop_after_candidates, events, images)` 按顺序执行：准备、spec 会话、style 会话（可选）、每个方向选参考图、`make_blueprint`、`deliver_blueprint`。阶段事件是 `prepare, spec, style, blueprint, deliver`。paper 线没有 draw 会话。

`run` 在 spec 没冻结、`stop_after_spec`、style 未集齐每个方向、`stop_after_style`、`stop_after_candidates`（候选图画完就停，下次运行直接让人选，不重画）或没有选出蓝本时提前返回；其余情况在 `deliver_blueprint` 后返回 `blueprint_ready`。

两个 agent 会话（spec、style）各是一次 `run_session`（`figo/session/runner.py`），在 pi 里各占一个 pi 会话，每次的提示词、工具清单和转录写进 `.figo/runs/<时间>-<phase>/`。blueprint 和交付是 harness 自己做的，没有 agent。`spec` 和 `style` 的 `finish` 不是成功标准：spec 要冻结，style 要覆盖每个方向；蓝本要由用户选定或按推荐选出。

## 2. 入口：pi 扩展（`pi/figo/`）

| 文件 | 作用 |
| --- | --- |
| `index.ts` | 注册 `figo-paper`、`figo-edit`、`figo-poster`、`figo-ask`、`figo-stop` 等启动和控制任务的命令 |
| `task.ts` | 任务本身：figo 子进程的请求和通知、注册工具、状态行、标题、通知 |
| `rules.ts` | 挂 pi 事件钩子：guard、after_edit、before_stop，按 phase 换系统提示和上下文 |
| `pack-commands.ts` | `figo-status`、`figo-view`、`figo-export`、`figo-revise`、`figo-history` |
| `bridge.ts` | 以管道 stdio 启动 figo 子进程，收发 JSON-lines |
| `phase.ts` | 一个 phase 的状态：开始时间、花费、能否结束 |
| `ui.ts` / `side.ts` | 对话框、侧问 |
| `commands.ts` / `catalog.ts` | 由 `figo commands` 生成 `/figo-<group>`，以及模型用的 `figo_command` 工具 |
| `jobs.ts` | 后台任务 |

`/figo-paper` 的分支：

1. 无参数：`pickInput`，选一个已有 pack 续跑，或输入论文 / 想法。
2. 参数是含 `pack.json` 的 figure pack 目录：先切到 `pack.json` 里记录的 `pi_session`，再运行 `figo resume <path>`。
3. 其他：`figo new <input> [选项]`。输入可以是已有项目根（含 `project.json`）加 `--figure "名称"`，这时给项目加一张图，而不是新开项目。

项目根（含 `project.json`、没有 `pack.json`）不是 `/figo-paper` 的续跑输入；蓝本做完后用 `/figo-edit <project>`。加第二张图用 `/figo-paper packs/paper/<项目> --figure "名称"`，复用项目根的论文和 `extracted/`。`/figo-status`、`/figo-view` 等选择器用的 `choosePack` 接受项目根，并会转到它的当前 figure。

figo 可执行文件的查找顺序：环境变量 `FIGO_BIN`，`.venv/bin/figo`，PATH 里的 `figo`。pi 固定 1.10.0，`figo doctor` 会检查版本。

pi 事件和它们做的事：

| pi 事件 | 作用 |
| --- | --- |
| `before_agent_start` | 换成该 phase 的系统提示 |
| `context` | 只保留当前 phase 的消息 |
| `tool_call` | 调 figo 的 `guard`，按路径策略放行或拒绝读写 |
| `tool_result` | 调 `after_edit`：pi 自己的写/改产物后重新捕获（draw/reconstruct 路径） |
| `agent_before_settle` | 调 `before_stop`：硬门没过就把发现退回给 agent（draw/reconstruct 路径） |
| `agent_settled` | 结束 phase |
| `session_start` / `session_shutdown` | 暂停与续跑（`figo-task` 条目） |

扩展用 `setActiveTools` 只启用该 phase 的 figo 工具，加上 pi 自带的 `read / ls / find / grep / write / edit`，并把每个 figo 工具以 figo 给的 JSON Schema 注册成 pi 工具。

## 3. Python 侧与协议（`figo/planner/pi.py`）

CLI 入口是 `figo/cli/groups/figure.py` 的 `_run`。它在 stdin 是终端时被拒绝（这几个命令只能作为 pi 的子进程运行）。

线格式：每行一个 JSON。请求 `{"id","method","params"}`，回复 `{"id","result"}` 或 `{"id","error"}`；通知 `{"method","params"}`。`connect()` 把 fd 1 复制出来当协议通道，再把 fd 1 指向 stderr，这样误打印的内容不会破坏协议流。

figo → pi：

| 方法 | 内容 |
| --- | --- |
| `session`（请求） | `phase, cwd, system_prompt, user_message, allow_bash, tools[{name,description,input_schema}]`；回复是统计（模型、轮数、费用、`session_file`、错误），在 agent 停下且硬门允许后才返回 |
| `ask`（请求） | 一个 `Question`；回复 `{"option":i,"default":bool}` 或 `{"text"}`；由 `BridgeAsker` 实现 |
| `consult`（请求） | `{prompt, files[{name, base64}]}`；pi 当前选中的模型回一段文字；`/figo-edit` 的看图门槛用它，paper 线不用 |
| `event`（通知） | `stage, drawing, candidate, candidates, blueprint, session, result` |
| `summary`（通知） | 运行结束的摘要 |

pi → figo（仅会话期间，由 `_handlers(toolkit)` 应答）：`call_tool`（`toolkit.execute_tool`）、`guard`（`guard_read` / `guard_edit`）、`after_edit`（`toolkit.after_edit`）、`before_stop`（`toolkit.before_stop`）。

planner 只有 `pi`（`figo/planner/pi.py`）；`build_planner` 直接构造 `PiPlanner`，没有注册表。共享运行时在 `figo/planner/transcript.py`（`recorded_session`）。

## 4. 各阶段

### A. 建项目、figure pack 与抽取

- 代码：`pipeline.create_pack`、`_extract`；`figo/figure/pack.py`（`Project`、`Pack`、路径、冻结、历史）；`figo/sources/`（`inputs.py` 的 `classify_input`，`acquire.py`，`arxiv.py`，`paper.py`，`latex.py`，`latex_pack.py`，`tex_project.py`，`authors.py`，`figures.py`）。
- agent 工具：无，全是 harness。
- 依赖：PyMuPDF 和 pymupdf4llm（`pdf` extra，PDF 文本、页图、遮罩），pylatexenc（`latex` extra，LaTeX 章节、公式、作者），httpx（arXiv），Playwright/Chromium（把 LaTeX 里的图渲染进 `extracted/figures`）。
- 过程：先判断输入是什么、把它读完（下载、解包、解析 LaTeX 都在这一步，失败时还没有项目目录，不留残缺），再在 `packs/paper/` 下新建 `packs/paper/<paper-slug>/`，写 `project.json`，创建项目根的 `input/`、`extracted/`，并在 `figures/fig-method/` 建第一张图的 pack。PDF 按章节抽出文字，每页渲染成图片，写入项目根的 `extracted/`；遮挡运行（`figo new --mask`）先把被遮的区域（例如论文自己的方法图）从 PDF 里删掉（文字、图片、线条一起），素材包里只留删过的副本。LaTeX 工程（和有源码的 arXiv 论文）的文字来自 LaTeX，数学保留成 `$...$`，每张图渲染进 `extracted/figures/`（遮挡运行除外）；它没有 PDF 时没有页面图片。抽取只做一次，之后冻结。
- 写入：项目根的 `project.json`、`input/paper.pdf` 或 `idea.md`、`extracted/{sections.json, paper.md, pages/pNN.png, figures/figNN.png}`；当前 figure 的 `input/sketch.png`、`input/brief.json`、`references/`（`--ref`）和 `pack.json`（里面的 `project` 指向项目根）。遮挡运行会先把被遮的区域从 PDF 里遮掉再入 pack。
- 项目根的论文和抽取由所有 figure 共享；figure pack 的 `extracted/` 是指向项目根 `extracted/` 的符号链接，`input/` 只放这张图自己的 sketch 和 brief。
- 加第二张图：`add_figure(project, figure=...)` 读取项目根已有的 `sections.json`，不重新获取或抽取，只新建 `figures/fig-<slug>/`；`figure_id` 冲突时加数字后缀。新 figure 成为项目当前 figure。
- 带 `--spec` 时 `adopt_user_spec` 立刻冻结用户给的 spec，不跑 spec 会话。

### B. spec 会话与澄清

- 代码：`figo/figure/spec_tools.py`（`SpecTools`）、`spec.py`（`FigureSpec`）、`figo/ask.py`（`Question`、`Answer`、`Brief`、`Asker`、`DefaultAsker`）、`prompts.py`（`spec_prompts`）、`figo/skills/__init__.py`。
- 工具（以注册为准）：
  - 论文：`paper_outline`、`read_paper`（`sources/paper.py`）
  - 文件：`read_text_file`、`write_text_file`、`list_dir`、`view_image`（`tools/file_tools.py`，由 `Toolkit` 基类加入）
  - `read_skill`、`finish`
  - `submit_spec`
  - `use_paper_figure`：仅 `--sketch-figure`
  - `ask_user`、`confirm_brief`：仅存在 asker 时（没有 `--no-ask`）
- 技能（本阶段列出）：`intent`、`image-prompt`、四个 `layout-*`、四个 `style-*`。
- 输入：论文章节与页图、草图、`ImageSettings`（spec 要为每个版式方向写图像提示）。
- 写入：`notes/questions.json`（agent 写）；`input/brief.json`（每答一题追加，续跑从第一个未答的开始）；`notes/brief.md`（用户确认的摘要）；`figure_spec.json`（冻结后只读，哈希记进 `pack.json`）。
- `stop_after_spec`：运行在此暂停（`spec_ready`），用户可改 spec，`resume` 时采纳；采纳改动过的 spec 会删除 figure 的 blueprint、layout 和 `figure.svg`（编辑包里的旧重建产物不会自动删除）。
- 门：spec 冻结即通过（`SpecTools.verdict`）；冻结后 `pack.status` 为 `spec_ready`。

### C. style 会话（可选）

- 仅当库里有可用图且某方向还没有集合时运行（`write_style`）。
- 代码：`style_tools.py`（`StyleTools`）、`exemplars.py`（`Induction`、`StyleContract`）、`figo/library/*`、`style.py`。
- 工具：`find_exemplars`、`view_exemplar`、`compare_exemplars`、`induce_style`，加 `read_skill`（`induce-style`、`read-exemplar`）、基础文件工具和 `finish`。文件访问只读、没有可写根；`induce_style` 把每个方向的集合复制进 `exemplars/`。
- `induce_style` 的入参形状：`sets[i] = {direction, ids, contract{palette, richness, finish, lines_and_text}}`（画法词汇 vocabulary 2026-11-29 删除：方向提示已写每个部件画成什么）。风格会话的提示词里带 `preferences.md`，契约与它一致；`preferences.md` 有配色时，契约的 palette 只存在 pack 里，不发给生图模型。
- 写入：`exemplars/`、`exemplars.json`、`analysis.md`。
- 风格会话结束后、blueprint 之前（`pipeline.run` 调 `choose_references`，不是 agent 的工具）：每个方向问用户一次，从这一组 5 张里选 1 张作参考图，或选 “None: no reference image”（选项多于 agent 提问的 4 个上限，所以 `Question` 放宽到 9 个，agent 写的问题仍限 4 个）。推荐项是被契约条目引用最多的那张；没有 asker（`--no-ask`）取推荐项。结果存进 `exemplars.json` 的 `reference`（文件名或 null），续跑不再问，重新 `induce_style` 会清掉。
- 门：每个方向都有集合即通过。
- 依赖：pyarrow、Pillow、NumPy（`library` extra）。
- 图像请求里风格输入的优先级（`style.py`）：`references/`（`--ref`）→ 收藏 `<home>/preferences/*.png` → `--style-preset`（`figo/figure/styles.toml`）→ 默认外观 `figo/figure/guides/image_look.md`（只要没有图片决定风格就加进系统提示；`preferences.md`、`--style` 和内置风格优先于它，共享风格只作补充）。每个方向若有集合，则把它的契约文字和用户选的那 1 张参考图（长边缩到 1600 px；用户选了“不选”就不带图）一起送给图像模型。

### D. blueprint 候选与选择

- 无 agent 工具，是 harness 加用户对话。
- 代码：`figo/figure/blueprint.py`（`make_candidates`、`screen`、`_edit`、`_redraw`、`choose_blueprint`、`compose_prompt`）；`figo/imagegen.py`（`generate_image`、`ImageSettings`；OpenAI 兼容 `/images/generations` 与 `/images/edits`，Gemini `generateContent`；`config.toml` 的 `[[image.models]]`、`[[image.fallbacks]]`）；`figo/ocr.py`（RapidOCR，进程内加锁）。
- 过程：每个方向 × 每个模型并行出图（`ThreadPoolExecutor`，一次重试）；事件 `drawing`、`candidate`、`candidates`、`blueprint`。用户提示只含方向 prose、风格层和优先级，不再追加 STRUCTURE；组件和连接留在 `figure_spec.json`，供后面的 SVG 重建和门槛使用。OCR 筛选把每张候选的文字与 spec 标签比较、列出多余文字，只标注、不淘汰。`choose_blueprint` 通过 `Asker` 让用户从前 4 张里选、输入反馈（对所选做图像编辑）、或选择重画。没有 asker 时取筛选后最好的一张（`chosen_by: default`）。
- 一次请求的完整输入（系统提示、五层用户提示、参考图）：[image-prompt-input.md](image-prompt-input.zh-CN.md)。
- 依赖：httpx、图像模型接口（gpt-image 或 Gemini，key 在 `config.toml`）、`blueprint` extra（rapidocr、onnxruntime、OpenCV、Pillow、NumPy）。
- 写入：`blueprint/candidates/<name>.{png,txt,json}`（图、发出的完整提示、来源与 OCR）、`blueprint/blueprint.png`、`blueprint/ocr.json`；`pack.json` 里的轮次、所选、`chosen_by`。

### E. 蓝本交付

- 代码：`pipeline.deliver_blueprint`、`report.write_blueprint_report`。
- 过程：`make_blueprint` 选定后，`deliver_blueprint` 把结果写进 `pack.json` 的 `result`：
  `status: "blueprint_ready"`、`blueprint`（候选名）、`image: "blueprint/blueprint.png"`、`verdict: null`、`exports: []`、`delivered_at`。
- 报告：`report.md` 由 `pack.json` 和 spec 重建，含蓝本图、选中的候选和 OCR 筛选、候选表、问题、brief 摘要、风格、spec、会话，以及下一命令 `/figo-edit "<project>"`。报告里会写明“只做到蓝本，没有生成 SVG”。
- 没有硬门槛、视觉评审、PDF/PNG/draw.io 导出；`pack.status` 变成 `blueprint_ready`，`figo new`/`figo resume` 的退出码按成功处理。
- 一张候选都画不出来时 `BlueprintError` 直接报错，不写 `blueprint_ready`。

### F. 转到 SVG

`/figo-paper` 到此为止。之后对项目运行：

```bash
/figo-edit "<project>"
```

`/figo-edit` 接受项目根、figure pack 或图片/编辑包。给项目根时，它用 `Project.for_path` 找到当前 figure，取 `blueprint/blueprint.png`，在 figure 的 `edits/` 下创建（或复用）编辑包，把 `figure_spec.json`、`notes/brief.md` 和论文方法节选复制成 `context/`，然后直接走 `reconstruct`，不需要 `--svg-only` 或 `--context`。上下文只帮助理解小模块和标签，blueprint 是唯一标准。重建的 `layout.json`、`figure.svg`、`assets/`、`exports/` 和门槛都在编辑包内，细节见 [edit.md](edit.zh-CN.md)。

### G. 旧路径

旧格式的 `packs/<YYYYMMDD>-<slug>/` 仍可读取。绘图会话（`pipeline.draw`）和视觉评审在 2026-12-14 删除；编译、门槛和导出机制留给 `reconstruct` 用。旧 pack 的 `/figo-export`、`figo decide` 等命令仍按原逻辑工作；新的 `blueprint_ready` pack 没有 `exports/`，`/figo-export` 会报没有交付图。

## 5. 外部依赖总表

| 依赖 | 用在哪 | 安装方式 |
| --- | --- | --- |
| pi 1.10.0 | 前端、规划模型 | `pi/` 下 npm |
| Playwright + Chromium | LaTeX 图渲染；`/figo-edit` 的渲染与 PDF | `render` extra |
| PyMuPDF、pymupdf4llm | PDF 文本、页图、遮罩 | `pdf` extra |
| pylatexenc | LaTeX 工程读取 | `latex` extra |
| RapidOCR、onnxruntime、OpenCV、Pillow、NumPy | blueprint OCR、像素测量 | `blueprint` extra |
| pyarrow（加 Pillow、NumPy） | 范例库导入与读取 | `library` extra |
| httpx | arXiv 与图像接口 | 核心 |
| 图像模型接口 | blueprint 候选；`/figo-edit` 的修改阶段 | gpt-image（OpenAI 兼容）或 Gemini，key 在 `config.toml` |
| XeLaTeX + dvisvgm | `/figo-edit` 重建时的公式 | 系统，可选 |
| `figo/vector/drawio/viewer/` | 旧 pack 的 draw.io 导出检查 | 仓库内，固定 SHA |
| python-pptx | 未使用（M7 计划） | 未安装 |

## 6. 项目目录产物对照

```text
packs/paper/<paper-slug>/
├── project.json                         项目索引：paper、figures、current
├── input/                               共享论文：paper.pdf | idea.md
├── extracted/                           共享抽取：sections.json、paper.md、pages/、figures/
└── figures/
    └── fig-method/
        ├── input/                       这一张图的 sketch.png、brief.json
        ├── extracted -> ../../extracted
        ├── references/                   --ref 的风格参考图
        ├── notes/                        questions.json, brief.md
        ├── figure_spec.json              冻结的规格
        ├── exemplars/                    exemplars.json, analysis.md, 各方向集合
        ├── blueprint/                    candidates/, blueprint.png, ocr.json, style.json
        ├── report.md                     到蓝本为止的报告
        ├── pack.json                     输入、选项、spec、蓝本、会话、结果
        ├── .figo/                        runs/<时间>-<phase>/, figo.log
        └── edits/                        /figo-edit 的编辑包：versions、rounds、context、svg/vN/
```

第一张图固定叫 `fig-method`；第二张用 `/figo-paper packs/paper/<project> --figure "名称"` 新建 `figures/fig-<slug>/`，成为项目当前 figure。

状态机（paper 线）：`new` → `spec_ready` → `blueprint_ready`。旧 draw 路径的成功状态仍是 `passed` / `needs_decision`，用户决定后是 `accepted` / `rejected`（见 [architecture.md](architecture.zh-CN.md)）。`blueprint_ready` 的 pack 不算最终交付，也不算失败。

## 7. 本文不覆盖

`/figo-<group>` 其他命令（`pack`、`Imager`、`Editer`、`icons`、`library`、`doctor`，见 [pi.md](pi.zh-CN.md)）、`figo icons build`、`pi/voice` 听写扩展。`/figo-edit` 的修改、重建、门槛和导出见 [edit.md](edit.zh-CN.md)。

## 8. 文档与代码的分歧

以代码为准，下列各处未改动其他文档：

1. `CLAUDE.md`、`AGENTS.md` 和 `README.md` 仍以“导出 PDF、PNG 和 PPTX”描述最终产品；paper 线现在只交付蓝本，PPTX 仍未实现（M7 计划），SVG/PDF/PNG 由 `/figo-edit` 产出。当前代码的 paper 线没有 PDF/PNG/draw.io 导出。
2. `docs/architecture.md`「一次运行的执行过程」写了项目、蓝本和转 SVG，但还没有把 spec 的 `stop_after_spec`和 style 的参考图问答逐个展开。
3. `docs/architecture.md` 的项目目录树没有列 `references/` 和 `exemplars/`，`pack.py` 定义了它们。
