# 贡献指南

## 环境

```bash
uv venv --python 3.12 .venv && source .venv/bin/activate
UV_DEFAULT_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple uv pip install -e ".[dev,render,claude,mcp]"
uv pip install --default-index https://pypi.org/simple "openai-codex>=0.160" "uvicorn>=0.27" httpx
pre-commit install
```

## 开发约定

- **改动聚焦**：功能、重构、全仓清理分开提交。
- **代码放对位置**：任务专属的放在 `tasks/<name>/`，多个任务共用的放在 `paperharness/` 下职责匹配的模块。修改共享接口前，先检查所有调用方和子类。
- **可选依赖在使用处导入**：agent SDK、`mcp`、Playwright、CairoSVG、PyMuPDF 都在用到的地方导入，保证 `import paperharness`、任务发现和 `--help` 在只装核心依赖时也能工作。
- **保持接口和数据兼容**：workspace 布局、`revisions.json`、`result.json` 的字段是实验数据的一部分。需要改动时，说明影响和迁移方式。
- **测试随改动提交**：单元测试必须离线、只用 CPU。需要模型输出时，用 scripted planner 或桩代替。依赖浏览器的测试放在 `tests/e2e_tests/`。
- **代码风格**：Ruff 负责格式和 lint；公共 API 写类型注解和 Google 风格 docstring；运行时信息用项目 logger，不用 `print`（CLI 输出结果除外）。
- **prompt 和工具描述**：面向模型、简短、与实际注册的工具一致。

## 提交前检查

```bash
ruff check . && ruff format --check .
pytest tests/unit_tests -v
pytest tests/e2e_tests -v   # 改动渲染或测量时运行
```

## 提交信息

使用 [Conventional Commits](https://www.conventionalcommits.org/)：`<type>(<scope>): <description>`，例如 `feat(canvas): add label collision check`、`fix(planner): keep codex usage totals`。

## 红线

- 不为了通过 CI 而削弱或删除失败的测试。
- 不提交凭据、运行产物（`runs/`、`workspaces/`）、模型输出的大文件。
- 必需的 CI 不依赖网络、模型服务或浏览器。
