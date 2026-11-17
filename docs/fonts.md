# 字体与公式

图里的文字和公式用同一种字体。标签文字由浏览器按画布根节点的 `font-family` 画；公式由 XeLaTeX 编译，再用 dvisvgm 转成 SVG 路径，所以公式不依赖浏览器装没装这个字体。

## 默认字体

默认是 `liberation-sans`（Helvetica/Arial 一类的无衬线体），常规字重。依据是对 gpt-image 快速版文字的实测（2026-11-11，`gpt-image-2.5-flare`，`tinyloop` 示例）：

| 文字 | 笔画 ÷ 大写字高 |
|---|---|
| 快速版（参照） | 0.133 |
| 浏览器画的 Liberation Sans 400 | 0.131 |
| TeX 编译的 Liberation Sans | 0.127 |
| Liberation Sans 700（粗体） | 0.202 |

- 粗体是参照的 1.5 倍，所以画布不设字重，层次靠字号。
- 参照的墨色近黑（RGB 约 4, 9, 14）。绘图指南要求文字用 `#05090e`；`#2d3748` 这类石板灰会让同样的笔画读起来更细。
- 量法：把参照和候选放到同一个字高下，取一个词在 x 高度带里各笔画宽度的中位数，除以首字母的大写字高。参照和候选用同一套算法，抗锯齿对两边的影响一样。

## 字体集

| 名称 | 风格 | 文字字体 | 数学字体 |
|---|---|---|---|
| `liberation-sans`（默认） | 无衬线 | Liberation Sans | Latin Modern Math；字母和数字用 Liberation Sans（直体、斜体） |
| `stix-two` | 衬线 | STIX Two Text | STIX Two Math |
| `latin-modern` | 衬线 | Latin Modern Roman | Latin Modern Math |
| `new-computer-modern` | 衬线 | New Computer Modern | New Computer Modern Math |
| `tex-gyre-termes` | 衬线 | TeX Gyre Termes | TeX Gyre Termes Math |
| `libertinus` | 衬线 | Libertinus Serif | Libertinus Math |

选择字体集：

```bash
paperharness new paper.pdf --font latin-modern
```

```toml
# config.toml
[font]
set = "liberation-sans"
```

名字写错时，命令行在花钱之前就报错（退出码 2）。选定的名字存在 `pack.json` 的 `options.font` 里；只改公式的字体，标签文字始终是画布根节点的无衬线字体栈（`Liberation Sans, Arimo, Helvetica, Arial, sans-serif`）。所以换成衬线集时，公式和标签的字体不一致，只有默认集两者一致。

## 怎么加载字体

字体集只存名字，不存路径。`fontspec` 接受两种名字：fontconfig 认识的字体族名（`Liberation Sans`、`Latin Modern Math`），或 TeX Live 自己能找到的文件名（`STIXTwoMath-Regular.otf`）。哪种可用取决于发行版怎么装它。`tests/unit_tests/paperharness/fonts` 对每个字体集编译一个公式，这台机器加载不了的集会在那里失败，而不是在付费的绘图会话里。

`liberation-sans` 的数学部分：先用 Latin Modern Math（符号、运算符、`\mathcal`、`\mathbb`），再把 `\mathup` 和 `\mathit` 的拉丁字母、希腊字母和数字换成 Liberation Sans，所以变量 `\hat{y}_t`、希腊字母和 `\text{...}` 都和标签同一个字体。符号仍来自 Latin Modern Math，笔画比字母略细。

## 流程

1. 规格会话在标签里写 `$...$`，例如 `"Output $\hat{y}_t$"`。公式随规格冻结，绘图会话不能新增。机器上没有 XeLaTeX 时，规格会话不会被告知写公式，`submit_spec` 也会拒绝带公式的规格（规格不能要求没人画得出的东西）。
2. 绘图会话写好形状和文字之后，用一次 `place_formulas` 放进所有公式：每项给 `latex`（和标签里写的一模一样）、`into`（组件的节点 id）、`font_size`（旁边文字的字号）和 `x`、`y`。工具把按这个字号缩放好的嵌套 `<svg>` 直接写进 `figure.svg` 里对应的元素，agent 不手抄片段；同一个元素里再放一次同一个公式就是替换，用来挪位置。笔画随字母一起缩放，所以公式和标签一样粗。
   为什么不让 agent 自己贴（2026-11-17 改）：一个公式片段几 KB 到 27 KB，一次真实运行里 22 个片段加起来 179 KB，agent 要在一次回复里把它们连同整张图重新写出来，回复流了 15 分钟，被中转站掐断三次，整个会话因此结束。
3. 编译：XeLaTeX 编出 `.xdv`，dvisvgm 转成只含路径的 SVG（`--no-fonts --exact-bbox`），结果缓存。片段里所有 id 都加上 `ph-f<键>-` 前缀，多个公式才能放进同一张 SVG。
4. 门槛：每个公式都必须以这个前缀出现在对应的节点里（见下）。

缓存在 `<素材包>/assets/tex/<哈希>.svg`，哈希是公式（空白折叠后）加字体预设的 sha256 前 16 位，也是片段 id 的前缀。预设一变哈希就变，不会读到用旧字体编出来的结果。

## 系统要求

公式是可选功能。没有 TeX Live 时图里就没有公式，其余照常；`place_formulas` 返回 `place_failed`。

```bash
sudo apt install texlive-xetex texlive-fonts-extra dvisvgm fonts-liberation
```

## 门槛

规格里的每个公式都必须真的用 `place_formulas` 排出来并放进图里：组件标签里的公式要在它自己的节点里，关系标签里的公式在图中任意位置。判断靠片段 id 的前缀，所以用 `<text>`、`<tspan>` 手写的下标和希腊字母不算，哪怕看上去一样。没过时，报错写明哪个对象缺哪个公式。这一步只在机器能排版公式时检查。

标签里没有 `$` 的符号，比如箭头上的 `score < τ`，照常写成文字。

## 排错

| 现象 | 处理 |
|---|---|
| `xelatex not found`、`dvisvgm not found` | 装上面的包 |
| `fontspec Error: The font "..." cannot be found` | 缺字体：`fonts-liberation`，或 `texlive-fonts-extra` |
| `XeLaTeX failed: ! Undefined control sequence. l.9 $\unknown` | 公式写错了。报错只给 TeX 的第一条错误和它指向的那一行，fontspec 的字体特性警告已经略掉 |
| `the formula $...$ of its label is not typeset` | 门槛没找到这个公式的片段：用和标签完全一样的 LaTeX 调 `place_formulas`，`into` 写该节点的 id |

## 限制

- 只支持行内公式 `$...$`，不支持 `$$...$$`。
- 不支持自定义宏包和导言区，公式里不要写 `\usepackage`。
- 非默认字体集下，标签文字仍是无衬线。
