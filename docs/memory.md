# 执行记忆（M9 程序经验）

照 Harness VLA 的思路：模型不动，harness 学。实现照它的 RPent 代码（`research/harness_vla_memory_notes.md` 是 2026-11-08 的源码核查）：分层、agent 自己写草稿、环境判定成功后自动合并、按证据计数定可靠度。代码在 `figo/memory/`，2026-11-22 改成现在的样子。

## 三层记录

每条记录是项目里 `memory/` 下的一个 Markdown 文件（和 `library/` 并列，随仓库提交；设了 `FIGO_HOME` 才放到别处）。运行按 key 取自己的那几条，不检索：

| 种类 | key | 谁读 | 对应 RPent |
|---|---|---|---|
| `repair` | 检查项（`text_overflow`） | 每次绘图 | 全局记忆 |
| `family` | 蓝本的版式（`stacked_rows`，取自这个方向用的范例图） | 同版式的运行 | 任务族 |
| `task` | 论文（输入文件名加内容哈希前 8 位，`2302.03004-2c1c0cc2`） | 同一篇论文的运行 | 单个任务 |

```markdown
---
id: repair-text-overflow
kind: repair
key: text_overflow
status: probable
title: Fixing text_overflow
evidence: text-overflow-20261121-125238, ...
---

## Applies when      什么情况下用
## Does not apply    什么情况下别用
## Recipe            做法：按对象角色写，不写 id 和坐标
## Evidence          证据列表，按 front matter 的 evidence 自动生成
```

front matter 只用扁平的 `key: value`，和技能文件共用 `figo/utils/frontmatter.py`。

## 证据

都在 `memory/evidence/` 下，一条一个文件夹，`record.json` 记下种类（`repair`/`run`）、素材包、时间、代码版本和模型，旁边是它的文件：

- **修复**（`repair` 用），`<检查项>-<修好那一版的时间>`：`before.svg`、`after.svg`、`diff.patch`、冻结的 `figure_spec.json`。
- **运行**（`family`、`task` 用），`run-<开始时间>`：门槛通过的那次绘图会话的工具调用序列 `steps.jsonl`（不含图片）、最终的 `figure.svg` 和 `layout.json`。每条记录各存一份，删一条不影响别的。

**什么算一次修复**（`evidence.py`）：相邻两个测量过的 revision 之间，某个检查的错误全部消失，且这一步不是整体替换（`submit_layout`、`restore_revision`）、错误点名的对象还在、没引入新错误、改动不超过 80 行。

**上限**：每条记录最多 10 条证据。修复满了以后，新证据要更好才替换最差的一条：先比同一个素材包的证据多少，再比 diff 大小；运行满了就丢最早的。

## 可靠度（自动，不靠人）

照 RPent 的计数（`store.level`），但修复要先重放：

| 级别 | 条件 | 运行读不读 |
|---|---|---|
| `candidate` | 证据不到 2 条，或者修复有一条重放不成立 | 不读 |
| `probable` | ≥2 条证据都成立 | 读 |
| `verified` | ≥3 条证据都成立，来自 ≥2 个素材包 | 读 |

三节没写完的记录也不读。重放（`verify.py`）：只跑这一个检查，修复前要测出它的错误，修复后要没有；spec 类检查带上冻结的 spec，读 layout 的检查可能重放不出来。运行类证据不重放：运行结束时门槛已经判过整张图。

## 自动合并

1. 绘图会话的技能目录里有 `write-memory`。agent 把这次的经验写进素材包的 `notes/memory/`（它的 inbox）：`repair-<检查项>.md`、`family.md`、`task.md`，各写三节。
2. 门槛判定通过、交付之后，`learn.py` 自动合并，不看 agent 自己说成没成：
   - 从 revision 里挖修复，加到对应的 `repair` 记录；
   - 把这次运行加到版式的 `family` 记录和论文的 `task` 记录；
   - inbox 里的草稿：记录还没写过就用草稿；已经写过、内容又不一样，**保留旧正文**，草稿存进 `memory/archive/<id>-<时间>.md` 等人看（RPent 合并冲突时也是这样），`figo memory list` 的 "drafts waiting" 列显示数量；
   - 重新计算受影响记录的级别。
3. 没通过的运行什么都不学。
4. 评测（`figo new|resume --memory <冻结的文件夹>`、`figo batch`）只读这份快照，不学，有无记忆的对比才公平。

## 命令

pi 里用 `/figo-memory <操作>`，命令行是 `figo memory <操作>`：

| 命令 | 做什么 |
|---|---|
| `list` | 每条的种类、级别、读不读、证据数、没写的节、待看的草稿 |
| `learn <素材包>...` | 和运行通过后自动做的一样，用来补学以前的素材包 |
| `verify [id...]` | 重放修复、重新计算级别 |
| `prune [id...]` | 删掉重放不成立的修复证据，标识记进 `memory/rejected.txt`，以后不再学；证据删光的记录一起删 |

## 运行里怎么用

- 绘图会话启动时取能读的记录（`tools.select`）：全部 `repair`，加上这次版式的 `family` 和这篇论文的 `task`。一条都没有就不注册 `read_memory`，提示词也不提。
- 提示词里有一节 "Memory"，每条一行：id、级别、证据数、讲什么，agent 可以事先就读。
- 有 `repair` 记录的检查没过时，工具调用后的观测、`after_edit`、门槛打回三处都在后面附一行 `A probable fix exists for text_overflow: read_memory(id='repair-text-overflow')`。
- `read_memory` 只返回三节和级别，不给证据。
- 运行记录 `result.json` 的 `memory` 字段记下读到的记录 id 和全文的 sha256；`code` 字段记 figo 的 commit。

## 现状（2026-11-22）

4 个现在代码跑出来、通过门槛的素材包：7 条 `repair`（`text_collision` 2 条证据，是 `probable`，运行会读；其余各 1 条，是 `candidate`），2 条 `family`（`stacked_rows`、`pipeline_with_inset`，各 2 次运行，三节还没人写），4 条 `task`。这几次运行早于 `write-memory` 技能，没有草稿；以后的运行会自己写。

2026-11-20 第一次试跑的数据没有留下：那批素材包是旧代码跑的，又没记代码版本。

## 还没做

- 有无记忆的对比实验：同一批论文分别用空快照和现在的快照跑，比较门槛打回次数、修改轮数、花费和评分（M8、M9 的演示）。
- 失败也是信息：RPent 记录失败的尝试和失败模式，这里只学通过的运行。
