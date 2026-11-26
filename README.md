# Figo

**给自己用的论文方法图生成工具。** 输入一篇论文（arXiv 编号、LaTeX 工程或 PDF）或一个讲清楚的 idea，`/figo-paper` 先画出并让你挑一张整图作为**蓝本**；再用 `/figo-edit` 把蓝本重建成一张**可编辑的 SVG 方法图**，导出 PDF、PNG 和 draw.io 文件：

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
| **能用** | 在 pi 里跑通 `/figo-paper`：澄清问答 → 冻结的图规格 → 生图候选和挑蓝本 → 蓝本报告（`blueprint_ready`）。之后 `/figo-edit <project>` 自动取蓝本、读 spec/brief/方法节选，重建 SVG 并走 5 类硬门槛，导出 SVG/PDF/PNG/draw.io（[docs/edit.md](docs/edit.md)） |
| **刚做好、等真实运行验证** | 一个论文项目一个目录（`project.json`），`/figo-paper` 停在蓝本；`/figo-edit` 的项目输入和自动上下文；编译器照蓝本放节点名、浏览器量字宽；精选图标库和 `place-icons` 技能 |
| **还没做** | PPTX 导出（M7）、修订和变体（M6）、基线批量评测（M8）、有无记忆的对比（M9） |

里程碑见 [docs/roadmap.md](docs/roadmap.md)。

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

详见 [docs/design.md](docs/design.md)。

## 快速开始

**Docker（推荐，版本和作者的机器完全一致）**：Python 3.14、uv 0.13.0、Node 24、pi 1.6.0、TeX Live 2022，Python 包由 `uv.lock` 锁定。镜像约 4.5 GB。

```bash
git clone git@github.com:jzx05/PaperHarness.git && cd PaperHarness
docker build -t figo .            # 在代理后面：加 --network host --build-arg HTTPS_PROXY=http://<代理>
cp config.example.toml config.toml                 # 填生图模型和裁判的 key
mkdir -p ~/.pi/agent/sessions
cp -n pi/models.example.json ~/.pi/agent/models.json   # pi 用的模型；apiKey 写成 "$COMMONSTACK_API_KEY" 即从环境变量读
export COMMONSTACK_API_KEY=<你的 key>              # 建议写进 ~/.bashrc
docker run --rm -v "$PWD":/work figo figo doctor   # 逐项自检，缺什么会给出修复命令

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
cp config.example.toml config.toml && .venv/bin/figo doctor
```

pi 要装 1.6.0（`figo doctor` 会检查），然后 `pi install ./pi` 注册扩展（见 [docs/pi.md](docs/pi.md)）。

## 画一张图

只能在 pi 里跑。进 pi 后输入：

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
| `/figo-memory` | 执行记忆 |
| `/figo-batch`、`/figo-eval` | 评测 |
| `/figo-library` | 范例库 |
| `/figo-stop` | 停止 |

花钱或改数据的命令会先弹框确认。结果在 `packs/paper/<项目>/figures/<figure>/report.md`；独立编辑包在 `packs/edit/`。

## 开发

```bash
.venv/bin/ruff check . && .venv/bin/ruff format --check .
.venv/bin/pytest tests/unit_tests -q                     # 离线单元测试（用浏览器，不联网）
.venv/bin/pytest tests/e2e_tests -q                      # 端到端：pi 用脚本化的假模型
python examples/scripts/figure_demo/offline_demo.py      # 离线演示：不用模型和网络，走一遍完整流程
python examples/scripts/compile_regression.py -v         # 编译器回归：4 个 layout 刚编译完有几个门槛错误
```

约定见 [CONTRIBUTING.md](CONTRIBUTING.md)，仓库地图和原则见 [CLAUDE.md](CLAUDE.md)（Claude Code 和 pi 都读它）。几条红线：
- 不削弱失败的测试；
- 不提交任何 key；
- 规格冻结后，任何代码路径都不能让 agent 改它；
- `docs/representation.md`、`figo/figure/guides/svg_conventions.md`、`figo/canvas/svg.py` 三处一起改。

## 可以接手的活

- **布线避开文字**：编译完剩下的 28 个门槛错误，大多是箭头穿过文字、边标签压住节点。布线在 `figo/figure/arrows.py`，用 `compile_regression.py` 量。
- **PPTX 导出**（M7）：python-pptx，SVG 的节点转成形状、边转成连接线，见 [roadmap](docs/roadmap.md#m7-pptx)。
- **基线批量评测**（M8）：`/figo-batch run` 在 PaperBanana-Bench 上跑 20–30 条，`figo eval` 打分，见 [run-devset 技能](.agents/skills/run-devset/SKILL.md)。
- **有无记忆的对比**（M9）：同一批论文分别用空的和攒下的记忆快照跑（`--memory`），见 [docs/memory.md](docs/memory.md)。
- **查 `2302.04813`**：三个素材包都停在画图之前，原因不明，见 [diagnose-run 技能](.agents/skills/diagnose-run/SKILL.md)。

## 仓库里有什么

| 代码 | |
|---|---|
| `figo/` | 核心：素材包、输入、生图、canvas 环境（解析、渲染、检查）、工具层、执行记忆、命令行 |
| `figo/figure/` | 方法图任务：规格、蓝本、编译、门槛、两个会话的工具、提示词和技能、流水线 |
| `pi/` | pi 扩展（TypeScript）：`/figo-paper` 和其他 `/figo-` 命令 |
| `tests/`、`examples/` | 离线测试；离线演示和编译器回归脚本 |
| `Dockerfile`、`docker/pi/`、`uv.lock` | 锁定版本的环境 |

| 数据（都提交了，仓库是私有的） | |
|---|---|
| `devset/` | 开发集：figurebench 和 PaperBanana-Bench 的论文 idea 和原图 |
| `library/` | 范例库：人工审过的别人的方法图和分析 |
| `icons/` | 精选图标库（90 个概念，253 个图标） |
| `memory/` | 执行记忆和证据 |
| `packs/paper/`、`packs/edit/` | 新的 paper 项目和独立编辑包；2026-11-26 前的旧 pack 仍在 `packs/` 根目录 |
| `preferences/` | 收藏的风格参考图（每次运行都发给生图模型）；评测结果会放在 `evaluations/`，基线跑完才有 |

**密钥不在仓库里**：`config.toml` 和 pi 的 `~/.pi/agent/models.json` 都要自己填，模板是 `config.example.toml` 和 `pi/models.example.json`。

## 文档

| 文档 | 内容 |
|---|---|
| [docs/design.md](docs/design.md) | 定位和全部设计决策 |
| [docs/architecture.md](docs/architecture.md) | 组件、数据流、素材包布局 |
| [docs/roadmap.md](docs/roadmap.md) | 里程碑 |
| [docs/representation.md](docs/representation.md) | SVG 标注约定 |
| [docs/pi.md](docs/pi.md) | pi 扩展：安装、命令、协议 |
| [docs/memory.md](docs/memory.md) | 执行记忆 |
| [docs/retrieval.md](docs/retrieval.md) | 范例检索：目标、评测、配色匹配 |
| [docs/drawio.md](docs/drawio.md) | draw.io 导出和检查 |
| [docs/skills.md](docs/skills.md) | agent 读的技能 |
| [docs/agents.md](docs/agents.md)、[docs/fonts.md](docs/fonts.md) | agent 后端；字体 |

## 使用范围与致谢

- **使用范围**：仅供个人和受邀协作者使用，不开源、不分发。
- **致谢**：
  - 整体组织方式参照 RPent（Apache-2.0）；
  - `reference/reel/` 保留的 Reel 原版是 MIT 许可，版权声明见 `reference/reel/LICENSE`；
  - 图标来自各自的开源图标集，出处见 `icons/index.json`。
