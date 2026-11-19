# 技能（skills）

技能装的是"怎么做"：怎么问清需求、怎么写生图提示词、怎么按某种版式构图、怎么还原蓝本。提示词只写任务、工具和 harness 会检查的规则。同一条规则只写一处。

## 机制：照 Claude Code 和 Codex 的做法（2026-11-18 定）

Claude Code 和 Codex 都遵循同一个开放标准 Agent Skills，核心都是**按需展开**：会话开始时只列出技能目录，agent 判断任务用得上哪个，再去读那个技能的全文。我们照这个做，并且所有后端用同一套：

1. **技能目录**：一个技能一个文件夹，里面一个 `SKILL.md`。开头写 `name` 和 `description`，下面是正文。正文提到的附属文件（`references/`、`assets/`）放在同一个文件夹里。
2. **按阶段列出**：`metadata.phases` 写明这个技能在哪个会话里列出，可以是 `spec`、`draw` 或两个都写。`metadata` 是标准里留给各家客户端的字段。
3. **提示词里只放目录**：每个会话的系统提示词末尾附一份"技能目录"，列出本阶段技能的名字和描述（`paperharness/skills.py` 的 `catalog`）。
   - 目录超过 8,000 字符（Codex 的默认上限）时，去掉描述，只保留名字。
   - 触发规则照搬 Codex：任务符合某个技能的描述，就必须先完整读它再动手；几个都适用时，用最少的一组。
4. **用工具读**：agent 用 harness 的 `read_skill(name, file?)` 读技能全文，或者读它点到的某个附属文件。
   - 只能读该技能自己文件夹里的文件，与素材包的读取限制无关。
   - 每次读取都计入运行记录的工具调用次数，能看出哪个技能被用过。
5. **不用 agent 自带的技能加载**：Claude Code 的 `Skill` 工具和插件加载都关掉了，所以 Claude Code、Codex 和 DeepSeek 看到的技能、加载方式完全一样。

为什么不用 Claude Code 原生的加载：
- 只有 Claude Code 有这种加载方式，别的后端就只能把技能全文拼进提示词，两边行为不一样；
- 2026-11-18 查出，此前所有 Claude Code 运行里，agent 的工具列表都没有 `Skill`，技能一次也没加载过，却没有任何报错。

改由 harness 自己负责加载之后，加载与否可以测试，也会留在运行记录里。

## 解耦原则

- **技能只写做法**：不引用 `research/` 里的笔记，不写统计数字，不点名范例库里的具体图。统计和出处留在研究笔记里。技能可以随时重写，不受数据更新牵连。
- **找范例用工具**：需要参考图时，技能写的是怎么检索（`find_exemplars` 加上 `structure`），具体用哪几张图由当次检索决定。
- **描述就是触发条件**：`description` 要写清"什么时候用"，agent 只凭目录里的描述决定读不读。
- **一条规则只写一处**：比如四种版式的写法在 `layout-*` 里，`image-prompt` 只说"每个方向读对应的版式技能"。

## 现有技能（`paperharness/figure/skills/`）

| 类别 | 技能 | 阶段 |
|---|---|---|
| 流程 | `intent`（问清需求）、`image-prompt`（写生图提示词）、`read-exemplar`（读懂范例图，写出借鉴清单） | spec |
| 流程 | `trace-blueprint`（还原蓝本、修改 SVG） | draw |
| 版式 | `layout-pipeline-inset`、`layout-stage-panels`、`layout-stacked-rows`、`layout-method-shaped` | spec、draw：规格阶段用来写提示词，绘图阶段用来还原 |
| 领域风格 | `style-agent-reasoning`、`style-vision-perception`、`style-generative-learning`、`style-science-applications` | spec |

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

1. **资料收集**：从论文里取出方法图、图注和方法节，放进范例库（`paperharness/library/`）。
2. **范例库**：一张张具体的图，人工审过才用；写规格时每个方向检索一张，agent 读懂后写成借鉴清单，和图一起发给该方向的生图请求。
3. **技能**：从范例库归纳出的做法。

更新的流程：
1. 范例库扩充；
2. 重新标注版式和风格（标注表见研究笔记）；
3. 重新统计；
4. 必要时修改或新增技能。

技能本身不依赖范例库的内容，所以范例库换了数据，技能不用跟着改，直到统计显示某条做法该改为止。

## 新增一个技能

1. 在 `paperharness/figure/skills/<name>/SKILL.md` 写好 front matter：`name` 和文件夹同名；`description` 写"是什么、什么时候用"；`metadata.phases` 写阶段。
2. 正文写做法，遵守上面的解耦原则；较长的细节放进 `references/`，正文里点到即可。
3. 运行 `tests/unit_tests/paperharness/test_skills.py`：它检查每个技能都有名字、描述和合法的阶段，并且出现在对应阶段的目录里。
