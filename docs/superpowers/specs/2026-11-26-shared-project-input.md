# 共享项目输入与第二张图

2026-11-26。目标：一个论文项目只保存一份论文输入和抽取；同一项目可以新建第二张图。

## 决定

- 项目根持有共享的 `input/paper.pdf` 或 `input/idea.md`，以及 `extracted/`。
- 每个 figure pack 保留自己的 `input/sketch.png`、`input/brief.json`（以及 `references/`、`notes/`、`blueprint/` 等）。
- figure pack 的 `extracted/` 是指向项目根 `extracted/` 的符号链接。这样提示词和文件工具里的 `extracted/...` 相对路径不变。
- `pack.pdf_path`、`pack.idea_path` 指向项目根 `input/`；`pack.input_dir` 仍是 figure 自己的 input，放 sketch/brief。
- 文件工具额外允许读项目根的 `extracted/`；写仍然只允许 figure pack。
- 旧的独立 pack 不变，仍有真实的 `input/` 和 `extracted/`。

## 第二张图

`figo new` / `/figo-paper` 的输入可以是已有项目根：

```bash
/figo-paper packs/tinyloop --figure "training loop"
```

发现 `project.json` 时，复用项目根的论文和抽取，只在 `figures/fig-<slug>/` 新建 pack，不重新下载或抽取；新 figure 成为当前 figure。没有 `--figure` 时报错并提示用法；`--pack`、`--mask` 不能和项目输入一起用。figure id 冲突时加数字后缀。

## 非目标

- 不迁移已有项目（当前旧 pack 是独立格式）。
- 不改变 `/figo-edit` 的编辑包和上下文规则。
