# paperdata：会议论文与方法图数据集

从会议官方论文集出发，把每篇论文的 arXiv LaTeX 源码拿下来，解析出方法节和图注，把图逐张裁成 PNG，交给人工筛选，最终得到一份比 PaperBanana-Bench、FigureBench 更完整、更可信的方法图数据集。

它是 PaperHarness 项目的另一项贡献（数据收集管线），和 `figo/` 互不依赖：figo 不 import 这里的代码，只读这里导出的 `test_meta.json` 格式文件。

## 为什么比现有数据集好

- **配对经过验证**：每张图都带它自己的图注，来自论文源码，不是从页面猜的。
- **标注更全**：论文标题、作者、会议、页码、arXiv 号、许可、方法节全文、图注、版式与主题（先规则判断，后续用视觉模型标注）。
- **来源可追溯**：每条记录都能回到 PMLR 的摘要页和 arXiv 的原文。
- **可筛选**：候选集偏宽松，把"哪张是好图"留给人工判断，同时给出一个初始排序。

## 环境

- Python 3.12+，依赖 `httpx`、`pymupdf`（见 `pyproject.toml`）。
- 编译 TiKZ 图需要 `pdflatex` 或 `lualatex`（TeX Live）。只含 `\includegraphics` 的图不需要编译。
- 命令在 `paperdata/` 目录下运行：

```bash
cd paperdata
PYTHONPATH=. ../.venv/bin/python -m paperdata.cli roster
```

## 阶段

每一步都把结果写到 `data/`，已完成的跳过，中断后重跑即可。

| 命令 | 做什么 | 产物 |
|---|---|---|
| `roster` | 抓 PMLR 卷 306（ICML 2026）的论文列表 | `data/cache/roster.json` |
| `match` | 按标题精确匹配 arXiv，作者姓氏核对；arXiv 限流时用 OpenAlex 兜底 | `data/cache/matches.json` |
| `fetch` | 下载 arXiv 源码包并安全解压 | `data/papers/<arxiv-id>/source/` |
| `extract` | 解析章节、方法节、图注、图文件 | `data/papers/<arxiv-id>/paper.json` |
| `render` | 每张图出一张 PNG（`\includegraphics` 直接渲染，TiKZ 从页面裁） | `data/papers/<arxiv-id>/figures/` |
| `sample` | 依次跑 `fetch`/`extract`/`render`，再复制成可交付的样例目录 | `data/<样例名>/` |
| `manifest` | 只按固定清单重建样例目录，不下载、不编译 | `data/<样例名>/` |
| `gallery` | 由 `manifest.json` 重新生成审核页 | `index.html` |
| `select` | 把审核人发回的 `selection.json` 合进数据集 | `selected.json` |
| `export` | 按 `test_meta.json` 的形状导出（`--selected` 只导筛过的） | 指定的 json 文件 |

常用：

```bash
PYTHONPATH=. ../.venv/bin/python -m paperdata.cli sample --limit 20 --reset
PYTHONPATH=. ../.venv/bin/python -m paperdata.cli select \
    --dir data/sample-icml2026 --file selection.json
PYTHONPATH=. ../.venv/bin/python -m paperdata.cli export --selected \
    --dir data/sample-icml2026 --out data/sample-icml2026/test_meta.json
```

`--limit` 是按论文数计的。抽样在名单上等距取，不会只取姓名排序靠前的论文。

样例抽出后，论文清单固定在 `data/cache/samples/<样例名>.json`：之后重跑 `manifest` 或各阶段，用的都是这同一批论文，不会因为缓存里匹配到更多论文而换人。`sample --reset` 会重新抽。

## 方法总览图的筛选（管线内置）

`sample` 和 `manifest` 在复制样例时，会用 `paperdata/overview.py` 按图注和图像形状筛一遍，只留下方法总览图，其余一律丢弃：

- 图注缺失或太短（少于 30 个字符）、只有变量名或片段的，丢弃，不猜。
- 图注讲的是结果、消融、指标、分布、热力图、示例的，丢弃。
- 图太小（短边小于 150 像素）或长宽比不像示意图（0.7 到 5.0 之外）的，丢弃。
- 图注明确写出 framework、pipeline、architecture、workflow、method overview 等的，保留；只写 overview of、illustration of 的，在没有数据集、对比、示例等字样时保留。

每张保留的图在 `manifest.json` 里带 `overview_reason`，写明为什么保留，审核的人可以据此复核。规则是纯文字的，改规则只需改 `overview.py` 并跑 `manifest`。

20 篇样例里，209 张图保留 10 张，来自 10 篇论文；没有保留任何图的论文不进清单。

## 样例目录（交给别人时就是这一份）

```
sample-icml2026/
├── index.html              # 审核页：看图、勾选、保存 selection.json
├── manifest.json           # 每篇论文的记录 + 每张图的排序信息
├── selection.example.json  # 筛选结果长这样：{"kept": ["icml2026/<arxiv-id>/fig01", ...]}
└── figures/                # <arxiv-id>-figNN.png
```

审核的人只需用浏览器打开 `index.html`：勾选要保留的图，点右上角 **Save selection.json**，把文件发回来即可。勾选状态存在浏览器本地，刷新不丢。

## 记录格式

`manifest.json` 的 `papers` 每项：

```json
{
  "key": "abas26a",                    // PMLR 摘要页的文件名
  "title": "…", "authors": ["…"], "venue": "ICML 2026", "pages": "1-21",
  "pmlr": "https://proceedings.mlr.press/v306/abas26a.html",
  "arxiv_id": "2509.19771v7", "arxiv_url": "https://arxiv.org/abs/…",
  "license": "CC BY 4.0",
  "method": "方法节正文",               // 已去掉 LaTeX 命令
  "sections": [{"title": "…", "chars": 1234}],
  "figures": [{"number": 1, "caption": "…", "image": "figures/…png",
               "source": "graphic|page", "width": 1600, "height": 900}]
}
```

`figures` 每项还带 `score`、`labels`、`structure`、`topic`，是给审核页排序用的粗排，不是最终质量分。

## 已知限制

- **arXiv 会限流**：请求间隔 4 秒；被限流时自动改用 OpenAlex 找 arXiv 号，仍然要求标题完全一致、作者姓氏对上。
- **匹配不上就丢弃**：不做模糊匹配，也没有 PDF 回退，所以只收有 arXiv LaTeX 的论文。
- **编译可能失败**：源码缺宏包或写法特殊时 TiKZ 图裁不出来，记录里会写 `compile_error`；这类论文的 `\includegraphics` 图仍然正常。常见缺包是 `algorithm.sty`（`texlive-science`），装全 `texlive-full` 能覆盖大部分。
- **EPS 不支持**：需要 Ghostscript，没有纳入依赖。
- **许可**：每条记录带 arXiv 许可字段。数据只在私有仓库内使用，不对外分发。

## 已知未做

- 视觉模型标注（判断哪张是方法总览图、打质量分）——现在只有基于图注和位置的粗排。
- NeurIPS 2026 的名单（官网论文集尚未上线，需要用 `neurips.cc` 列表页和 OpenReview）。
- 人工筛选结果的回灌（把 `selection.json` 合进 `manifest.json`）。
- 导出到 figo 范例库（`library/`）的转换。
