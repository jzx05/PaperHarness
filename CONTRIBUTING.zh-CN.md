# 开发指南

[English](CONTRIBUTING.md) | 简体中文

Figo 以 [Apache License 2.0](LICENSE) 开源。本文是开发约定，项目定位和各项决策见 [docs/design.zh-CN.md](docs/design.zh-CN.md)。参与者都遵守[行为准则](CODE_OF_CONDUCT.md)；安全问题按 [SECURITY.md](SECURITY.md) 私下报告，不要发公开 issue。

## 环境

目标平台是 Linux（用户的项目在中文路径 `科研项目` 下）。

```bash
uv sync --frozen --all-extras                # figo、全部 extra 和开发工具，版本由 uv.lock 锁定
.venv/bin/playwright install chromium
npm ci --prefix pi                           # pi 扩展的类型检查和测试
.venv/bin/pre-commit install
```

始终装全部 extra：真实运行需要 `figo[all]`，而仓库的 `.venv` 和从这里启动的 pi 共用，少带 extra 的 `uv sync` 会弄坏正在跑的任务。同步时一律加 `--all-extras`。

也可以在开发容器里打开仓库（VS Code 的 "Reopen in Container"）：`.devcontainer/devcontainer.json` 会构建 Dockerfile 的 `full` 镜像，把仓库挂载到 `/work`，并把 pi 扩展的依赖装进一个单独的卷（宿主机上的 `pi/node_modules` 不受影响），打开后就能直接跑 `poe check`。宿主机设置的代理（`HTTPS_PROXY`）会传进容器。它不需要任何 key；真实运行仍然要你自己的 `config.toml` 和 pi 的 `models.json`。

常用命令都是 [Poe the Poet](https://poethepoet.natn.io/) 任务，定义在 `pyproject.toml` 的 `[tool.poe.tasks]`，CI 跑的也是这些任务（`.venv/bin/poe` 列出全部）：

| 任务 | 做什么 |
|---|---|
| `poe check` | CI 跑的全部检查，依次是下面各项 |
| `poe lint` / `poe format` | ruff 检查 / 自动修复和格式化 |
| `poe typecheck` | pyright（basic）检查 `figo/` |
| `poe core` | 屏蔽全部 extra 后，每个模块都能导入、每个 `--help` 都能生成 |
| `poe test` / `poe e2e` | 单元测试 / 端到端测试，并行运行 |
| `poe cov` | 带分支覆盖率跑全部测试，写 `coverage.xml`；低于 `fail_under`（85%）即失败，门槛只升不降 |
| `poe pi` | pi 扩展的 tsc 和测试 |
| `poe hooks` | 对全部文件跑一遍 pre-commit |

pre-commit 的 gitleaks 和 actionlint 首次安装时要从源码编译 Go 程序。访问不了 `proxy.golang.org` 的网络先设 `export GOPROXY=https://goproxy.cn,direct`。

浏览器用 Playwright 自带的 Chromium，不依赖系统浏览器。Python 最低要求 3.12。

## 开发约定

- **改动聚焦**：功能、重构、全仓清理分开提交。
- **精简可读**：一个模块只做一件事，命名直白，控制流直接，不为假想的需求加选项。设计不再需要的代码直接删掉，不留开关。
- **代码放对位置**：方法图专属的放在 `figo/figure/`，通用的放在 `figo/` 下职责匹配的模块。修改共享接口前，先检查所有调用方和子类。
- **按角色命名模块**：三个任务包（`figure`、`edit`、`poster`）的名字都按角色来，一张表在 [AGENTS.md](AGENTS.md) 的「Module names」：`pack.py`（状态目录和读写）、`spec.py` / `plan.py`（冻结的输入）、`compile.py`（确定性的输入到产物）、`measure.py`（测量）、`gate.py`（决定过不过的发现）、`toolkit.py` 和 `<阶段>_tools.py`（agent 的工具）、`prompts.py`（提示词）、`session.py`（一个 agent 阶段的运行）、`pipeline.py`（不是单个 agent 会话的流程）、`rounds.py`（用户的多轮）、`report.py` / `feedback.py`（事后给人看 / 回给 agent 的），只做一样东西的阶段模块按那样东西命名（`blueprint.py`、`crops.py`）。一个包有多个阶段就按阶段拆子包（`edit/revise/`、`edit/reconstruct/`），共用的留在根上。同一个角色不留第二个名字：`checks.py` 就是 `gate.py`，`spec_toolkit.py` 就是 `spec_tools.py`。
- **可选依赖在使用处导入**：Playwright、PyMuPDF 都在用到的地方导入，保证 `import figo` 和 `--help` 在只装核心依赖时也能工作。
- **Linux 优先**：
  - 文本文件一律显式用 UTF-8 读写，路径用 `pathlib`，并支持中文路径。
  - 优先用 pip 能装的库和 Playwright 自带的 Chromium。确实需要的系统程序（TeX Live 等）装进 `Dockerfile`，只在用到的地方调用，缺失时给出明确的错误，或者跳过并写进报告；pip 包能替代的不引入（PyMuPDF 替代 poppler 的 `pdfinfo`、`pdftoppm`、`pdftotext`）。
- **英文产品文本**：意图问题、报告、提示词和图里的文字都用英文；`docs/`、README 和本指南以英文为主，每篇旁边都有中文版（`*.zh-CN.md`），改一个就同步另一个。
- **保持数据兼容**：素材包布局、`pack.json`、`revisions.json`、`result.json` 的字段，是已有素材包和记录的一部分。需要改动时，说明影响和迁移方式。
- **测试随改动提交**：
  - 测试必须离线：不联网、不调模型。需要模型输出时，用 `tests/unit_tests/fake_planner.py` 的回放 planner、桩或 httpx 的 `MockTransport` 代替。
  - 测量一律用浏览器（和正式运行一样）；整条链路的流程测试放在 `tests/unit_tests/`，需要外部 agent 运行时的放在 `tests/e2e_tests/`。
- **代码风格**：
  - Ruff 负责格式和 lint。
  - 公共 API 写类型注解和 Google 风格 docstring。
  - 重要代码写英文注释：协议、并发、单位和坐标系、阈值，以及原因不直观的分支。注释讲为什么、有什么约束，不复述代码；琐碎的代码不加。
  - 运行时信息用项目 logger，不用 `print`（CLI 输出结果除外）。
- **prompt 和工具描述**：面向模型、简短，和实际注册的工具保持一致。

## 提交前检查

```bash
.venv/bin/poe check
```

CI（`.github/workflows/ci.yml`）在每个 PR 和推到 `main` 时运行：

- **Lint and types**：pre-commit 的全部 hook（ruff、空白、大文件、私钥、workflow），以及 pyright。
- **Core without extras**：只装核心依赖，跑 `figo --help` 和 `poe core`；构建出的 wheel 在干净环境里运行一次。
- **Tests**：Python 3.12、3.13、3.14 各跑一遍单元测试和端到端测试，带覆盖率，摘要写进运行页面。
- **pi extension**：tsc 和 node 测试。
- **Secret scan**：gitleaks 扫描全部提交历史。审过的误报记在 `.gitleaksignore`。

lint 规则把下面几条约定交给机器检查（`pyproject.toml` 的 `[tool.ruff.lint]`）：显式 encoding（`PLW1514`）、用 `pathlib`（`PTH`）、不用 `print`（`T20`，CLI 输出除外），以及可选依赖不在模块顶层导入（`TID253`）。最后一条的包名列表也是 `poe core` 屏蔽的列表。

提交信息使用 [Conventional Commits](https://www.conventionalcommits.org/)：`<type>(<scope>): <description>`，例如 `feat(canvas): add label collision check`。用户能感知到的改动写进 `CHANGELOG.md` 的 `Unreleased`。

## 发版

改 `figo/__init__.py` 的 `__version__`，把 CHANGELOG 里 `Unreleased` 的条目移到新版本下，提交后推送 tag：`git tag v0.1.0 && git push origin v0.1.0`。发布流程（`.github/workflows/release.yml`）会核对 tag 和版本号一致，再用该版本的说明发 GitHub Release；GitHub 会自动附上源码包，figo 就是从源码目录运行的。

## 红线

- 不为了通过检查而削弱或删除失败的测试。
- 不提交、不打印、不记录任何 key 或 token，包括中转站和 CommonStack 的。
- 不提交运行产物（`runs/`、素材包）、论文源码、数据集下载的文件和模型输出的大文件。
- CI 不依赖模型服务和付费服务。浏览器是必需的：CI 在 ubuntu 上用 `playwright install chromium --with-deps` 装好 Chromium，跑全部测试。
- 不加 `# type: ignore` 或整文件的检查豁免。第三方库类型不全时，用 `typing.cast` 或带规则名的 `# pyright: ignore[rule]`，并写明原因。
