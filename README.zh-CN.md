# Figo

[English](README.md) | 简体中文

**把论文变成可编辑方法图的开源工具。** 输入一篇论文（arXiv 编号、LaTeX 工程或 PDF）或一个讲清楚的 idea，`/figo-paper` 先画出并让你挑一张整图作为**蓝本**；再用 `/figo-edit` 把蓝本重建成一张**可编辑的 SVG 方法图**，导出 PDF、PNG 和 draw.io 文件：

1. 生图模型先画几张整图候选，你挑一张作蓝本；
2. `/figo-edit` 让 coding agent 在一个能测量、能判定的环境里，把蓝本逐个组件重建为 SVG；
3. 成败由一道硬门槛判定，agent 自己说"完成"不算数。

<p align="center">
  <img src="docs/assets/example-2212.09561.png" alt="Figo 为论文 2212.09561 画的方法图" width="100%">
</p>
<p align="center"><sub>为 arXiv 2212.09561 画的图：最终交付的是这张图的 SVG，每个框、箭头、文字都能单独编辑（旧素材包在 <code>packs/.archive/</code>）</sub></p>

## 现状（2026-11-26）

| | |
|---|---|
| **能用** | 在 pi 里跑通 `/figo-paper`：澄清问答 → 冻结的图规格 → 生图候选和挑蓝本 → 蓝本报告（`blueprint_ready`）。之后 `/figo-edit <project>` 自动取蓝本、读 spec/brief/方法节选，重建 SVG 并走 5 类硬门槛，导出 SVG/PDF/PNG/draw.io（[docs/edit.md](docs/edit.zh-CN.md)） |
| **刚做好、等真实运行验证** | 一个论文项目一个目录（`project.json`），`/figo-paper` 停在蓝本；`/figo-edit` 的项目输入和自动上下文；编译器照蓝本放节点名、浏览器量字宽；精选图标库和 `place-icons` 技能 |
| **还没做** | PPTX 导出（M7）、修订和变体（M6） |

里程碑见 [docs/roadmap.md](docs/roadmap.zh-CN.md)。

## 怎么工作

- 一篇论文一个**项目**：论文只抽取一次，存成冻结的 **figure pack**。第一个 agent 会话读论文，写出**图规格**：组件、关系、分组、阅读方向、宽高比，每项都标出处，提交后冻结。
- 同一项目可以加第二张图：`/figo-paper <project> --figure "名称"`，复用项目根的论文和抽取，只新建 figure pack。
- 生图模型按规格画出**候选**，OCR 比对标签，你挑一张作**蓝本**；`/figo-paper` 到此交付蓝本和报告。
- `/figo-edit` 的第二个会话把蓝本解析成 `layout.json`，代码从像素测出颜色、线宽、字号，编译出初版 SVG；agent 再用渲染、检查、对比、语义编辑这些工具精修。
- **硬门槛**检查五类：规格覆盖、版面、尺寸、素材、导出。门槛不过就打回，打回五次仍不过，交给你判定。

几条原则：
- 以环境判定为准；
- 规格先行并冻结，agent 不能靠删掉难画的组件过关；
- SVG 就是产物，带 `ph-*` 标注，由浏览器精确测量；
- 只用成熟工具：Playwright、PyMuPDF、pylatexenc。

详见 [docs/design.md](docs/design.zh-CN.md)。

## 快速开始

**Docker（推荐，版本和作者的机器完全一致）**：Python 3.14、uv 0.13.0、Node 24、pi 1.10.0、TeX Live 2022，Python 包由 `uv.lock` 锁定。镜像约 4.5 GB。

```bash
git clone https://github.com/jzx05/PaperHarness.git && cd PaperHarness
docker build -t figo .            # 在代理后面：加 --network host --build-arg HTTPS_PROXY=http://<代理>
cp figo/config.example.toml config.toml                 # 填生图模型和看图模型的 key
mkdir -p ~/.pi/agent/sessions
cp -n pi/models.example.json ~/.pi/agent/models.json   # pi 用的模型；apiKey 写成 "$COMMONSTACK_API_KEY" 即从环境变量读
export COMMONSTACK_API_KEY=<你的 key>              # 建议写进 ~/.bashrc
docker run --rm -v "$PWD":/work figo figo doctor   # 逐项自检，缺什么会给出修复命令
docker run --rm -v "$PWD":/work figo figo library pull   # 下载范例库和海报库，约 1.1 GB

# 进入 pi，输入 /figo-paper <论文> 开始
docker run -it --rm -v "$PWD":/work \
  -v "$HOME/.pi/agent/models.json":/root/.pi/agent/models.json \
  -v "$HOME/.pi/agent/sessions":/root/.pi/agent/sessions \
  -e COMMONSTACK_API_KEY -e PI_IMAGE_PROTOCOL \
  figo pi
```

- 仓库挂载在容器的 `/work`，在宿主机上改代码立即生效。数据都来自挂载的仓库，所以一定要带 `-v "$PWD":/work`。命令末尾不写 `pi` 就进容器的 shell。
- 先建好 `~/.pi/agent/models.json` 再运行：挂载的文件不存在时，Docker 会在宿主机上建一个同名的空目录（属主 root），pi 读不到模型。
- 挂载 `sessions`，pi 的会话留在宿主机上，容器退出后还在，`/figo-paper packs/paper/<项目>/figures/<figure>` 能切回原会话。
- `-e` 把宿主机的环境变量传进容器：`COMMONSTACK_API_KEY` 是 `models.json` 引用的 key（换了中转就换成对应的变量名）；`PI_IMAGE_PROTOCOL=iterm2` 让 VS Code 终端显示图片（还要在 VS Code 设置里打开 `terminal.integrated.enableImages`），不用可以去掉。

**不用 Docker**：Linux，Python ≥ 3.12。

```bash
uv sync --all-extras                       # 按 uv.lock 装成同样的版本（或 pip install -e ".[all,test]"）
.venv/bin/playwright install chromium      # 渲染和测量用的浏览器
sudo apt install texlive-xetex texlive-fonts-extra dvisvgm fonts-liberation fonts-texgyre fonts-texgyre-math   # 公式
cp figo/config.example.toml config.toml && .venv/bin/figo doctor
.venv/bin/figo library pull                 # 下载范例库和海报库，约 1.1 GB
```

真实运行需要全部 extra：用 pip 装就是 `pip install 'figo[all]'`。`figo new`、`resume`、`edit` 和 `poster` 在花钱之前先检查，缺哪个就报哪个；`figo doctor` 也会列出来。

pi 要装 1.10.0（`figo doctor` 会检查），然后 `pi install ./pi` 注册扩展（见 [docs/pi.md](docs/pi.zh-CN.md)）。

## 画一张图

在 pi 里跑（也可以用浏览器，见下文）。进 pi 后输入：

```text
/figo-paper 2302.03004                  # arXiv 编号、PDF、LaTeX 工程或 idea.md
/figo-paper packs/paper/<项目> --figure "训练流程"   # 给已有论文项目加一张图
/figo-paper packs/paper/<项目>/figures/<figure>      # 接着跑停下的 figure
```

其他命令都以 `/figo-` 开头，输入 `/figo-` 就能列出：

| 命令 | 作用 |
|---|---|
| `/figo-pack` | 门槛重判、采用、收藏 |
| `/figo-Imager` | 生图模型：查看、切换 |
| `/figo-icons` | 图标库 |
| `/figo-library` | 范例库 |
| `/figo-stop` | 停止 |

花钱或改数据的命令会先弹框确认。结果在 `packs/paper/<项目>/figures/<figure>/report.md`；独立编辑包在 `packs/edit/`。

也可以在浏览器里跑同一个流程：在仓库目录里运行 `figo web`。它打印一个带令牌的本地地址，
在页面背后以 RPC 模式驱动 pi，显示运行过程、提问（点图片就能选候选），以及每张图的候选、
会话、文件和报告。见 [docs/web.zh-CN.md](docs/web.zh-CN.md)。

## 开发

```bash
.venv/bin/poe check                                      # CI 跑的全部检查：ruff、pyright、核心导入、单元和端到端测试、pi 扩展
.venv/bin/poe test                                       # 只跑离线单元测试（用浏览器，不联网）
python examples/scripts/figure_demo/offline_demo.py      # 离线演示：不用模型和网络，走一遍完整流程
```

约定见 [CONTRIBUTING.md](CONTRIBUTING.md)，仓库地图和原则见 [CLAUDE.md](CLAUDE.md)（Claude Code 和 pi 都读它）。几条红线：
- 不削弱失败的测试；
- 不提交任何 key；
- 规格冻结后，任何代码路径都不能让 agent 改它；
- `docs/representation.md`、`figo/vector/guides/svg_conventions.md`、`figo/canvas/svg.py` 三处一起改。

## 可以接手的活

- **布线避开文字**：编译完剩下的门槛错误，大多是箭头穿过文字、边标签压住节点。布线在 `figo/vector/arrows.py`。
- **PPTX 导出**（M7）：python-pptx，SVG 的节点转成形状、边转成连接线，见 [roadmap](docs/roadmap.zh-CN.md#m7-pptx)。
- **查 `2302.04813`**：三个素材包都停在画图之前，原因不明，见 [diagnose-run 技能](.agents/skills/diagnose-run/SKILL.md)。

## 仓库里有什么

| 代码 | |
|---|---|
| `figo/` | 核心：素材包、输入、生图、canvas 环境（解析、渲染、检查）、工具层、命令行 |
| `figo/figure/` | 方法图任务：规格、蓝本、编译、门槛、两个会话的工具、提示词和技能、流水线 |
| `pi/` | pi 扩展（TypeScript）：`/figo-paper` 和其他 `/figo-` 命令 |
| `figo/web/` | `figo web`：浏览器页面，以及替它驱动 pi 的服务器 |
| `tests/`、`examples/` | 离线测试；离线演示 |
| `Dockerfile`、`docker/pi/`、`uv.lock` | 锁定版本的环境 |

| 数据 | |
|---|---|
| `library/` | `paper/`：范例库，人工审过的别人的方法图和分析，按主题分文件夹；`poster/`：海报库，别人的会议海报（不进 git，随数据集分发） |
| `icons/` | 精选图标库（90 个概念，253 个图标） |
| `packs/paper/`、`packs/poster/`、`packs/edit/` | 按任务分：paper 项目（方法图）、海报包、独立编辑包 |
| `preferences/` | 收藏的风格参考图（每次运行都发给生图模型） |

整理过的库发布在 ModelScope 上，数据集是 [`jzx005/figo-libraries`](https://www.modelscope.cn/datasets/jzx005/figo-libraries)，Parquet 格式，分三个配置：

| 配置 | 行数 | 内容 |
|---|---|---|
| `paper` | 648 | 方法图，按主题和结构标注，每张附有画法分析 |
| `poster` | 660 | 会议海报，按横竖版和版式标注 |
| `test` | 292 | PaperBanana-Bench 的 test 划分，用于评测，不导入范例库 |

`figo library pull` 把 `paper` 和 `poster` 下载到 `library/`，每个文件都对照 `figo/library/dataset.py` 里按 SHA-256 钉死的清单校验，所以一个版本的代码只读它对应的那次发布。数据集目前是私有的，要设 `MODELSCOPE_API_TOKEN`；`--hub huggingface` 用 `HF_TOKEN` 读 Hugging Face 上的副本。`figo library export <目录>` 从本地库生成数据集。每张图的记录都注明它原本的许可，复用时以该许可为准。

范例库的图来自三个来源：[FigureBench](https://huggingface.co/datasets/WestlakeNLP/FigureBench) 的 dev 划分、[PaperBanana-Bench](https://huggingface.co/datasets/dwzhu/PaperBananaBench) 的 reference 划分，以及 `figo-ref`（从会议论文里挑出的图，从 paperdata 导出的文件夹导入）。`figo library import` 前两个按固定的提交下载，并用 SHA-256 校验（`figo/library/importers.py`、`figo/utils/hub.py`）。

**密钥不在仓库里**：`config.toml` 和 pi 的 `~/.pi/agent/models.json` 都要自己填，模板是 `figo/config.example.toml` 和 `pi/models.example.json`。

## 文档

| 文档 | 内容 |
|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | English 架构概览（中文见 `docs/architecture.zh-CN.md`） |
| [docs/design.md](docs/design.zh-CN.md) | 定位和全部设计决策 |
| [docs/architecture.md](docs/architecture.zh-CN.md) | 组件、数据流、素材包布局 |
| [docs/roadmap.md](docs/roadmap.zh-CN.md) | 里程碑 |
| [docs/representation.md](docs/representation.zh-CN.md) | SVG 标注约定 |
| [docs/pi.md](docs/pi.zh-CN.md) | pi 扩展：安装、命令、协议 |
| [docs/retrieval.md](docs/retrieval.zh-CN.md) | 范例检索：目标、试过的做法 |
| [docs/drawio.md](docs/drawio.zh-CN.md) | draw.io 导出和检查 |
| [docs/skills.md](docs/skills.zh-CN.md) | agent 读的技能 |
| [docs/agents.md](docs/agents.zh-CN.md)、[docs/fonts.md](docs/fonts.zh-CN.md) | agent 后端；字体 |

## 使用范围与致谢

- **许可证**：[Apache License 2.0](LICENSE)。第三方组件保留各自的许可，清单见 [NOTICE](NOTICE)。
- **致谢**：
  - 整体组织方式参照 RPent（Apache-2.0）；
  - 海报模板和海报任务的部分代码移植自 ResearchStudio-Reel 的 paper2poster 和 paper2assets（[上游](https://github.com/microsoft/ResearchStudio)，MIT 许可）；
  - 图标来自各自的开源图标集，出处见 `icons/index.json`。
