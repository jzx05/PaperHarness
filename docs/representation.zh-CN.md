# 表示约定

Figo 的产物是源代码：方法图是 SVG。harness 依靠少量 `ph-*` 属性从源码中读出对象结构。2026-11-16 起属性名从 `data-ph-*` 改为 `ph-*`：浏览器和 SVG 解析器都照常读取，但它们不是标准属性，个别编辑器另存时可能丢掉（比如 Inkscape 的某些导出），所以交给 harness 检查的始终是 `figure.svg` 本身。旧素材包里 `data-ph-*` 的图不再被识别。面向 agent 的版本见 `figo/vector/guides/svg_conventions.md`，解析代码在 `figo/canvas/svg.py`。三处必须同步修改。

## 属性

| 属性 | 含义 |
| --- | --- |
| `ph-role` | `node`、`extra`、`edge`、`extra-edge`、`group`、`label`、`legend`、`title` |
| `id` | 有 role 的元素必须有 id，且唯一。id 是跨 revision 稳定的对象标识；节点和分组用冻结的 `layout.json` 里的 id |
| `ph-from` / `ph-to` | 边的起点、终点对象 id（可以是节点、分组或 extra；放大插图里的部件和被放大的模块可以互相替代，见下） |
| `ph-frame` | 指定对象自己的边框形状；默认取对象里第一个直属形状。框后面画了阴影时，编译器给真正的框加上它。嵌套对象里的 `ph-frame` 只算那个对象的，不算外层分组的。边框什么都不画（填充和描边都是 none 或全透明，或者透明度为 0；蓝本里没有框的部件就是这样）时，读者看不见它，检查改用对象实际画出来的东西（文字、图片、有颜色的形状、公式，不含箭头）的外接框来量重叠、溢出、端点和包含；什么都没画才退回用边框（2026-11-21 定：之前 agent 改隐形框就能改变检查结论，画面却没变） |
| `ph-owner` | 元素的逻辑父级：写了它的元素不管画在哪，解析时都当作嵌在这个对象里（文字归属、出框、组内包含、节点标签推断都按它算）。文字层里的文字和公式靠它归属节点（2026-11-18 加） |
| `ph-label` | 节点的名字；图里看得见的文字可以折行，也可以没有 |
| `ph-source` | 可选：来源论文小节 id（`paper_outline` 中的 `s3` 等） |

有 `id` 但没有 role 的元素记为 `element` 对象，参与 diff，但不参与布局检查。

**图层**（2026-11-18 定）：从后到前依次是不属于任何对象的图片、分组（框、分组的图片、成员）、节点和 extra（框、图片）、箭头，最后是文字层 `<g id="layer-text">`。所有文字（节点文字、分组标题、标签、箭头标签、公式）都在文字层，用 `ph-owner` 记归属。所以图片不会盖住箭头和文字，文字也不会被任何东西盖住。门槛对图片：边穿过不属于两端的 `<image>` 记 error；文字压在不相干的图片上、图片画在它覆盖的箭头或文字之后，记 warning。

`extra-edge`：引线，指向某个东西、不承载流程的线（比如放大插图和它放大的模块之间的虚线）。几何检查和边一样做。

## 和原图的对应

2026-12-14 起，SVG 只由重建画，对应的标准是原图，不是规格（按规格画的那一支随绘图会话删除，见 [design.md](design.zh-CN.md) §19）：

- 冻结的 `layout.json` 给每个节点、extra、分组一个 id，SVG 里用同一个 id；`ph-label` 是节点的名字（layout 的 `lines`，没写时取框里 OCR 读到的字）；
- 每条边 = 原图画的一支箭头，`ph-from`、`ph-to` 是它两端的对象；放大插图（写了 `zooms` 的分组）里的部件和它放大的模块，箭头接哪一个都行；
- 归属由冻结的 `layout.json` 决定：一个对象属于框住它中心的最小分组，SVG 里它就必须在那个分组的元素里面；
- `ph-role="extra"`：原图画的、不属于流程组件的框（比如某个阶段的概览框），原样保留，重叠、溢出、穿线这些几何检查和节点一样做；
- 原图的文字、位置、缺失区域由重建的门槛核对（`figo/edit/reconstruct/gate.py`，见 [edit.md](edit.zh-CN.md)）。

## 公式片段

原图里的公式由工具 `place_formulas` 用 XeLaTeX 排成矢量片段，直接写进它所属的节点里（agent 不手抄片段）。片段是一个嵌套的 `<svg>`，里面所有元素的 `id` 都以 `ph-f<键>-` 开头：键是公式（空白折叠后）和字体预设的哈希。这个前缀让同一张 SVG 里的多个片段互不共用 id。dvisvgm 的字形编号是 `g<字体号>-<字形码>`，我没能构造出两个不同字形共用一个编号的例子，但字体号取决于编译遇到的字体，也没法排除，所以保留命名空间。

片段上的 `ph-formula` 只是给人看的记录。片段里的元素有 `id` 但没有 role，记为 `element` 对象：参与 diff，不参与布局检查。

## 几何

几何全部来自浏览器（Playwright 驱动 Chromium）的实测：每个元素的框（经根元素屏幕变换的逆变换换回画布坐标）、每段文字的实际字号、线段两端的端点。没有浏览器就报错，不估算。

**箭头头部**（2026-11-25）：编译器的箭头头部用 `markerUnits="userSpaceOnUse"`，长和宽从蓝本量（`Pixels.head`：从尖端往回量和线同色的连续宽度，按头和线的宽度比乘到线宽上），量不出来时约为线宽的 5 倍、不小于 6 单位，且不超过箭头全长的一半。线停在头的底边里面一点，marker 的 `refX` 把尖端放到线的终点之外原来的位置：线一路画到尖端的话，它方形的末端会从越来越窄的三角形两侧露出来。所以测量端点时，路径末端如果挂着这样的 marker，端点算在尖端（`(viewBox 右边 - refX) / viewBox 宽 × markerWidth`），端点检查照常量的是箭头真正的终点。冻结后 `draw_arrow` 新增或重画箭头时走同一套 `arrows.draw`/`Markers`：线宽决定头的大小，端点吸附到两端对象的框；agent 不自己写 marker。

- 边的端点离开节点边框（箭头悬空）记 error；陷进节点内部（箭头可能被遮住）记 warning。
- 边的走线：浏览器沿每条线（`line`、`polyline`、`path`）每约 4 个单位取一个点，最多 400 个，交叉检查按这串点判断：穿过两端以外的节点、穿过文字、边的标签压线压框记 error；边和边交叉、反复进出同一个组记 warning。`scene.json` 里存的是化简过的折线（只留拐点）。
- 和蓝本的偏差：`layout.json` 冻结后，每个节点和分组在画布上的目标框由它换算而来，偏离超过阈值记 warning（design §8）。

## Revision 与 baseline

源码是唯一真源。toolkit 每次构造时（每次重建会话、`check`）都会比较源码哈希与最新 revision；不一致时（包括还没有任何 revision），先把当前源码记为一个 `baseline` revision。本次会话就从这个 baseline 开始，`diff_revisions` 默认也以它为对比基准。agent 用自己的工具改完 `figure.svg` 后，PostToolUse hook 记一个 `edit` revision。

## 可编辑性与 diff

这里的"可编辑"指对象级可编辑：文字、节点、边、分组都是可以单独寻址、修改的源码元素。整张位图嵌进 SVG 不算，导出检查会拦下"PDF 基本是一张位图"的情况。

diff 按 id 比较对象，只看对象**自身**的内容：属性、直属文字、自身边框（没有边框时用外接框）。成员节点改名不算分组本身改动，所以 diff 只列出真正改动的对象，不会把外层容器也算进去。

## 蓝本和 layout

- `layout.json` 是蓝本的 scene graph，坐标是蓝本的像素（`[x, y, w, h]`，原点在左上角），结构见 `figo/vector/layout.py`：`nodes`（蓝本画的每个组件一个，含形状和可见文字的分行）、`groups`（含标题框）、`edges`（起点、拐点、箭头尖，虚线，标签框）、`labels`（框外要保留的文字）、`illustrations`（要从蓝本裁出来的插画）。
- 编译（`figo/vector/compile.py`）把它变成符合本约定的初版 SVG：坐标按"画布 ÷ 蓝本"横纵分别缩放；框贴在描边的中线上（SVG 的描边以几何为中线）；样式从像素里测（`figo/canvas/measure.py`）；公式不进文字，由 `place_formulas` 补。
- 裁出来的插画是 `<image id="illus-…" href="assets/blueprint/illus-….png" ph-source="blueprint/blueprint.png#xywh=x,y,w,h">`，`ph-source` 记录它来自蓝本的哪个像素区域。
- 渐变可以用（`<defs>` 里的 `linearGradient`），解析时跳过 `<defs>`，不影响对象结构。`filter` 和 `pattern` 不行：Chromium 打印时会把它们栅格化，PDF 就不再是矢量的。
- 关系的标签只在 layout 给了 `label_box`（蓝本上有这个标签）时才编译进去。
- 节点的名字写在哪，照蓝本来（`figo/vector/naming.py`，2026-11-22）：
  - 框里的 OCR 文字有它的名字，就写在框里；
  - layout 的某个 `labels` 在框附近已经写了名字，框里就不再写；
  - 框外附近的 OCR 文字有它的名字，就写成这个节点自己的标注：`<g ph-role="label" ph-owner="节点">`。标注不算节点的文字，不受"字在框内"的检查，箭头也从它旁边经过。
- 组的标题写成 `ph-role="title"`，归这个组所有。标题不是组的成员，包含检查不管它，因为蓝本常把标题写在面板边框上或者框外。
- 编译完由浏览器量一遍（`figo/vector/fit.py`）：节点文字比框宽时，把字号缩小到放得下（最多缩到 60%），再挪回框内。编译器没有 Termes 的字宽数据，只能这样补。
- 这几条之前，4 个通过门槛的素材包重新编译后一共有 58 个门槛错误；之后是 28 个。剩下的大多要改布线：箭头避开文字、引线避开节点。

## 图标和生成的图片（M5）

- **图标**：`place_icon` 放进去的是一个嵌套的 `<svg id="icon-…" ph-source="icon:<图标集>/<名字>">`，里面只有基本形状（`path`、`circle` 等），颜色已经换成调用时给的颜色。
- **生成的图片**：`generate_asset` 放进去的是 `<image id="asset-…" href="assets/generated/asset-….png" ph-source="generated:asset-…">`，透明背景，按 `preserveAspectRatio="xMidYMid meet"` 放进框里。
- **素材出处**：每个图标和生成的图片在 `assets/provenance.json` 里都有一条记录（模型、提示词、尺寸、用量，或图标集、名字、来源网址）。门槛要求每个 `<image>` 都有出处：蓝本的裁图（`assets/blueprint/`）、论文自己的图（`extracted/figures/`），或者有记录的生成图片；其他的（包括 data URI）一律算 error。
- **文字只写在 SVG 里**：生成的图片里不能有文字，`generate_asset` 用 OCR 检查，有字就拒绝。图里所有文字都必须是 `<text>`，这样才能编辑、能检查。
