# 在 pi 里用 figo

figo 的终端界面建在 [pi](https://pi.dev)（`@earendil-works/pi-coding-agent`）上：在 pi 里输入 `/figo-paper <论文>`，就在当前会话里跑到选定蓝本；之后用 `/figo-edit <project>` 把蓝本重建成可编辑 SVG。你在这里回答澄清问题、看蓝本候选并挑选，随时可以插话。`figo new` 等命令行子命令照常可用（`figo new`、`figo resume`、`figo edit`、`figo poster new`、`figo poster resume` 只能由扩展启动，在普通终端里直接跑会被拒绝）。

需求在 2026-11-19 定下：
- 名字先叫 figo，扩展的命令是 `/figo-paper`；
- 每个阶段的上下文是新的，但留在同一个窗口里；
- 插话随时都可以；
- 用 pi 当前选中的模型；
- 界面是英文；
- VS Code 终端显示图片要两步：设置里打开 `terminal.integrated.enableImages`，再设环境变量 `PI_IMAGE_PROTOCOL=iterm2`（pi 默认不在 VS Code 里开图片，这是它留的官方开关）；显示不了时，对话里给出图片的完整路径，点开即可；
- dashboard 已于 2026-11-20 删除，pi 是唯一入口（见 [design.md](design.zh-CN.md) §19）。

## 安装

pi 扩展就在本仓库的 `pi/` 目录里，不发 npm。别人拿到代码后的完整步骤：

```bash
git clone <repo> && cd <repo>
python -m venv .venv && source .venv/bin/activate
pip install -e ".[render,pdf,latex,blueprint,library]"
playwright install chromium
cp figo/config.example.toml config.toml    # 填自己的 key
pi install ./pi                           # 把扩展注册给 pi：本地路径，不复制
figo doctor                               # 逐项自检，缺什么给出修复命令
```

- `pi install ./pi` 把本地路径记进 `~/.pi/agent/settings.json`。pi 直接从这个目录加载扩展，改完代码在 pi 里输入 `/reload` 就生效。
- 扩展按自己所在的位置找到仓库：设了环境变量 `FIGO_BIN` 就用它（Docker 镜像设成 `/opt/venv/bin/figo`，因为挂载进来的仓库可能带着宿主机的 `.venv`，里面的脚本写死了宿主机的 Python 路径）；否则有 `.venv/bin/figo` 就用它，没有就用 PATH 里的 `figo`（比如 conda 环境）。扩展和 Python 来自同一份 checkout，版本不会错开。
- `figo doctor` 检查这几项：`config.toml`、生图模型、评审模型（它的 key 不能和生图模型相同）、浏览器、pi 的版本（固定为 1.10.0，不一致时报错），以及扩展是否已经注册。
- **pi 固定在 1.10.0**（2026-12-14；之前是 1.6.0，再之前是 1.5.2）：扩展依赖的事件（`agent_before_settle`、`tool_call` 等）会随 pi 版本变，所以只用测过的版本。`pi/package.json` 的 `devDependencies` 和 `peerDependencies` 都写死 1.10.0；`docker/pi/` 放的是 pi 安装器为这个版本生成的锁文件（从 `~/.pi/agent/install/releases/1.10.0/` 复制）；`figo doctor` 按它比对。升级步骤：先看 pi 的 changelog，确认事件、UI 调用和 `FooterComponent` 读取的字段（`pi/figo/footer.ts`）有没有不兼容的改动；在 `pi/` 里装新版本的类型，跑 `tsc` 和测试；运行 `pi update`（托管安装会把旧版本留在 `~/.pi/agent/install/releases/`，`install/current-version` 写着当前用的版本，退回只要改这一行）；跑 e2e；最后改 pin，并把该版本的 `package.json` 和 `package-lock.json` 复制到 `docker/pi/`。

## 用法

| 命令 | 作用 |
|---|---|
所有命令都以 `/figo-` 开头（2026-11-21 起，原来的 `/paper`、`/ask`、`/stop` 改名），输入 `/figo-` 就能列出全部。

| 命令 | 作用 |
|---|---|
| `/figo-paper` | 不带参数时让你选：接着跑一个没完成的素材包，或者输入论文、idea |
| `/figo-paper 2401.12345` | 新建任务。参数同 `figo new`：PDF、arXiv 编号、LaTeX 工程、idea（`.md`），后面可以跟 `figo new` 的选项，比如 `--aspect 16:9`、`--no-ask` |
| `/figo-paper packs/paper/<项目> --figure "名称"` | 给已有项目加一张图：复用项目根的论文和 `extracted/`，不重新获取或抽取，新建 `figures/fig-<slug>/` 并设为当前 figure。没有 `--figure` 时提示用法 |
| `/figo-paper packs/paper/<项目>/figures/<figure>` | 从断点接着跑，等同于 `figo resume`。会先切回这个任务原来所在的 pi 会话，之前的问答和蓝本过程都还在；找不到原会话时，就在当前会话里跑，开头显示一份进度摘要（各阶段用时、brief、蓝本、下一步） |
| `/figo-edit <图片 \| 编辑包 \| paper 项目 \| figure pack>` | 以图编辑图（M10，[edit.md](edit.zh-CN.md)）：先问只改图、只转 SVG 还是改完再转。给 paper 项目或 figure pack 时自动取选中的蓝本、把 spec/brief/方法节选复制进 `context/`，直接走重建，不需要 `--svg-only` 或 `--context`。改图时问你改什么，agent 在 `plan` 阶段把要求整理成计划（不清楚就问你，复述和编号区域图给你确认），gpt-image 按计划画一张（没过检查自动重画），你决定保留还是丢弃；可以一轮接一轮改，也能撤销上一次。转 SVG 时由 agent 在 `reconstruct` 阶段照原图还原，全自动，结果在编辑包的 `svg/v<N>/`。独立编辑包在 `packs/edit/<日期>-edit-<名字>/`，就在最新版本上接着改 |
| `/figo-poster <论文 \| 海报包>` | 做一张论文海报（M11，design §21.3）：论文可以是 PDF、arXiv 编号、LaTeX 工程或 `packs/paper/` 下已有的论文项目（复用抽取和方法图），海报包建在 `packs/poster/<名字>/`。agent 先在 `brief` 阶段问你画布（竖版 A0 或横版）、方法那一格用哪张图（项目里有 Figo 方法图时）和论文里没有的链接，确认大纲后冻结规格；接着 `style` 阶段按朝向的每个版式方向从海报库取一组真实会议海报（`library/poster/`）归纳共同风格，你为每个方向挑一张参考海报；然后用图片选择器给你看 4 张跟着这套风格挑零件的模板预览，挑一张或选 `Show another set` 换一组；最后 `fill` 阶段全自动填满每张卡、过门槛、打印 PDF。给海报包时从停下的那一步接着跑，会先切回它原来的 pi 会话；海报库为空时跳过风格那一步。后面可以跟 `--no-ask`（问题和模板都用推荐） |
| `/figo-ask <问题>` | 旁路提问：默认用 pi 当前模型立刻回答，材料是任务状态、brief 和会话最近的消息；回答只记在对话里，不进 agent 的上下文，也不打断它。想换更快的模型就设 `FIGO_SIDE_MODEL=provider/model`（也可以只写 model id）；找不到时回退当前模型，note 里会写 `fallback` |
| `/figo-mode [auto\|manual]` | 回答 figo 的问题：`auto` 直接采用推荐答案，只在对话里留一行 `↳ auto: 答案（问题）`；`manual`（默认）等你回答。footer 一直显示模式：`manual` 是灰色 `⏸ manual mode · f2 to switch`，`auto` 是黄色 `⏵⏵ auto mode · f2 to switch`；`f2` 切换。选 `f2` 是因为 pi 没用它，SSH 下也能传，macOS 上不会像 Option 组合键那样被变成字符（`shift+tab` 已用于 thinking level）。`auto` 不自动执行 decide、archive 或 `/figo-stop`，也不绕过 gate |
| `/figo-status [pack]` | 看任务在哪：运行中显示阶段、时长、agent cost、gate、最近 3 个事件、等你的问题、下一步和路径；没给 pack 时按当前 run → 当前会话暂停的 pack → 选择器。暂停或完成的 pack 从 `figo status --json` 读，只读，不跑 agent、不生图 |
| `/figo-view [pack]` | 把当前 `figure.svg` 渲染成 PNG 贴进对话；只读，不开 agent、不生图。无参数的选择顺序同 `/figo-status`。`/figo-pack view` 也走同一条只读命令 |
| `/figo-export [pack]` | 重新写已交付图的 PDF、PNG 和 draw.io；等同 `/figo-pack export`。没有交付图的 pack 会报错 |
| `/figo-revise [pack]` | 打开 pack 的 `figure_spec.json` 编辑；保存前把旧 spec 备份到 `.figo/figure_spec.before-revise.json`，然后问你要不要立刻重跑。重跑会校验 spec，丢掉旧蓝本和画图；已交付的 pack 不能改。也可以先保存，之后再 `/figo-paper <pack>` |
| `/figo-history` | 列出未归档的 pack、状态和路径；看细节用 `/figo-status` |
| `/figo-notify [on\|off]` | 开关桌面通知（默认开，按会话）。只在等你回答、失败、完成时发；auto 自动答掉的问题和用户主动 stop 不发。WSL 走 Windows toast，Kitty 走 OSC 99，其他走 OSC 777，不支持时响铃 |
| `/figo-stop` | 停下正在跑的：画图任务、后台命令；同时有几个时让你选。素材包能接着跑 |
| `/figo-pack` | 一个素材包：`check`（用门槛重新判）、`decide`（采用或不采用）、`favorite`（收藏图） |
| `/figo-Editer` | 修改阶段用的 gpt-image 模型（`[[edit.models]]`）：`show`、`use`，和 `/figo-Imager` 一样 |
| `/figo-Imager` | 生图模型：`show`（`config.toml` 里配了哪些、哪些在画、配置能不能用，不显示 key）、`use`（选哪些模型画蓝本候选，其余写 `enabled = false`，先问你） |
| `/figo-icons` | 图标：`search`（检索精选库，带编号拼图）、`build`（建全库，后台）、`curate`（按清单生成精选库） |
| `/figo-library` | 范例库：`list`、`label`、`analyze`（后台）、`import`、`prune`；海报库：`poster-list`、`poster-label`（后台）、`poster-analyze`（后台）、`poster-import` |
| `/figo-doctor` | 检查环境 |
| Enter（agent 工作时） | 插话：等当前这一轮回复和它的工具调用做完，交给下一轮。阶段的提示词要求 agent 先用一两句话回你，再继续任务 |
| Alt+Enter | 留言：等整个阶段做完再交给 agent |
| Esc | 在 figo 的问题对话框里：先弹 `Cancel the whole run?`；选 `Keep waiting` 回到同一问题，选 `Cancel run` 才停 run，Esc 不会当作推荐答案。其他时候是 pi 原本的行为：打断 agent 正在做的事，任务还在 |

`/figo-pack` 到 `/figo-doctor` 这些命令（`pi/figo/commands.ts`）：

- **命令从 figo 自己的目录生成**：`figo commands` 列出每组的操作、参数、候选从哪来、级别、是否后台（`figo/cli/catalog.py`，各组的定义和命令行写在一起，在 `figo/cli/groups/`）。扩展启动时读一次，按组注册成 `/figo-<组>`；命令行加了操作，pi 里自动有。
- **参数**：照命令行的写法打在后面，Tab 补全动作名和候选（素材包、看图模型、候选……，由 `figo choices <来源>` 列出）。必填的没给就弹框：能列出候选的让你选（可多选的逐个选，或一次打字），列不出的让你输入。
- **级别**：只读的直接执行；花钱、耗时、改数据的先弹确认框，写明后果和完整命令，拒绝就不执行。
- **怎么跑**：figo 以 `figo --json ...` 运行，输出一个 JSON（Markdown、数据、图片路径），结果作为一条记录写进对话。后台命令同一时间只跑一个，footer 附上它日志的最后一行；`/figo-stop` 能停它。
- **模型也能用**：`figo_command` 工具让聊天里的模型调用同一套命令（比如你说"看看范例库标了多少"），确认规则一样。画图阶段只开这个阶段自己的工具，不开它。

一次任务里能看到这些：
- footer：只剩模式，`⏸ manual mode · f2 to switch`，auto 时变黄；有后台命令时附上它的最后一行；终端标题同时显示阶段和时长；
- 运行条：任务运行时输入框上方有两行，写着素材包（项目和这张图）、时长和 agent 花费、这次运行的阶段链，以及正在画的候选。每条流程开头先发一个 `plan` 事件，带 `{stages, done}`；运行条把这些阶段画成用线连起来的节点：已走过的阶段、以及通向当前阶段的那一段是绿色，当前阶段是 `◉` 正在做、`◆` 等你决定或 `■` 正在停，后面的阶段是空心 `○`。阶段名写在节点下面，当前那一步写在当前阶段下面；阶段事件的名字不在 plan 里时，算作当前阶段里的一步（`/figo-edit` 的轮次就是这样）。没有 plan，或者链放不下终端宽度时，退回一行 `✓`/`●`/`○` 的轨迹；
- 长跑通知：等你回答、失败、完成时各一次；`/figo-notify off` 关掉；
- 澄清问题：弹出选择框，Esc 先问要不要取消整个 run，也可以自己打字回答，或者选 Done 让剩下的都用推荐答案；
- 出图进度：画候选时输入框上方实时列出每一张，画完打勾，失败写明原因（如 HTTP 429）；运行条显示 `blueprint 2/4`，画完后汇总记进对话；
- 蓝本候选：TUI 里弹出图片选择器；`↑↓` 移动，`1-9` 直接选，选中的候选图在旁边预览；`t` 打字写修改意见（如 `c2: 把编码器移到左边`），`d` 让剩下的都用推荐，Esc 取消。RPC 和没有图的问题仍用普通选择框；
- 每个阶段结束后显示 gate 结果；`/figo-paper` 最后显示选中的蓝本、报告和下一步，`/figo-edit` 交付时显示 PNG 和文件路径。

## 模型

pi 用的模型配在 `~/.pi/agent/models.json`，不在仓库里。2026-11-19 定下：先只配中转站 `commonstack` 上的 Claude Opus、Sonnet 和 Haiku 5.5，走 `anthropic-messages` 协议；默认用 Opus 5.5，在 pi 里用 `/model` 切换。中转站上的其他厂商模型走 OpenAI 兼容接口，每家的思考参数格式不同，逐个测过再加。生图模型不变，仍按 `config.toml` 的 `[[image.models]]`。

## 架构

Python 仍是流水线的主控，pi 只是它的前端。扩展把 figo 作为子进程启动：`figo new|resume …`。两边通过子进程的 stdin 和 stdout 通信，每行一个 JSON 对象，双方都可以发请求和通知。

```
pi（TUI，pi/figo/index.ts）                 figo（Python 子进程）
  /figo-paper → 启动子进程            ─────▶   pipeline.run(...)（不改）
  ask → 弹出选择框               ◀─────   BridgeAsker（一种 Asker）
  session → 跑一个 agent 阶段    ◀─────   PiPlanner（一个 planner 后端）
  工具调用 → call_tool            ─────▶   toolkit.execute_tool
  read/write/edit → guard、after_edit ──▶ 路径规则、记版本
  agent 要停 → before_stop        ─────▶   gate
  状态栏、图片                   ◀─────   事件（状态、图片、进度）
```

- **Python 端**（`figo/planner/pi.py`）只是现有接口的新实现：`PiPlanner` 是默认 planner（另一个是离线回放的 `scripted`），`BridgeAsker` 是提问的实现之一（`--no-ask` 用 `DefaultAsker`）。流水线、断点续跑、gate 和运行记录都不改。
- **协议独占 stdout**：通道建立时，figo 把文件描述符 1 复制一份留给协议，再把 fd 1 指向 stderr。这样任何 `print` 或第三方库的输出都只会进日志，不会弄坏协议。
- **工具**：扩展用 `pi.registerTool` 把 figo 的工具注册成 pi 的原生工具，参数直接用 figo 给出的 JSON Schema。这些工具默认关闭，只在 figo 的阶段里打开。figo 自己的工具不走 MCP；spec 和 style 两个阶段另外打开用户配置的 MCP 搜索服务器（`mcp__*`），不改用户的 pi 配置。
- **一个任务一个 pi 会话**：pi 换会话时会卸载并重载扩展，子进程会跟着断。所以每个阶段不另开会话，而是：
  - `context` 钩子只保留本阶段开始以后的消息；
  - `before_agent_start` 换成本阶段的系统提示词，整段替换，所以用户自己的 AGENTS.md 和技能不会混进来；
  - `setActiveTools` 只开放本阶段的工具和 pi 自带的 `read`、`ls`、`find`、`grep`、`write`、`edit`。spec 和 style 阶段另外打开 figo 的 `web_search`/`web_fetch`（下载落在 `notes/web/`，`web-research` 技能）和用户配置的 MCP 搜索工具（`mcp__*`）；spec 阶段还默认开放 `bash`（2026-11-29 起，`AgentOptions.planner_for`）。`bash` 不经过 `guard`，冻结的规格由哈希兜底。其他阶段仍要 `--allow-bash` 才有。
  - 会话请求带 `python_bin`：运行 figo 的那个 Python 所在的文件夹；阶段进行期间，扩展把它放在 pi 的 `PATH` 最前面（`pi/figo/python-path.ts`），所以 agent 的 `python` 就是 figo 的，带着 figo 的库，不管用户自己装的是哪个 Python。
- **三条强制规则**，见 [agents.md](agents.zh-CN.md)：

| 规则 | pi 事件 | figo |
|---|---|---|
| 只能读写允许的路径 | `tool_call`：先把相对路径改成素材包里的绝对路径，再问 `guard`，越界就拦下 | `Toolkit.guard_read`、`guard_edit` |
| 改后自动采集 | `tool_result`：`write`、`edit` 成功后调用 `after_edit`，把反馈附在结果后面 | `Toolkit.after_edit` |
| 门槛不过就打回 | `agent_before_settle`：调用 `before_stop`，有意见就作为消息发回并继续 | `Toolkit.before_stop` |

- **阶段什么时候结束**：gate 放行之后，pi 进入 `agent_settled`，并且这次不是用户按 Esc 打断的。按 Esc 打断的那次不算结束，等你插话或者让它继续。
- **会话和素材包互相记着**：`/figo-paper` 把 pi 会话命名为 `figo · <素材包>`，`/resume` 列表里一眼就能找到；figo 把会话文件的路径记进 `pack.json` 的 `pi_session`，接着跑时按它切回去。
- **退出 pi 会带走任务**（2026-11-20）：figo 是 pi 的子进程，退出 pi、`/new` 或 `/reload` 都会结束正在跑的任务。重开这个会话（`pi --continue`、`/resume`）不会让任务接着跑，要输入 `/figo-paper packs/paper/<项目>/figures/<figure>`。为了不让人和模型误以为任务还在：
  - 扩展在会话里记一条 `figo-task`（素材包路径和是否在跑）：任务开始时记"在跑"，figo 正常退出时记"停了"。pi 被关掉时写不进去，所以重开会话看到最后一条是"在跑"，就知道任务是被中断的。这时会话开头显示 "Figure task paused" 和接续命令，模型的系统提示也写明 figo 的工具不可用、要用户输入 `/figo-paper`。
  - 没有阶段在跑时，pi 自己的 `write`、`edit` 不能写进任何素材包（往上找到有 `pack.json` 的目录就算）。冻结的规格因此不会在任务之外被改动。
  - figo 在某个阶段中途意外退出时，扩展同时中断 agent 当前这一轮，免得它继续调用已经移除的工具。
- **运行记录**：`result.json` 照常写，planner 记成 `pi`。`planner_stats` 里有模型（`provider/id`）、轮数、token 用量、花费和 pi 会话文件。对话全文在 pi 自己的会话文件里。
- **阶段之外**：没有 agent 阶段在跑时，pi 是平常的 pi。任务还在进行的话，系统提示词末尾会附上任务状态（素材包、当前步骤、出图进度、等你回答的问题），所以问它"现在在干嘛"，它能如实回答。
- **footer、运行条和标题**：扩展用 `ctx.ui.setFooter` 换掉 pi 的 footer，保留 pwd/会话、token/context、model/thinking 三行，去掉 git 分支；figo 在 footer 里只留模式，加上后台命令的最后一行。运行状态改放在输入框上方的两行运行条里：素材包（项目和这张图）、时长和花费、由 `plan` 事件画出的阶段链（`◉` 正在做、`◆` 等你决定、`■` 正在停，后面的阶段空心 `○`；没有 plan 或链太宽时用一行 `✓`/`●`/`○` 轨迹），以及正在画的候选。终端标题在运行中显示 `figo · 阶段 · 时长`，等你回答、暂停、出错各有自己的标题，空闲恢复 pi 的标题。RPC 模式没有 footer/标题，继续用 `setStatus`，e2e 靠它；它不画运行条，而是把画图任务的进度写成一个 JSON 快照，放在小部件 `figo-progress` 里发出（`progress.ts`：各阶段和用时、当前这一行、时钟和花费、每个候选的状态、参考图、选中的蓝图），最多每 250 ms 一次，任务结束时清掉；`figo web` 把它画成绘图台（`docs/web.md`）。
- **图片问题**：`ui.ts` 在 TUI 且问题带图时用 `PicturePicker`（`picker.ts`），只预览选中的候选；RPC、`reply=text` 和没有图的问题继续用 `select`/`input`，所以 e2e 不受影响。
- **提示条**：figo 写进对话的每一行（回答、判定、运行汇总）都是一条提示，左侧竖线取结果的颜色，事实按对齐的标签/值排列；运行汇总以结果为标题，kind 是 `summary`。每次回答都留一行 `↳ ...`。
- **工具行**：figo 的工具和 `figo_command` 都有 `renderCall`/`renderResult`，对话里显示“figo 正在读技能/确认 brief”这样的动作和结果首行，不显示原始参数 JSON。`/figo-ask` 的 note 头一行写明实际回答的模型；`FIGO_SIDE_MODEL` 指定但不可用时标 `fallback`。
- **交付命令**（D）：`figo view` 只读地把当前 `figure.svg` 渲染成 `.figo/view.png`；`/figo-view` 把这张图贴进对话。`/figo-export` 调已有的 `figo export` 重写交付文件。`/figo-revise` 用 pi 的编辑器打开 `figure_spec.json`，保存后问是否重跑；重跑仍走 `pipeline.adopt_user_spec`，校验失败就报错，校验通过就丢掉旧蓝本和画图。`/figo-history` 只列未归档 pack，详情走 `/figo-status`。
- **通知**：扩展在 TUI 里发终端通知；只在等你回答（manual）、失败、完成时发，auto 自动答掉的问题和用户主动 stop 不发。`/figo-notify off` 关掉；RPC 模式不发，避免污染 JSON stdout。
- **`/figo-status`**：运行中直接读扩展内存（阶段、时长、agent cost、最近 3 个事件、等待的问题），暂停或完成的 pack 调只读的 `figo --json status <pack>`（`figo/cli/groups/figure.py`）。cost 只算 planner/agent，不含图片模型。
- **看图咨询走 pi**：`PiPlanner.consultant` 通过通道发 `consult` 请求，扩展用 pi 当前选中的模型看图回答：`/figo-edit` 修改阶段的看图检查、海报的忠实性审查都用它。花费计入 `/figo-status` 和结束 summary。只有 pi 提供。（2026-11-19 起原来也给方法图的视觉评审用，评审已于 2026-12-14 删除。）

## 语音听写（pi-voice）

`pi/voice/` 是同一个 pi 包里的第二个扩展，和 figo 无关：说话，识别出的文字插进 pi 的输入框光标处，不会自动发送，你检查、修改后自己按 Enter。它是 Claude Code 插件 [cc-voice](https://github.com/jzx05/cc-voice) 的移植，`audio.ts`、`recorder.ts`、`text.ts` 原样复制过来，`service.ts`、`i18n.ts` 有改动（文件头写明来源 commit），改其中一边时记得同步另一边。

- **用法**：按 `alt+w` 开始录音，再按一次停止并转写；`/dictate` 效果相同。录音时输入框上方显示时长和提示，`/dictate cancel` 丢弃这段录音，`/dictate retry` 重新转写上一段，`/dictate test` 录 3 秒并报告录音设备、音量和识别结果，`/dictate config` 显示当前配置和 key 的来源。到 `max_seconds` 自动停止。
- **配置**：`~/.pi/agent/pi-voice.json`（设了 `PI_CODING_AGENT_DIR` 时在那个目录下），字段都可以省略，名字和默认值与 cc-voice 的插件选项相同：`shortcut`（默认 `alt+w`）、`asr_base_url`、`asr_model`、`language`、`hotwords`（字符串或数组）、`device`、`max_seconds`、`fix_enabled`、`fix_base_url`、`fix_model`、`fix_extra_body`。改完 `/reload` 生效。
- **key**：识别服务的 key 依次取 `PI_VOICE_API_KEY`、`CC_VOICE_API_KEY`、JSON 里的 `asr_api_key`；修正步骤的 key 依次取 `PI_VOICE_FIX_API_KEY`、`CC_VOICE_FIX_API_KEY`、`CC_TRANSLATE_API_KEY`、`fix_api_key`。建议只用环境变量，不把 key 写进文件。
- **依赖**：Linux 上的 `parecord`（pulseaudio-utils，PipeWire 也能用）或 `arecord`（alsa-utils）。容器里没有录音设备，按键只会提示找不到录音程序。
- **和 cc-voice 的差别**：pi 的扩展跑在 Node 里，WAV 直接写文件，用 `fetch` 上传，不再经过 `base64` 和 curl；快捷键由扩展自己注册，所以没有 `/dictate setup`。pi 不告诉扩展光标在哪，所以"两个拉丁词之间补空格"按光标在末尾判断；结果超过 10 行或 1000 字时，pi 会把它折叠成一个粘贴标记。
- **界面语言**：`language` 为 `auto` 或 `zh…` 时提示用中文，否则用英文。这是对"产品文字用英文"的例外，因为这是个人用的听写工具。

## 测试

- `tests/unit_tests/figo/planner/test_pi.py`：用一个线程在一对管道上扮演扩展，检查请求和通知、断开后的失败、提问的答复，以及一个阶段里的工具调用、`guard`、`after_edit` 和 `before_stop`。
- `tests/e2e_tests/test_pi_extension.py`：真实的 pi（RPC 模式）、真实的扩展、figo 子进程。模型是 `tests/fixtures/pi_scripted_model.ts` 里按脚本回复的假模型，不联网，也不花钱。检查 figo 的工具、路径拦截、gate、运行记录、Esc 确认、状态命令和通知开关。本机没装 pi 时自动跳过。
- `tests/e2e_tests/test_pi_tui.py`：用 pty 启动真实 TUI，在一个临时 git 仓库里检查 footer 没有分支、F2 切模式、80 列下模式提示完整、开跑后 footer 出现 `figo ·`，以及工具行显示人话动作。没有 pty/pi/git 时跳过。
- `tests/unit_tests/figo/cli/test_pack_view.py`：用假 renderer 测 `figo view` 写 PNG 和图片路径，不启动浏览器；`test_status.py` 覆盖 status 和 non-ASCII 路径。
- pi e2e 的 `history`/`view`/`revise` 用例：在真实 pi 和真实浏览器里看 pack 列表、当前图，以及 revise 的编辑-保存-不重跑路径。
- `pi/` 里运行 `npm install && npm run check` 做 TypeScript 类型检查。`node_modules` 不进 git。
- `pi/` 里运行 `npm test`：扩展的状态、footer、标题、通知和 pi-voice 的单元测试（`node:test`，不联网）。真实快捷键和录音要在 pi 里手动验证。

## 下一步

- **A（长跑陪伴）**：footer、终端标题、通知、`/figo-status`、Esc 确认和 TUI smoke test。
- **B（选图原生 UI）**：TUI 的候选图选择器，数字键、预览、`t` 打字、`d` 用推荐；已在 `picker.ts`。
- **C（pi 原生整合）**：工具行的人话渲染、`FIGO_SIDE_MODEL`、`/figo-ask` 的实际模型标注。
- **D（交付闭环）**：`/figo-view`、`/figo-export`、`/figo-revise`、`/figo-history`。
- 还没做：生图模型单价和预算上限（Q4.C 只要显示、不确认）；等有可靠价格再加。
