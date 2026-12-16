# 字体与公式

图里的文字和公式用同一种字体。标签文字由浏览器按画布根节点的 `font-family` 画；公式由 XeLaTeX 编译，再用 dvisvgm 转成 SVG 路径，所以公式不依赖浏览器装没装这个字体。

## 默认字体

方法图的默认是 `tex-gyre-termes`（Times 一类的衬线体）：标签和公式都用 TeX Gyre Termes（2026-11-17 定，取代原来的 Liberation Sans）。蓝本仍用生图模型自己的字体，只有 SVG 换成 Termes。

- **随素材包走。** 画布根节点的字体栈是 `PH Termes, TeX Gyre Termes, Times New Roman, serif`，`<defs><style>` 里的 `@font-face` 把 `PH Termes` 指向素材包的 `assets/fonts/`，所以图不依赖看图的机器装了什么字体。字体文件随包放在 `figo/fonts/data/`（GUST 字体许可证，允许再分发），开始画图时复制进素材包（`figo/fonts/faces.py`），运行时不需要 TeX，也不需要联网。
- **转成 TrueType。** Termes 发布的是 CFF 轮廓的 OpenType，Chromium 打印 PDF 时把这种字体存成 Type 3，门槛不认（会议的 PDF 检查器，比如 IEEE PDF eXpress，也不认）。所以仓库里放的是用 fontTools 转成 TrueType 二次曲线的版本（误差不超过 1/1000 em，做法见 `figo/fonts/data/README.md`），Chromium 把它作为子集 TrueType 嵌进 PDF，文字可以复制。
- **字号。** 编译器测的是蓝本字体的字号，按大写字高换算到 Termes：`× 0.716 / 0.662`，两种字体的大写字母一样高。
- **字重跟蓝本。** 测量从墨迹里量笔画粗细（水平墨迹段长度的中位数 ÷ 字号）：常规体约 0.09–0.11 em，粗体 0.15 以上，超过 0.13 的文字块写 `font-weight="bold"`，其余是常规体。
- 文字墨色近黑（RGB 约 4, 9, 14），由测量得到；`#2d3748` 这类石板灰会让同样的笔画读起来更细。

## 标签字体的选择（重建）

方法图的标签固定用 Termes。重建（`/figo-edit <图> --svg-only`）按原图的文字，在六种标签字体里选一种，写进 `layout.json` 的 `font`；选中的字体会复制进素材包的 `assets/fonts/` 并用 `@font-face` 嵌入，所以看图机器不需要装它。

| id | 字体 | 风格 | 文件 |
|---|---|---|---|
| `serif`（默认/罗马） | TeX Gyre Termes（Times 一类） | 衬线 | `texgyretermes-*.ttf` |
| `latin-modern` | Latin Modern Roman（Computer Modern） | 衬线 | `latinmodern-*.ttf` |
| `sans` | Arimo（Arial 一类） | 无衬线 | `Arimo-*.ttf` |
| `dejavu-sans` | DejaVu Sans（matplotlib 默认） | 无衬线 | `DejaVuSans*.ttf` |
| `carlito` | Carlito（Calibri 一类） | 无衬线 | `Carlito-*.ttf` |
| `sans-modern` | Inter | 无衬线、几何 | `Inter-*.ttf` |

字体文件在包里的 `figo/fonts/data/`，每个都带许可证；`serif` 和 `latin-modern` 是罗马字体（衬线）。公式仍由 `--font` 的字体集决定，和标签字体是两套；选中的标签字体没有对应数学字体时，公式仍是 Termes Math。

## 字体集

| 名称 | 风格 | 文字字体 | 数学字体 |
|---|---|---|---|
| `liberation-sans` | 无衬线 | Liberation Sans | Latin Modern Math；字母和数字用 Liberation Sans（直体、斜体） |
| `stix-two` | 衬线 | STIX Two Text | STIX Two Math |
| `latin-modern` | 衬线 | Latin Modern Roman | Latin Modern Math |
| `new-computer-modern` | 衬线 | New Computer Modern | New Computer Modern Math |
| `tex-gyre-termes`（默认） | 衬线 | TeX Gyre Termes | TeX Gyre Termes Math |
| `libertinus` | 衬线 | Libertinus Serif | Libertinus Math |

选择字体集：

```bash
figo new paper.pdf --font latin-modern
```

```toml
# config.toml
[font]
set = "tex-gyre-termes"
```

名字写错时，命令行在花钱之前就报错（退出码 2）。选定的名字存在 `pack.json` 的 `options.font` 里；它只改公式的字体。方法图的标签仍是 Termes；重建的标签由 `layout.json` 的 `font` 在六种里选（见上）。所以换成别的集时，公式和标签的字体可能不一致，只有默认集两者一致。

## 怎么加载字体

字体集只存名字，不存路径。`fontspec` 接受两种名字：fontconfig 认识的字体族名（`Liberation Sans`、`Latin Modern Math`），或 TeX Live 自己能找到的文件名（`STIXTwoMath-Regular.otf`）。哪种可用取决于发行版怎么装它。`tests/unit_tests/figo/fonts` 对每个字体集编译一个公式，这台机器加载不了的集会在那里失败，而不是在付费的绘图会话里。

`liberation-sans` 的数学部分：先用 Latin Modern Math（符号、运算符、`\mathcal`、`\mathbb`），再把 `\mathup` 和 `\mathit` 的拉丁字母、希腊字母和数字换成 Liberation Sans，所以变量 `\hat{y}_t`、希腊字母和 `\text{...}` 都和标签同一个字体。符号仍来自 Latin Modern Math，笔画比字母略细。

## 流程

1. 规格会话在标签里写 `$...$`，例如 `"Output $\hat{y}_t$"`，写进生图提示词。机器上没有 XeLaTeX 时，规格会话不会被告知写公式，`submit_spec` 也会拒绝带公式的规格。
2. 重建会话写好形状和文字之后，用一次 `place_formulas` 放进原图里的公式：每项给 `latex`、`into`（所属节点的 id）、`font_size`（旁边文字的字号）和 `x`、`y`。工具把按这个字号缩放好的嵌套 `<svg>` 直接写进 `figure.svg` 里对应的元素，agent 不手抄片段；同一个元素里再放一次同一个公式就是替换，用来挪位置。笔画随字母一起缩放，所以公式和标签一样粗。
   为什么不让 agent 自己贴（2026-11-17 改）：一个公式片段几 KB 到 27 KB，一次真实运行里 22 个片段加起来 179 KB，agent 要在一次回复里把它们连同整张图重新写出来，回复流了 15 分钟，被中转站掐断三次，整个会话因此结束。
3. 编译：XeLaTeX 编出 `.xdv`，dvisvgm 转成只含路径的 SVG（`--no-fonts --exact-bbox`），结果缓存。片段里所有 id 都加上 `ph-f<键>-` 前缀，多个公式才能放进同一张 SVG。

缓存在 `<素材包>/assets/tex/<哈希>.svg`，哈希是公式（空白折叠后）加字体预设的 sha256 前 16 位，也是片段 id 的前缀。预设一变哈希就变，不会读到用旧字体编出来的结果。

## 系统要求

公式是可选功能。没有 TeX Live 时图里就没有公式，其余照常；`place_formulas` 返回 `place_failed`。

```bash
sudo apt install texlive-xetex dvisvgm fonts-liberation tex-gyre fonts-texgyre fonts-texgyre-math
docker/formula-fonts.sh ~/texmf     # STIX Two、New Computer Modern、Libertinus
```

apt 包管 Liberation Sans、Latin Modern 和 TeX Gyre Termes 三套。另外三套的字体文件来自 `docker/formula-fonts.tsv`：一份 TeX Live 2024 归档的清单，每个归档都钉了 SHA-256。`docker/formula-fonts.sh` 逐个下载、校验，只把清单里列出的字体拷进 TEXMF 目录（单个用户用 `~/texmf`，完整版 Docker 镜像用 `/usr/local/share/texmf`）。它取代了 `texlive-fonts-extra`：那个包为这 15 个文件要装 1.7 GB。`tests/unit_tests/figo/fonts/test_formula_fonts.py` 检查每套字体用到的每个字面都由 apt 或这份清单装上。

`blueprint` 版 Docker 镜像不带 TeX：规格里有公式时，会要求把这些标签写成纯文本，理由里点明缺的是 XeLaTeX。`full` 版镜像上面的都有。

## 门槛

公式不进门槛（2026-12-14 起）：原来按规格画时，门槛要求规格里的每个公式都用 `place_formulas` 排出来；重建没有规格，原图的公式由 agent 照着排，文字召回只核对普通文字行。

标签里没有 `$` 的符号，比如箭头上的 `score < τ`，照常写成文字。

## 排错

| 现象 | 处理 |
|---|---|
| `xelatex not found`、`dvisvgm not found` | 装上面的包 |
| `fontspec Error: The font "..." cannot be found` | 缺字体：`fonts-liberation`，或运行 `docker/formula-fonts.sh ~/texmf`（它装哪些字面见 `docker/formula-fonts.tsv`） |
| `XeLaTeX failed: ! Undefined control sequence. l.9 $\unknown` | 公式写错了。报错只给 TeX 的第一条错误和它指向的那一行，fontspec 的字体特性警告已经略掉 |

## 限制

- 只支持行内公式 `$...$`，不支持 `$$...$$`。
- 不支持自定义宏包和导言区，公式里不要写 `\usepackage`。
- 非默认字体集下，标签文字仍是无衬线。
