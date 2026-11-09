# Harness VLA / RPent memory 核查

核查时间：2026-11-08。源码提交：`c41c0e6c3dc44e3347070ac1361bc2c288901873`。只读检查仓库，未运行机器人、模型或基准；论文来自已获取的 `/tmp/harness_vla.txt`（arXiv:2607.08448v5）。遵循仓库 AGENTS.md：以实现及调用者核实行为，明确文档不一致。

## 核心判断

**这里的“学习”主要是累积、选择、读取外部经验文件，再由冻结模型在上下文中使用；不是 memory 模块执行梯度训练。** 论文主张固定小型 primitive library，学习其适用条件、组合顺序与恢复策略；并非部署时自动生成新 primitive。当前 RPent 有独立的 Flywheel 数据收集/导出路径，不应将其和文件记忆混为“自动持续训练”。

## 论文说什么

- [论文摘要、§2、附录B](https://arxiv.org/html/2607.08448v5)：固定 VLA 权重，将其作为局部接触动作 `vla_act`，和解析动作组合；explicitly “without fine-tuning or deployment-time primitive expansion”。记忆学习的是如何调用已有动作。
- [附录A、E.3–E.4](https://arxiv.org/html/2607.08448v5)：Task Specific Memory 为成功任务 audit JSON + primitive JSONL；audit 提供策略与失败解释，JSONL提供执行顺序；Global Memory 存跨任务成功规则与失败模型。必须依据当前观察重新确定坐标，而不是照搬 reference scene 坐标。
- [附录C.1–C.5](https://arxiv.org/html/2607.08448v5)：LIBERO/LIBERO-Pro 使用 seed 0 探索，报告 seed 1–10；RoboCasa seed 0 探索、1–5测试。RoboTwin 的“zero-shot”是 clean memory 向 randomized transfer，并非完全不使用 memory。Goal 严格 zero-shot 则移除目标设置相关 task/global memory（§3.2）。
- [附录G](https://arxiv.org/html/2607.08448v5)：Flash Mode(max) 在相同 ten-seed batch 上选最优卡并报告成绩，论文明确承认它是 retrospective best-card，**不是独立 held-out 验证**。不能把该速度/成功率直接当成泛化证明。

## 当前代码事实（相对上述 commit 的行号）

| 问题 | 事实与来源 |
|---|---|
| 实际存储 | `rpent/memory/manager.py:40–76` 解析 Markdown YAML frontmatter；`:232–236` 三层目录 `global`, `task-family`, `task-specific`；`:300–308` 复制 JSON/JSONL。**当前代码比论文两大类多 task-family 中间层**。 |
| 记忆生成 | `robots/libero/prompts/explore.py:79–112` 要求每次尝试写 `wip`，成功后才提炼 task-family/global；`:221–246` 失败尝试独立 JSON 及工作笔记；`:295–312` 成功 audit 必须和 runner 导出的实际轨迹一致；`:364–390` global 需要适用条件、机制/未知原因、可反驳条件。 |
| 检索 | `robots/libero/prompts/explore.py:183–205` 先 task-family，再 MEMORY.md 索引及少数 global 文件；`evaluate.py:531–556` 指定 task pair、task-family、global 路径；`rpent/memory/manager.py:317–360` 从 frontmatter 生成 Markdown 链接索引。这里是 agent 文件选择/读取，未见 embedding/vector retriever。 |
| 写入隔离 | `robots/libero/robot_spec.py:153–158` exploration 使用 `inbox_write`，evaluation 使用 `read_only`；`rpent/memory/manager.py:183–210` 只允许写当前 cell inbox，published corpus 不可由这些文件工具写。`rpent/tools/common.py:38–81` 文件工具调用授权方法。注意这是这些工具中的约束，不能据此宣称全操作系统强沙箱。 |
| 探索与评估 | `robots/libero/toolkit.py:120–125` 只在 exploration 注册 reset，`:157–180` 限制未用完尝试就 finish/超额 reset；`evaluate.py:452–502` 单次评估禁止 reset。`robot_spec.py:227–230` 每 session 默认5次尝试。 |
| 真实成功来源 | `robots/libero/toolkit.py:204–209` 成功来自环境 record.terminated；`rpent/cli/main.py:657–664` 使用 toolkit.solved 决定导出 recipe；`:767–780` 调用 merge 时传入该 solved，而不是相信 planner finish 文本。 |
| 发布 | `robot_spec.py:220–224` 默认 auto-merge 开启；`rpent/cli/main.py:767–780` 正常 exploration 结束就调用 merge。`rpent/memory/manager.py:254–292` 校验/合并 inbox 顶层 md，冲突正文归档且保留旧正文；`:300–308` 成功且文件齐全才复制 task audit+recipe。 |
| 置信度 | `rpent/memory/manager.py:99–122` 将 evidence cells 合并：≥3 cells且≥2 task identities => verified，≥2 cells => probable。它是计数启发式，**不等价于独立实验验证或统计置信度**；`:56–76` 验证格式、必填字段，未验证证据文件所述结论。 |
| 版本 | `robots/libero/memory.py:35–38,83–99` 按 planner/model 选择文件语料版本；`:173–186,272–315` pin HF commit，manifest + SHA256验证，revision隔离缓存。这个 model-specific memory version 是语料选择，不是模型训练。 |
| Flywheel | `robots/libero/flywheel.py:27–43` 记录图像、8维state、7维action，terminated作success；`rpent/flywheel/cli.py:24–69` 命令只有 validate/export-lerobot；`rpent/flywheel/export.py:49–63,75–85,112–124` 校验完整 episode，仅导出成功轨迹前缀。它提供训练数据，所查路径没有训练器或自动更新权重闭环。 |

## 代码与论文/提示词的差异及局限

1. **“人审后合并”不是当前默认**：explore.py:265–268 仍说 human merges；实际 robot_spec.py:220–224 默认 auto merge。这是确定的提示词/实现不一致。
2. **global/task-family 的 solved gate 主要在提示词**：manager.py:254–292 合并草稿不检查 solved；solved 仅约束`:302`的 task pair。若未成功 agent 错写正式草稿，merge仍可能发布。不能把“只晋升验证结论”视为完整强制保证。
3. **corroboration 通路不闭合**：explore.py:393–405让 agent 写 `corroborations.jsonl`；manager.py:254仅处理顶层 `*.md`，所查 rpent 中无 corroborations 消费逻辑。计数晋升来自同ID md合并，不是这份JSONL。
4. **已有任务轨迹不自动择优替换**：论文附录A说后来更短/可靠的轨迹可以替代旧轨迹；manager.py:305只在audit和recipe都不存在时复制，当前该函数不会自动比较、替换现有成功pair。
5. **读取审计不是完整实现**：manager.py:176–177的 `record_read` 基类是空方法；提示词要求 audit strategy_notes 记录文件名，不能等同于不可伪造的检索审计。
6. **成功不等于机制被证明**：收录成功样例也可能只是偶然、过拟合场景或产生有偏解释。特别是 confidence 字段、全局成功经验必须另外做复验，不能只靠模型自我总结。
7. **固定 primitive 是论文实验设计，不是所有未来工程都禁止扩展**：当前 `evaluate.py:570–583`列固定动作，另有 enable_direct_action 可选接口。开发者扩展工具与部署 agent 自动学习新工具是不同命题。

## 向“论文配图 + 可编辑 + poster”系统迁移的建议（设计推论，非论文已证明结果）

- 借鉴“稳定操作集 + 经验证经验 + 当前内容重新绑定”，不要直接宣称图像模型等价于 VLA。可固定 `parse_content / create_node / modify_layout / generate_asset / render / validate / export` 等操作；经验记录何时用哪种路径、具体失败与修复。图像生成用于素材，结构化文档/scene graph保留文本、连线、数据与布局编辑性。
- 三层记忆可映射为：**项目**（该论文图/海报的源内容、对象ID、修改历史、成功操作记录）、**任务族**（方法图/实验图/poster版式的策略与局限）、**全局**（字体、溢出、对比度、导出兼容性等跨项目规则）。记忆复用语义结构/约束，重新绑定新论文实体、尺寸和内容，不能复制旧数据或旧坐标。
- 写入闭环应明确分为：原始轨迹与失败事实 → 候选经验 → 自动客观检查 + 必要人工审阅 → 发布版本。objective checks 可覆盖文本/数据忠实性、边界溢出、可编辑对象存在、字体与导出 round-trip；审美判断另列，避免一个“success”位掩盖全部质量。
- 为每条经验保存输入类型、工具/model版本、artifact hash、适用条件、反例、验证报告与来源轨迹；将“多次引用”和“新样本复验成功”分开计数。固定记忆快照后在未见论文、未见版式、未见编辑要求上评估；至少对比无记忆/仅项目轨迹/完整记忆，测质量、修改成功率、成本、时延。
- 新 skill 若只是稳定操作的组合模板，可以作为 memory/recipe；若需要新执行能力，应走独立工具版本开发及验证。不要把任意增长的 skill 库当成 Harness VLA 固定接口机制的原样复现。
