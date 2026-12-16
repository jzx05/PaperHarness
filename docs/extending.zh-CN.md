# 扩展 Figo

[English](extending.md) | 简体中文

Figo 由几类部件组成：门槛检查、agent 工具、生图模型、公式字体、任务、agent 后端、命令、技能。这份指南讲每一类怎么加：要改哪些文件，照着哪个现有部件抄，补什么测试。这里出现的每个代码名字，都由 `tests/unit_tests/test_extending_guide.py` 去代码里核对；改了名字却没改这份指南，CI 会报错。

## 开始之前

- 按 [CONTRIBUTING.md](../CONTRIBUTING.zh-CN.md) 搭好环境；`poe check` 跑的就是 CI 跑的全部检查。
- 任务包里的模块按角色命名（`pack.py`、`gate.py`、`session.py` 等），对照表在 [CLAUDE.md](../CLAUDE.md) 的 "Module names" 一节。一个角色只用一个名字。
- 代码放在负责这件事的包里，并且只往下层引用：见下面的[分层](#分层)。

## 门槛检查

检查读一张测量过的 SVG 场景，产出发现项。硬门槛由三部分组成：任务运行的那些检查、冻结文件的完整性，以及导出检查。

只有一个任务会跑 SVG 检查：`/figo-edit` 的重建，也就是把蓝本重画成 SVG（`/figo-paper` 停在蓝本）。它的列表 `figo.edit.reconstruct.session.CHECKS` 就是整个门槛。

1. 写一个函数 `(scene, context) -> Iterable[Finding]`，用 `figo.canvas.checks.register_check` 装饰，给出检查名和它所属的类别（`figo.canvas.checks.GATE_CLASSES` 之一）。放在哪里取决于它读什么：只读场景，放 `figo/canvas/checks.py`；要读素材包或蓝本，放 `figo/vector/gate.py`；要对照重建的原图，放 `figo/edit/reconstruct/gate.py`。
2. **注册了不等于会运行。** 还要把名字加进一个会运行的列表。只读场景的检查加进 `figo.canvas.checks.SCENE_CHECKS`，重建的列表已经包含它；要读素材包、蓝本或原图的检查，直接加进 `figo.edit.reconstruct.session.CHECKS`。注册了却不在任何会运行的列表里的检查，会让 `tests/unit_tests/figo/canvas/test_check_registry.py` 失败。
3. 在 `tests/unit_tests/figo/canvas/test_checks.py` 里测：一张会触发它的 SVG，一张不会的。发现项要点名对象和数量（"edge end is 40 units away from node-planner"）。

海报的门槛（`figo/poster/gate.py`）检查的是 HTML，不是 SVG 场景，返回的是普通的发现项，不走这个注册表。

## agent 工具

1. 在持有所需状态的那个类上写一个方法，放进该阶段的 `<phase>_tools.py`，用 `figo.tools.base.tool` 装饰。带类型注解的参数就是工具的参数定义；不改任何东西的工具加 `readonly=True`。例子：`figo/vector/object_tools.py`。
2. 在该阶段的 toolkit（`figo.tools.toolkit.Toolkit` 的子类）上，用 `figo.tools.toolkit.Toolkit.add_tools` 配合 `figo.tools.base.iter_tools` 注册这个类的工具，和 `figo/vector/toolkit.py` 的做法一样。
3. 提示词和技能里只能提 toolkit 注册了的工具；在 agent 需要的地方提到新工具。
4. 在 `tests/unit_tests/figo/` 下对应包的测试里，通过 toolkit 测这个工具。

## 生图模型或厂商

- **Figo 已经支持的 API 上的新模型**（gpt-image 走 `openai`，还有 `gemini`）：只改配置。在你的 `config.toml` 里加一张 `[[image.models]]` 表，字段见 `figo/config.example.toml`。
- **新厂商：** 加进 `figo.imagegen.Api`，在 `figo.imagegen.parse_model` 里放行，在 `figo/imagegen.py` 里现有两个请求函数旁边写它的请求函数，并在那里分发过去。看图用的判官在 `figo.judge.Api` 里重复了同一份列表。`/figo-edit` 只接受 `openai` 模型（`figo/edit/revise/models.py`）。在 `tests/unit_tests/figo/test_imagegen.py` 里用假的传输层测试：测试不能调付费服务。

## 公式字体

1. 在 `figo/fonts/sets.py` 里加一个 `figo.fonts.sets.FontSet`。字面可以是 fontconfig 的字体族名，也可以是 TeX 能找到的文件名。
2. 确保它的字面会被装上：在 `Dockerfile` 的 TeX 阶段加一个 Debian 包，或者在 `docker/formula-fonts.tsv` 里加一个钉死的归档（许可写进 `NOTICE`）。
3. `tests/unit_tests/figo/fonts/test_formula_fonts.py` 检查每套字体的字面都有来源；`tests/unit_tests/figo/fonts/test_fonts.py` 在有 TeX 的环境里（CI 的镜像任务）用每套字体编译一个公式。
4. 在 `docs/fonts.md` 和它的中文版里写上它。

## 任务包

figure、edit、poster 是三个任务包，它们没有共同的基类。照 `figo/edit/` 的结构来：每个阶段一个子包（`figo/edit/revise/`、`figo/edit/reconstruct/`），各阶段共用的放在根目录（`figo/edit/pack.py`、`figo/edit/rounds.py`、`figo/edit/skills/`）。模块按角色表命名。可以复用的有：

- toolkit 基类 `figo.tools.toolkit.Toolkit`；
- agent 会话的运行器 `figo.session.runner.run_session`；
- 技能加载 `figo.skills.phase_skills`；
- 需要和用户商定简报时，用 `figo.tools.brief_tools.BriefTools`。

然后让它能被用到：一个命令组（见下下节），一个技能文件夹和它的测试，以及文档和中文版。

## agent 后端

Figo 目前只有一个后端：pi（`figo/planner/pi.py`）。要再加一个：

1. 在 `figo/planner/` 里继承 `figo.planner.base.Planner`，实现 `solve`。完成信号只取 toolkit 的完成结果；用 `figo.planner.transcript.TranscriptWriter` 记录对话记录。
2. 让 `figo.planner.base.build_planner` 返回它。
3. 在 `tests/unit_tests/figo/planner/` 里写离线测试。

## CLI 命令和 pi 动作

1. 每个命令组是 `figo/cli/groups/` 下的一个模块，导出 `HELP`、`ACTIONS`（每项是一个 `figo.cli.catalog.Action`：它的级别、效果、参数从哪来）和 `register`。例子：`figo/cli/groups/image.py`。
2. 新的命令组要加进 `figo.cli.groups.GROUPS`。
3. pi 不用改 TypeScript 就能提供每个动作（`/figo-<group>` 和对话模型的 `figo_command` 工具都读这份目录）。见 `docs/pi.md`。
4. `tests/unit_tests/figo/cli/test_catalog.py` 检查每个动作；在它旁边加一个测这个命令本身的测试。

## 产品技能

技能是产品里的 agent 按需读的做法说明。新建 `<skills dir>/<name>/SKILL.md`，在 `metadata.phases` 里写上列出它的会话；由 `figo.skills.phase_skills` 加载。完整步骤见 `docs/skills.md`；`tests/unit_tests/figo/skills/test_skills.py` 检查每个技能。

## 分层

一个包只能引用它下层的包。每个包恰好属于一层；同一行里的几个包是平级的，互不引用。从上到下：

| 层 | 包 |
|---|---|
| 前端 | `figo/cli/` |
| | `figo/web/`（`figo web` 命令要启动它的服务器） |
| 任务 | `figo/edit/` 和 `figo/poster/` |
| | `figo/vector/`（把素材包的蓝本重建为 SVG） |
| | `figo/figure/` |
| 数据 | `figo/library/` |
| | `figo/assets/` |
| 输入和技能 | `figo/sources/` 和 `figo/skills/` |
| agent 运行时 | `figo/session/`（在 toolkit 上运行 planner） |
| | `figo/planner/`（驱动 toolkit） |
| | `figo/tools/` |
| 提问 | `figo/ask.py` |
| 测量 | `figo/canvas/` |
| | `figo/ocr.py` |
| 叶子模块 | `figo/fonts/`、`figo/imagegen.py`、`figo/judge.py`、`figo/prompt/` |
| 基础 | `figo/utils/` |

有两处引用是往上走的，各自按名字单独放行，其他一律不放行：

- `figo/tools/brief_tools.py` 用 `figo.session.history.sha256` 给文件算哈希。它只是 `hashlib` 的一层包装，应该放在 `figo/utils/`，挪过去之后这个例外就可以去掉。
- `figo/ocr.py` 用画布的 `figo.canvas.geometry.BBox` 表示文字框的位置，而画布的测量（`figo/canvas/measure.py`）又要读 OCR 的文字框。

这套顺序以 import-linter 契约的形式写在 `pyproject.toml` 里（`exhaustive`：新加的包必须给它指定一层）；`poe lint` 和 CI 都会跑 `lint-imports`，`tests/unit_tests/test_layers.py` 也会跑。失败时它会列出每一条破坏顺序的引用和行号，例如 `figo.canvas.geometry -> figo.figure.pack (l.169)`。处理办法是把代码挪到两边都能引用的那一层，或者把下层代码需要的东西作为参数传进去。只有在分层本身确实该变的时候才改顺序，并在提交说明里写清楚原因。
