# 执行记忆（M9 程序经验）

照 Harness VLA 的思路：模型不动，harness 学。一条记忆从运行里来，先由环境按今天的检查重放核实，才给 agent 看。第一种记忆是**修复配方**：某个门槛检查的错误以前是怎么修好的。代码在 `figo/memory/`，2026-11-20 搭好框架。

## 记录

每条记忆是项目里 `memory/` 下的一个 Markdown 文件（`/home/xin/codes/PaperHarness/memory/`，和 `library/` 并列；设了 `FIGO_HOME` 才放到别处），随仓库提交；一个检查项对应一条（`repair-edge-anchors` 管 `edge_anchors`），同类的修复都并进这一条。

```markdown
---
id: repair-edge-anchors
kind: repair
check: edge_anchors
status: candidate | verified | published
title: Fixing edge_anchors
evidence: <证据 id>, <证据 id>
---

## Applies when      什么情况下用（抽取时附上原始错误信息做例子）
## Does not apply    什么情况下别用
## Recipe            做法：按对象角色写，agent 照自己这条检查项点名的对象重新绑定，不抄坐标
## Evidence          每条证据一行：素材包、revision、做这一步的工具
```

front matter 只用扁平的 `key: value`（合法的 YAML），和技能文件共用 `figo/utils/frontmatter.py`，核心不加 YAML 依赖。

每条证据是 `memory/evidence/<证据 id>/` 下的一个文件夹：`before.svg`、`after.svg`、`diff.patch`、冻结的 `figure_spec.json`，以及 `repair.json`（素材包、前后 revision、工具、清掉的错误信息和对象）。

## 生命周期

pi 里用 `/figo-memory <操作>`，命令行是 `figo memory <操作>`。

| 命令 | 做什么 | 状态变化 |
|---|---|---|
| `figo memory extract <素材包>...` | 从 revision 历史里挖修复，存证据，没有记忆的检查项起草一条候选 | → `candidate` |
| `figo memory verify [id...]` | 在浏览器里重放每条证据：修复前要测出这个检查的错误，修复后要没有 | 全部成立 → `verified`；有一条不成立 → 退回 `candidate`（已发布的也退回，不再给 agent 看） |
| 人或 pi 写好三节 | `Does not apply` 和 `Recipe` 起草时以 `TODO` 开头 | — |
| `figo memory publish <id>` | 只收已验证、三节都写好的 | → `published` |
| `figo memory list` | 每条的状态、证据数、没写的节 | — |

已验证的记忆加了新证据，会退回 `candidate`：新证据还没人重放过。

**什么算一次修复**（`figo/memory/evidence.py`）：相邻两个测量过的 revision 之间，某个检查的错误全部消失，且

- 这一步不是整体替换的工具（`submit_layout`、`restore_revision`）：编译 layout 一次清掉所有覆盖错误，学不到怎么修一处；
- 错误点名的对象修复后还在，排除"把对象删了所以不报错"；
- 这一步没引入新错误。

**重放的限制**（`figo/memory/verify.py`）：只跑这一个检查，spec 类检查带上冻结的 spec；没有冻结的 layout，所以读 layout 的检查可能重放不出来，这样的证据不成立，记忆留在候选。

## 运行里怎么用

- 绘图会话启动时读已发布的记忆（`AgentOptions.memories`）。一条都没有就不注册 `read_memory`，提示词也不提它。
- 有已发布记忆的检查项没过时，三处反馈都会在检查项后面附一行 `A verified fix exists for edge_anchors: read_memory(id='repair-edge-anchors')`：工具调用后的观测（`memory` 字段）、`after_edit` 的文字、门槛打回（`before_stop` 和 `finish_refused`）。
- `read_memory` 只返回适用条件、不适用条件和做法，不给证据。
- 运行记录 `result.json` 的 `memory` 字段写这次能读到的记忆 id 和它们全文的 sha256。评测时用 `figo new|resume --memory <冻结的文件夹>` 指定快照。

## 第一次试跑（2026-11-20）

在当时的 33 个素材包上抽取：11 个检查项、41 条证据，共 3.8 MB；重放 39 条成立，10 条记忆进入 `verified`。`group_containment` 有 2 条重放不出来（检查读 layout），留在候选。

这批数据没有留下：那些素材包是旧代码跑的（旧的表示约定和工具），修法不一定适用于现在的代码，而素材包又没记录代码版本，没法自动筛。以后只对现在代码跑出来的素材包运行 `extract`。

## 还没做

- 起草 `Recipe`：现在靠人或 pi 读 `diff.patch` 来写；下一步可以加一个 pi 技能，或者让裁判模型按证据起草，人审后发布。
- 很多修复发生在 `submit_layout` 之后的第一次整改里，一步同时修了好几个检查，diff 很大。需要时可以按 diff 大小筛掉。
- 有无记忆的对比实验：同一批论文分别用空快照和发布后的快照跑，比较门槛打回次数、revision 数和花费（M8、M9 的演示）。
