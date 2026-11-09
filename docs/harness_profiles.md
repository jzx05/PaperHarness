# Harness profile

profile 决定 agent 能看到什么、能调用什么，对应第一阶段的消融阶梯："直接代码绘图"之上，每加一层 harness 职责，带来多少可测量的改善？

| profile | `render` 返回 | 额外工具 | finish 守卫 |
| --- | --- | --- | --- |
| `code` | revision 编号；解析或渲染错误 | `restore_revision` | 否 |
| `render` | + 渲染图 | + `view_revision` | 否 |
| `inspect` | + 场景摘要、检查结果（最多 25 条）、ID 叠加图 | + `inspect_objects`、`diff_revisions` | 是（最多拒绝两次） |
| `fill` | + 海报每个面板和栏的填充档位计数（只限海报） | + `measure_fill`：只列出内容用量不在目标区间 0.90–1.00 的面板和栏，附带要增减的像素，以及要改的面板源码原文 | 是 |
| `ops` | 同 `inspect` | + `set_text`、`set_attributes`、`move_objects`、`delete_objects`、`add_node`、`connect` | 是 |

所有 profile 都有文件工具（`read_text_file`、`write_text_file`、`list_dir`）、论文工具（有论文时）和 `finish`。Claude Code 和 Codex 还会用各自的原生文件工具直接改源码。`ops` 在自由改代码之外增加语义操作，与 `inspect` 对照，回答"结构化操作带来什么"。poster 任务暂无语义操作，不支持 `ops`。`fill` 只对海报有意义：配图没有面板，figure 任务不接受这一档。`ops` 也打开了填充测量，海报以后有了语义操作时同样适用。

## 默认档位

命令行（`run`、`mcp`）不指定 `--profile` 时，按任务给全套工具：方法图用 `ops`，海报用 `fill`。这是正常使用时的配置：primitive 都开放，每一步做什么由 agent 自己决定。更低的档位只用于消融实验，需要显式指定。任务通过 `TaskSpec.default_profile` 声明自己的默认档位。

## 不变量

- revision 的记录和 verdict 的计算与 profile 无关：解析、测量、检查完全相同，只是返回给 agent 的内容不同。
- `code` 和 `render` 下，toolkit 仍然在后台计算 scene 和检查，但会话期间这些结果只保存在内存里，不写入 `.paperharness/`（manifest 里也没有检查计数），toolkit 关闭时再补写，避免 agent 用自己的文件工具读到。
- 海报的填充测量（`fill.json`）在每次 capture 时都会计算。`fill` 以下的档位看不到它，会话期间同样只保存在内存里，toolkit 关闭时再补写。
- 最终 verdict 总会补一张渲染图，供人工评审。verdict 记录几何来源（`geometry`）；实验请显式使用 `--renderer playwright`，保证不同机器上的 verdict 可比。

## 已知的信息泄漏

做严格消融时需要注意：

- Claude Code 的 `Read` 工具可以直接读图片文件。`code` profile 下 toolkit 不生成渲染图，但旧 revision（例如来自别的 profile 的会话）里可能已经有图和报告。每个条件请使用全新的 workspace。
- 开启 `--allow-bash` 后，agent 可以自己调用渲染工具（如 `rsvg-convert`）。默认不开启。
- Codex 会读取 `CODEX_HOME` 下的用户配置。受控实验请指向一个干净的目录。

## 新增 profile

在 `paperharness/tools/profile.py` 中加入定义；同步修改 `paperharness/prompt/common.py`，让 prompt 描述的反馈与实际一致；跑通 prompt 与工具一致性测试。
