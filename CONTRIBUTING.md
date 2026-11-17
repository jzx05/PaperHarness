# 开发指南

PaperHarness 只供个人使用。本文是开发约定，项目定位和各项决策见 [docs/design.md](docs/design.md)。

## 环境

目标平台是 Windows 11。下面的命令用 Git Bash；用 PowerShell 的话，激活命令换成 `.venv\Scripts\Activate.ps1`。

```bash
uv venv --python 3.13 .venv && source .venv/Scripts/activate
UV_DEFAULT_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple uv pip install -e ".[dev,render,pdf,claude,mcp,blueprint]"
uv pip install --default-index https://pypi.org/simple "openai-codex>=0.160" "uvicorn>=0.27"   # 只有用 codex 后端时才需要
pre-commit install
```

前两条命令已在 Windows 11 上实测（Python 3.13，Edge 157）。Python 最低要求 3.12。

## 开发约定

- **改动聚焦**：功能、重构、全仓清理分开提交。
- **精简可读**：一个模块只做一件事，命名直白，控制流直接，不为假想的需求加选项。设计不再需要的代码直接删掉，不留开关。
- **代码放对位置**：方法图专属的放在 `paperharness/figure/`，通用的放在 `paperharness/` 下职责匹配的模块。修改共享接口前，先检查所有调用方和子类。
- **可选依赖在使用处导入**：agent SDK、`mcp`、Playwright、PyMuPDF 都在用到的地方导入，保证 `import paperharness` 和 `--help` 在只装核心依赖时也能工作。
- **Windows 优先**：
  - 文本文件一律显式用 UTF-8 读写，路径用 `pathlib`，并支持中文路径。
  - 只依赖 pip 能装的库和系统自带的 Edge，不引入 poppler、Ghostscript、LibreOffice、fontconfig、cairo，也不依赖 WSL。
- **英文产品文本**：dashboard、意图问题、报告、提示词和图里的文字都用英文；`docs/` 和 README 用中文。
- **保持数据兼容**：素材包布局、`pack.json`、`revisions.json`、`result.json` 的字段，是已有素材包和评测记录的一部分。需要改动时，说明影响和迁移方式。
- **测试随改动提交**：
  - 测试必须离线：不联网、不调模型。需要模型输出时，用 scripted planner、桩或 httpx 的 `MockTransport` 代替。
  - 测量一律用浏览器（和正式运行一样）；整条链路的流程测试放在 `tests/unit_tests/`，需要外部 agent 运行时的放在 `tests/e2e_tests/`。
- **代码风格**：
  - Ruff 负责格式和 lint。
  - 公共 API 写类型注解和 Google 风格 docstring。
  - 重要代码写英文注释：协议、并发、单位和坐标系、阈值、Windows 特有的处理，以及原因不直观的分支。注释讲为什么、有什么约束，不复述代码；琐碎的代码不加。
  - 运行时信息用项目 logger，不用 `print`（CLI 输出结果除外）。
- **prompt 和工具描述**：面向模型、简短，和实际注册的工具保持一致。

## 提交前检查

```bash
ruff check . && ruff format --check .
pytest tests/unit_tests tests/e2e_tests -v
```

## 分支与提交

- 每个里程碑演示通过、经确认后提交一次（M0 在 `v1`，M1 起提交到 `main`）；推送前先确认。
- 提交信息使用 [Conventional Commits](https://www.conventionalcommits.org/)：`<type>(<scope>): <description>`，例如 `feat(canvas): add label collision check`、`fix(planner): pass relay settings to the SDK`。

## 红线

- 不为了通过检查而削弱或删除失败的测试。
- 不提交、不打印、不记录任何 key 或 token，包括中转站和 CommonStack 的。
- 不提交运行产物（`runs/`、`workspaces/`、素材包）、论文源码、开发集下载的文件和模型输出的大文件。
- CI 不依赖网络和模型服务。浏览器是必需的：GitHub 的 Windows 机器自带 Edge，所以 CI 跑全部测试。
