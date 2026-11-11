# 表示约定

PaperHarness 的产物是源代码：方法图是 SVG。harness 依靠少量 `data-ph-*` 属性从源码中读出对象结构。这些属性就是普通的 SVG 属性，任何编辑器都会保留。面向 agent 的版本见 `paperharness/figure/guides/svg_conventions.md`，解析代码在 `paperharness/canvas/svg.py`。三处必须同步修改。

## 属性

| 属性 | 含义 |
| --- | --- |
| `data-ph-role` | `node`、`edge`、`group`、`label`、`legend`、`title` |
| `id` | 有 role 的元素必须有 id，且唯一。id 是跨 revision 稳定的对象标识；节点和分组用规格里的 id |
| `data-ph-from` / `data-ph-to` | 边的起点、终点对象 id（规格关系的 `source` 和 `target`，可以是节点或分组） |
| `data-ph-frame` | 指定节点的边框形状；默认取节点里第一个直属形状 |
| `data-ph-label` | 规范标签，必须和规格组件的 `label` 一致；图里看得见的文字可以缩写、折行，也可以没有 |
| `data-ph-source` | 可选：来源论文小节 id（`paper_outline` 中的 `s3` 等） |

有 `id` 但没有 role 的元素记为 `element` 对象，参与 diff，但不参与布局检查。

## 和图规格的对应

硬门槛的"规格覆盖"按 id 对应，见 `paperharness/figure/gate.py`：

- 规格的每个组件 = 一个 `data-ph-role="node"`、`id` 相同的节点，`data-ph-label`（没有时取它自己的文字）和组件标签一致，忽略大小写和多余空白；
- 每条关系 = 一条边，`data-ph-from`、`data-ph-to` 和关系的两端一致；
- 每个分组 = 一个 `data-ph-role="group"`、`id` 相同的分组，组件写了分组的必须在它里面；
- 规格外的节点只记 warning。

## 公式片段

规格标签里的 `$...$` 由工具 `render_formula(latex, font_size, x, y)` 用 XeLaTeX 排成矢量片段，贴进组件的节点里。片段是一个嵌套的 `<svg>`，里面所有元素的 `id` 都以 `ph-f<键>-` 开头：键是公式（空白折叠后）和字体预设的哈希。这个前缀是门槛认出"排版出来的公式"的标记，也让同一张 SVG 里的多个片段互不共用 id。dvisvgm 的字形编号是 `g<字体号>-<字形码>`，我没能构造出两个不同字形共用一个编号的例子，但字体号取决于编译遇到的字体，也没法排除，所以保留命名空间。

硬门槛按这个前缀找公式，见 `paperharness/figure/gate.py` 的 `formula_findings`：组件标签里的每个公式必须出现在它自己的节点里，关系标签里的公式在图中任意位置出现即可。用 `<text>` 或 `<tspan>` 画出来的"公式"不算。片段上的 `data-ph-formula` 只是给人看的记录，门槛不读它。片段里的元素有 `id` 但没有 role，记为 `element` 对象：参与 diff，不参与布局检查。

## 几何

几何全部来自浏览器（Playwright 驱动 Chromium）的实测：每个元素的框（经根元素屏幕变换的逆变换换回画布坐标）、每段文字的实际字号、线段两端的端点。没有浏览器就报错，不估算。

- 边的端点离开节点边框（箭头悬空）记 error；陷进节点内部（箭头可能被遮住）记 warning。
- "占满画布"只算有 role 的对象，所以铺满画布的背景矩形不算内容。

## Revision 与 baseline

源码是唯一真源。toolkit 每次构造时（每次绘图会话、`check`、`mcp`）都会比较源码哈希与最新 revision；不一致时（包括还没有任何 revision），先把当前源码记为一个 `baseline` revision。本次会话就从这个 baseline 开始，`diff_revisions` 默认也以它为对比基准。agent 用自己的工具改完 `figure.svg` 后，PostToolUse hook 记一个 `edit` revision。

## 可编辑性与 diff

这里的"可编辑"指对象级可编辑：文字、节点、边、分组都是可以单独寻址、修改的源码元素。整张位图嵌进 SVG 不算，导出检查会拦下"PDF 基本是一张位图"的情况。

diff 按 id 比较对象，只看对象**自身**的内容：属性、直属文字、自身边框（没有边框时用外接框）。成员节点改名不算分组本身改动，所以 diff 只列出真正改动的对象，不会把外层容器也算进去。

## 计划中的变更

- **素材出处**（M5）：嵌入的每张图片（`<image>`）都标明来源：论文原图、图标库，还是生成的素材。生成的素材关联到 `assets/provenance.json` 里的记录。
- **文字只写在 SVG 里**（M5）：生成的素材里不能有文字，由 OCR 检查。图里所有文字都必须是 `<text>`，这样才能编辑、能检查。
