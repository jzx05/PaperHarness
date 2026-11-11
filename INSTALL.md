# 安装指南

## 系统要求

- **操作系统**: Linux (推荐 Ubuntu 22.04+)
- **Python**: 3.12 或 3.13
- **浏览器**: 自动安装 Playwright Chromium

## 快速安装

### 1. Python 依赖

```bash
# 克隆项目
git clone <repository>
cd PaperHarness

# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate

# 安装依赖
pip install -e ".[test,render,pdf,claude,mcp]" uvicorn
```

### 2. 浏览器（必需）

```bash
# 安装 Playwright Chromium
playwright install chromium

# 如果需要系统依赖（可选，用于无头模式）
# playwright install-deps chromium
```

### 3. TeX Live（可选，用于数学公式渲染）

如果需要在图中渲染 LaTeX 数学公式：

```bash
# 最小安装（推荐）
sudo apt install texlive-xetex texlive-fonts-extra dvisvgm

# 或完整安装（包含所有字体）
sudo apt install texlive-full
```

**注意**: 如果不安装 TeX Live，公式渲染功能将不可用，但核心功能仍然可以正常工作。

## 验证安装

```bash
# 验证核心模块
python -c "from paperharness.canvas.render import Renderer; print('✓ 渲染模块 OK')"
python -c "from paperharness.fonts.texrender import render_formula; print('✓ 字体模块 OK')"

# 验证 Playwright
playwright install chromium --dry-run

# 运行测试
pytest tests/unit_tests -v
```

## 离线演示

运行一个不需要模型和网络的完整演示：

```bash
paperharness new examples/papers/tinyloop.md --no-draft \
  --planner scripted --script examples/scripts/figure_demo/script.json
```

## 配置

创建配置文件 `config.toml`（不会提交到 git）：

```toml
# 图像生成（可选）
[image]
base_url = "https://api.example.com/v1"
model = "gpt-image-2"
api_key = "sk-..."

# 字体（可选）
[font]
set = "stix-two"  # 或 "latin-modern", "libertinus" 等
```

## 常见问题

### 浏览器找不到

错误: `no browser available`

解决: 
```bash
playwright install chromium
```

### TeX Live 未安装

错误: `xelatex not found`

解决:
```bash
sudo apt install texlive-xetex texlive-fonts-extra dvisvgm
```

### 权限问题

如果遇到权限问题：
```bash
# 确保虚拟环境已激活
which python  # 应该显示 .venv/bin/python

# 使用 --user 安装（不推荐）
pip install --user -e ".[test,render,pdf,claude,mcp]"
```

## 开发环境

额外的开发工具：

```bash
# 安装开发依赖
pip install -e ".[dev]"

# 安装 pre-commit hooks
pre-commit install

# 运行代码检查
ruff check .
ruff format --check .
```

## 环境变量

可选的环境变量：

- `PAPERHARNESS_BROWSER`: 指定浏览器 (`chromium`, `chrome`, 或路径)
- `PAPERHARNESS_HOME`: 更改数据目录位置
- `PAPERHARNESS_IMAGE_API_KEY`: 图像 API 密钥

## 下一步

查看 [README.md](README.md) 了解使用方法。
