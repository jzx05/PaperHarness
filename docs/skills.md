# 技能（skills）

技能装的是"怎么做"：怎么问清需求、怎么写生图提示词、怎么按某种版式构图、怎么还原蓝本。提示词只写任务、工具和 harness 会检查的规则。同一条规则只写一处。

## 机制：照 Claude Code 和 Codex 的做法（2026-11-18 定，2026-11-25 起只有 pi）

Claude Code 和 Codex 都遵循同一个开放标准 Agent Skills，核心都是**按需展开**：会话开始时只列出技能目录，agent 判断任务用得上哪个，再去读那个技能的全文。figo 照这个做，pi 里的每个 agent 会话共用一套：

1. **技能目录**：一个技能一个文件夹，里面一个 `SKILL.md`。开头写 `name` 和 `description`，下面是正文。正文提到的附属文件（`references/`、`assets/`）放在同一个文件夹里。
2. **按阶段列出**：`metadata.phases` 写明这个技能在哪个会话里列出，取值为 `spec`、`style`、`draw`、`plan`、`reconstruct`、`poster-fill` 中的一个或几个（`style` 会话为每个方向挑一组范例，见 [design.md](design.md) §9）。技能按归属分四个目录（2026-11-26）：只有方法图用的在 `figo/figure/skills/`；只有 `/figo-edit` 用的在 `figo/edit/skills/`（计划会话的 `edit-plan`、还原的 `reconstruct-figure`，[edit.md](edit.md)）；只有 `/figo-poster` 用的在 `figo/poster/skills/`（填充阶段的 `poster-fill`、`poster-writing`）；多个任务共用的（`trace-blueprint`、`place-icons`、四个 `layout-*`）在 `figo/skills/`，和加载器放在一起。一个会话列出本阶段的共用技能加本任务的技能；同一个名字只在一个目录里出现。`metadata` 是标准里留给各家客户端的字段。开发侧技能（`.agents/skills/`、`.claude/skills/`）不走这套加载器，不在本文范围。
3. **提示词里只放目录**：每个会话的系统提示词末尾附一份"技能目录"，列出本阶段技能的名字和描述（`figo/skills/__init__.py` 的 `catalog`）。
   - 目录超过 8,000 字符（Codex 的默认上限）时，去掉描述，只保留名字。
   - 触发规则照搬 Codex：任务符合某个技能的描述，就必须先完整读它再动手；几个都适用时，用最少的一组。
4. **用工具读**：agent 用 harness 的 `read_skill(name, file?)` 读技能全文，或者读它点到的某个附属文件。
   - 只能读该技能自己文件夹里的文件，与素材包的读取限制无关。
   - 每次读取都计入运行记录的工具调用次数，能看出哪个技能被用过。
5. **不用 agent 自带的技能加载**：技能只走目录加 `read_skill`，不依赖 agent 自带的加载方式，也不会混进用户自己的技能（pi 的系统提示词整段替换，见 [pi.md](pi.md)）。

为什么不用 agent 原生的加载（当时是 Claude Code 的 `Skill` 工具，后端已删）：
- 不是每个 agent 都有这种加载方式，行为会不一样；
- 2026-11-18 查出，此前所有 Claude Code 运行里，agent 的工具列表都没有 `Skill`，技能一次也没加载过，却没有任何报错。

改由 harness 自己负责加载之后，加载与否可以测试，也会留在运行记录里。

## 解耦原则

- **技能只写做法**：不引用 `research/` 里的笔记，不写统计数字，不点名范例库里的具体图。统计和出处留在研究笔记里。技能可以随时重写，不受数据更新牵连。
- **找范例用工具**：需要参考图时，技能写的是怎么检索（`find_exemplars` 加上 `structure`），具体用哪几张图由当次检索决定。
- **描述就是触发条件**：`description` 要写清"什么时候用"，agent 只凭目录里的描述决定读不读。
- **一条规则只写一处**：比如四种版式的写法在 `layout-*` 里，`image-prompt` 只说"每个方向读对应的版式技能"。

写或改一个技能时，依次检查：

- **描述是触发条件**：说清"什么时候用"，只列真正不同的分支，不写正文已有的身份说明。
- **步骤优先**：第一屏直接给做法；定义、例外、长清单推到需要时再读的位置。
- **每步有完成条件**：agent 能判断"做完没有"，不能只写"理解清楚"。
- **不重复 prompt**：gate、工具、文件格式等 harness 已强制的规则不再写进技能。
- **参考可展开**：长表、枚举和概念清单放 `references/`，正文只留入口。

## 现有技能

| 目录 | 类别 | 技能 | 阶段 |
|---|---|---|---|
| `figo/skills/`（共用） | 流程 | `trace-blueprint`（还原蓝本、修改 SVG）、`place-icons`（从精选图标库挑图标、定颜色大小位置；`references/concepts.md` 是概念清单，由 `figo icons curate` 按 `icons/concepts.json` 生成） | draw、reconstruct |
| `figo/skills/`（共用） | 版式 | `layout-pipeline-inset`、`layout-stage-panels`、`layout-stacked-rows`、`layout-method-shaped` | spec（前三个，用来写提示词）、draw、reconstruct；`layout-method-shaped` 只用于后两者 |
| `figo/figure/skills/` | 流程 | `intent`（问清需求）、`image-prompt`（写生图提示词） | spec |
| `figo/figure/skills/` | 流程 | `induce-style`（每个方向挑一组同版式的范例，归纳出它们共有的风格，写成风格契约）、`read-exemplar`（读懂一张范例图；`figo library analyze` 入库时也按它的 "Read" 一节分析） | style |
| `figo/figure/skills/` | 流程 | `write-memory`（门槛错误清完后，把经验写进素材包的 `notes/memory/`，通过后合并进记忆） | draw |
| `figo/figure/skills/` | 领域风格 | `style-agent-reasoning`、`style-vision-perception`、`style-generative-learning`、`style-science-applications` | spec |
| `figo/edit/skills/` | 流程 | `edit-plan`（把编辑请求问清、写成计划） | plan |
| `figo/edit/skills/` | 流程 | `reconstruct-figure`（把图片还原成可编辑 SVG 的取舍） | reconstruct |
| `figo/poster/skills/` | 流程 | `poster-fill`（按报告补内容或用手段）、`poster-writing`（海报文字怎么写） | poster-fill |

四种版式的来由见 `research/ref_layouts_2026-11.md`：对范例库 298 张参考图做了统计，这四种合计占 82%。领域风格同样来自那次统计，按 PaperBanana 的四个主题分别归纳。

## 计划中的技能

| 类别 | 技能 | 阶段 | 什么时候做 |
|---|---|---|---|
| 数据小图画法 | 图片缩略图、token 网格、3D 特征堆叠、热力图和注意力、点云和 3D、曲线图、节点网络、文本片段和对话气泡、机器人和图标、分子和生物 | spec、draw：怎么在提示词里描述；在 SVG 里用矢量重画还是从蓝本裁图 | 范例库扩充后，每类有足够的例子时 |
| 领域风格细分 | 按 CCF-A 的 17 个主题（`research/ccf_a_tracks_2026-11.md`）细分现在的四个领域风格 | spec | 范例库换用 17 个主题之后 |
| 其他 | 公式排版、检索范例、回应视觉评审、修订 | 各阶段 | 现在散在提示词里，需要时再拆出来 |

技能数量超过几十个、目录放不下时，再照 Codex 正在试验的做法加一步预选：按会话的条件（论文主题、选定的版式）先挑出候选，再列进目录。范例库的 BM25 检索可以复用。

## 和范例库、资料收集的关系

同一份知识有三种形态，各管各的：

1. **资料收集**：从论文里取出方法图、图注和方法节，放进范例库（`figo/library/`）。
2. **范例库**：一张张具体的图，人工审过才用；写规格时每个方向检索一张，agent 读懂后写成风格契约，和用户选的 1 张参考图一起发给该方向的生图请求。
3. **技能**：从范例库归纳出的做法。

更新的流程：
1. 范例库扩充；
2. 重新标注版式和风格（标注表见研究笔记）；
3. 重新统计；
4. 必要时修改或新增技能。

技能本身不依赖范例库的内容，所以范例库换了数据，技能不用跟着改，直到统计显示某条做法该改为止。

## 新增一个技能

1. 在任务自己的技能目录（`figo/figure/skills/`、`figo/edit/skills/`、`figo/poster/skills/`，共用的放 `figo/skills/`）下建 `<name>/SKILL.md`，写好 front matter：`name` 和文件夹同名；`description` 写"是什么、什么时候用"；`metadata.phases` 写阶段。
2. 正文写做法，遵守上面的解耦原则；较长的细节放进 `references/`，正文里点到即可。
3. 运行 `tests/unit_tests/figo/skills/test_skills.py`：它检查已有技能的名字、描述、阶段和目录；新增任务时把该任务的技能目录也加进这个测试。
