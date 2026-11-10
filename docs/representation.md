# 表示约定

PaperHarness 的产物是源代码：配图是 SVG，海报是单文件 HTML。harness 依靠少量 `data-ph-*` 属性从源码中读出对象结构。这些属性就是普通的 SVG/HTML 属性，任何编辑器都会保留。面向 agent 的版本见 `tasks/figure/guides/svg_conventions.md` 和 `tasks/poster/guides/poster_conventions.md`。三处必须同步修改。

## SVG 配图

| 属性 | 含义 |
| --- | --- |
| `data-ph-role` | `node`、`edge`、`group`、`label`、`legend`、`title`、`panel`、`figure` |
| `id` | 有 role 的元素必须有 id，且唯一。id 是跨 revision 稳定的对象标识 |
| `data-ph-from` / `data-ph-to` | 边的起点、终点对象 id |
| `data-ph-frame` | 指定节点的边框形状；默认取节点里第一个直属形状 |
| `data-ph-label` | 规范标签；文字被缩写或折行时使用 |
| `data-ph-source` | 来源论文小节 id（`paper_outline` 中的 `s3` 等） |

有 `id` 但没有 role 的元素记为 `element` 对象，参与 diff，但不参与布局检查。

## HTML 海报（冻结）

paper2poster 已暂停，这部分约定保持现状，不再扩展。

- 带 `data-ph-canvas` 的元素就是页面，尺寸即印刷尺寸。
- 内容块用 `<section id="panel-..." data-ph-role="panel">`，图用 `<figure id="figure-..." data-ph-role="figure">`，标题区用 `data-ph-role="title"`。
- 浏览器测量每个对象的框、内容溢出（`scrollHeight > clientHeight`）、最小字号，以及加载失败的图片。
- 填充：每个面板是一张卡片，它的父元素是一栏。卡片的填充比 = 内容需要的高度 ÷ 布局给它的高度；栏的填充比 = 最后一个子元素的底边到栏顶的距离 ÷ 栏高。与有面板的栏同级、`class` 相同、但没有面板的元素算作空栏。目标区间是 0.90–1.00，算法见 `paperharness/canvas/fill.py`。

## 几何来源与严重程度

| 来源 | 何时 | 精度 |
| --- | --- | --- |
| `exact` | 用 Playwright 渲染 | 浏览器测量所有元素的框（含文字） |
| `approx` | null 渲染器 | 形状和线段按属性精确计算；文字宽度按字符类别估算 |
| `none` | 没有浏览器的 HTML | 只有结构，没有几何 |

依赖文字几何的检查（文字溢出、文字碰撞、组包含）在 `approx` 下降级为 warning，避免误报变成"错误"。节点重叠在两边都有边框形状时按 error 处理。边的端点和节点边框都来自源码坐标，两种模式下都是准确的：端点离开节点边框（箭头悬空）记为 error；端点陷进节点内部（箭头可能被遮住）记为 warning。

## Revision 与 baseline

源码是唯一真源。toolkit 每次构造时（`run`、`check`、`mcp`）都会比较源码哈希与最新 revision；不一致时（包括新 workspace 还没有任何 revision），先把当前源码记为一个 `baseline` revision。本次会话就从这个 baseline 开始，`diff_revisions` 默认也以它为对比基准。

## 可编辑性与 diff

这里的"可编辑"指对象级可编辑：文字、节点、边、分组、海报面板都是可以单独寻址、修改的源码元素。整张位图嵌进 SVG 或 HTML 不算。

diff 按 id 比较对象，只看对象**自身**的内容：属性、直属文字、自身边框（没有边框时用外接框）。成员节点改名不算分组本身改动，所以 diff 只列出真正改动的对象，不会把外层容器也算进去。HTML 场景没有直属文字的信息，会退回比较对象的全部文字。

## 计划中的变更（M1）

下面这些会和 `tasks/figure/guides/svg_conventions.md`、`paperharness/canvas/svg.py` 一起改，属性名到时再定：

- **和图规格对应。** 规格里的每个组件对应一个节点，每条关系对应一条边，按 ID 或规范标签 `data-ph-label` 对应起来。硬门槛的"规格覆盖"检查靠这层对应关系。
- **素材出处。** 嵌入的每张图片（`<image>`）都标明来源：论文原图、图标库，还是生成的素材。生成的素材关联到 `assets/provenance.json` 里的记录。
- **文字只写在 SVG 里。** 生成的素材里不能有文字，由 OCR 检查。图里所有文字都必须是 `<text>`，这样才能编辑、能检查。
