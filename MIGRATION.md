# Linux 迁移说明

本项目已从 Windows-first 迁移到 Linux 原生支持。

## 主要变更

### 1. 浏览器支持
- **之前**: 优先使用系统 Edge (`msedge`)，然后是 Chrome，最后是 Playwright 的 Chromium
- **现在**: 优先使用 Playwright 的 Chromium，然后是系统 Chrome
- 浏览器顺序: `chromium → chrome`（移除了 `msedge`）

### 2. CI/CD
- **之前**: Windows CI (`windows-latest`)
- **现在**: Linux CI (`ubuntu-latest`)
- 测试环境安装 Playwright 浏览器: `playwright install chromium --with-deps`

### 3. 安装步骤

```bash
# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate

# 安装依赖
pip install -e ".[test,render,pdf,claude,mcp]"

# 安装 Playwright 浏览器（必需）
playwright install chromium --with-deps
```

### 4. 环境变量
`PAPERHARNESS_BROWSER` 支持的值：
- `chromium` - Playwright 自带的 Chromium（推荐，跨平台一致）
- `chrome` - 系统安装的 Chrome
- 或浏览器可执行文件的绝对路径

### 5. 文档更新
以下文档已更新以反映 Linux 支持：
- `README.md` - 安装和使用说明
- `AGENTS.md` / `CLAUDE.md` - 开发指南
- `docs/design.md` - 设计决策
- `docs/architecture.md` - 系统架构
- `docs/representation.md` - 表示约定
- `docs/agents.md` - Agent 接入
- `docs/roadmap.md` - 路线图

### 6. 代码变更
- `paperharness/canvas/render.py`:
  - 更新了浏览器通道优先级
  - 更新了错误消息
  - 更新了文档字符串
- `.github/workflows/*.yml`:
  - 从 `windows-latest` 改为 `ubuntu-latest`
  - 添加了 Playwright 浏览器安装步骤

## 保持不变的内容
- 所有代码已经使用 `pathlib` 进行跨平台路径处理
- UTF-8 编码处理保持不变
- 支持非 ASCII 路径（如 `科研项目`）
- 所有依赖都是 pip 可安装的包

## 向后兼容性
虽然项目现在以 Linux 为主要平台，但代码仍然是跨平台的。理论上在 Windows 上也能运行，只要：
1. 安装 Playwright 的 Chromium: `playwright install chromium`
2. 或者手动设置 `PAPERHARNESS_BROWSER=chrome` 使用系统 Chrome

## 验证安装

```bash
# 验证 Playwright 浏览器已安装
playwright install --dry-run chromium

# 运行测试（需要先安装测试依赖）
pytest tests/unit_tests -v

# 运行离线演示
paperharness new examples/papers/tinyloop.md --no-draft \
  --planner scripted --script examples/scripts/figure_demo/script.json
```
