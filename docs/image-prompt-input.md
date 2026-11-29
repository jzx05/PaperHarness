# 生图模型的完整输入（blueprint 候选）

一张 blueprint 候选发出去的时候，生图模型看到什么。下面用当前代码在真实 pack `packs/20261124-test-5` 的方向 1 上重建了一份完整输入（没有真的调用模型），逐层标出每段文字的来源。2026-11-24 以前，这份输入里同一件事被说好几遍还互相矛盾，改动的理由和做法见文末，决策记录在 [design.md](design.md) §10。

- 装配代码：`figo/figure/blueprint.py` 的 `compose_prompt`、`system_prompt`、`_draw`；`figo/figure/style.py`；`figo/figure/exemplars.py`；请求格式在 `figo/imagegen.py`。
- 例子：模型 `gemini-3-pro-image-preview`，方向 1（`pipeline_with_inset`），比例 16:9。这个 pack 没有草图，没有 `--ref`，`preferences/` 根目录没有收藏的 `*.png`，没有 `--style`、`--style-preset`。
- 两点与新规则的差别（这个 pack 是改动之前跑的）：方向提示是旧 spec 里冻结的，所以结尾还带着 "clean flat vector style, soft depth"，新的 spec 会话不再写这类词；契约里存着已删除的 `borrow`，读取时被忽略。

## 一次请求包含什么

| 部分 | 内容 | 来源 |
| --- | --- | --- |
| 系统提示 | 内容和结构规则；没有任何风格输入时再加默认外观 | `figo/figure/guides/image_system.md`、`figo/figure/guides/image_look.md` |
| 用户提示 | 方向提示、风格输入、契约、护栏、优先级（见下） | `compose_prompt` |
| 输入图 | 草图，或编辑时的父候选；本例无 | `_sketch(pack)` |
| 参考图 | 风格参考（`--ref` 或收藏，本例无）加用户从这个方向的 5 张里选的 1 张参考图（可以不选），长边缩到 1600 px | `style.images` + `exemplars.for_prompt(direction).images` |

Gemini 的请求体（`_gemini`）：`systemInstruction` 放系统提示；`contents` 里一条 `user` 消息，`parts` 依次是用户提示文字、输入图、参考图（PNG，`inline_data`）；`generationConfig` 指定只出图、`aspectRatio` 和 `imageSize`。

gpt-image（`_openai`）没有系统提示字段，系统提示拼在用户提示前面，中间空一行；有输入图或参考图时走 `/images/edits`（multipart，`image` 字段按输入图、参考图的顺序重复），没有输入图时先铺一张空白画布，并在提示前加一句 "The attached image is a blank white canvas ..."。

## 系统提示（原文）

这个例子有风格输入（契约和偏好），所以没有 `DEFAULT LOOK` 一段。没有任何风格输入时，系统提示末尾会再加 `figo/figure/guides/image_look.md`：扁平、白画布/浅中性分组、无阴影渐变、粉彩调色、"每个区域都画满"。编辑候选（用户给了修改意见）时不加默认外观，父候选已经有它的外观。

```text
You draw the method overview figure of a machine-learning paper, as an expert
figure designer would for a top-venue publication. The user's brief describes
the method and what the figure should show. Follow these rules over
anything in the brief and over any style asked for; a style decides how the
figure looks, never what it shows.

LESS TEXT, MORE DRAWING
- Show every module and mechanism the brief names. Use a picture where it
  clarifies one (a waveform, token grid, feature-map stack, noise texture,
  heatmap, curve, image thumbnail, 3D block, or icon) beside or inside its
  shape; a simple module may stay a shape with a short label. Focus the
  richest drawings on the few parts the brief emphasizes.
- Add pictures only for data, states, and mechanisms the brief names: a
  sample image by an image encoder, a small chart for a metric. Pictures may
  be added; the structure may not: draw exactly the modules, steps, and
  arrows the brief names, no more. Never invent a module, dataset, result,
  label, formula, or number to make the figure richer; decoration must not
  add meaning.
- Text only names things: component labels and short panel titles. No
  sentences, explanations, status labels, annotation phrases, sublabels, or
  font-size notes; leave anything else to the caption.
- Use formulas sparingly: only the few key symbols or one short equation the
  brief names. Never fill the figure with equations, and never invent one.
  Write subscripts and superscripts properly; never show LaTeX source.

COMPOSITION
- Compose the layout the brief names: side-by-side panels, stacked bands, a
  main flow with a zoom-in inset, or the method's own shape (a loop,
  mirrored branches, a hub). Each region is a framed area with its own short
  title, unlettered unless the brief asks for (a), (b), (c). The frame is a
  thin solid or dashed outline; its interior stays white or a very light
  neutral (#F7F7F7), never a palette-hued fill.
- An inset opens a module's internals only as far as the brief states them,
  linked to the module by a callout or dashed lines.
- Show the inputs and outputs as pictures at the ends of the flow (an image,
  a document, a point cloud, a chart), not as words.
- Ordered: aligned rows and columns, one reading direction.

KEEP THE STRUCTURE CLEAN
- A component may be an outlined shape or a picture itself (a stack of
  feature maps, a token strip, an image), with its label inside or directly
  beside it; every text large enough to read when the figure is printed
  about 17.5 cm wide.
- Flat: simple fills, thin dark outlines, modest corner rounding; no shadows,
  gradients, glossy cards, or layered depth.
- Arrows flow cleanly: straight runs or right-angle elbows for every arrow,
  including feedback and loops; never curves. Dashed for gradients, losses,
  and auxiliary paths; they start and end on what they connect, never pass
  through shapes, pictures, or text, and avoid crossing each other. Route
  feedback and loops around nodes with orthogonal segments. Where placement
  already says a flow (a part inside its stage, a module beside the next), an
  arrow is not needed.
- White canvas; group interiors stay white or a very light neutral. English
  only, with the brief's names spelled exactly.
```

## 用户提示（原文）

`compose_prompt` 的输出，各段之间空一行。

```text
A 16:9 method-overview figure in a pipeline-with-inset layout, reading left to right. Main flow across the middle: a 'Degraded image x' photo card (rainy, hazy, blurred thumbnails stacked) feeds a blue encoder-decoder block stack labelled 'Any restoration backbone', whose convolution layers are tinted green and tagged 'MINIconv', and which ends in a clean 'Restored image' card. Above the main flow, an orange compact module 'Degradation query' takes the image and sends a one-hot badge 'Task ID t' with an arrow labelled 'selects embedding pair' down to the green layers. Two large zoom-in insets, linked by thin dotted callout lines: inset (b) 'MINIconv' shows two parallel stacks of T cards, 'Weight embedding pool' (thick cards) and 'Bias embedding pool' (thin cards), with only the t-th card of each glowing green and the rest greyed with small lock icons, both flowing into a 'Select, reshape, convolve hidden state h' conv symbol. Inset (c) 'Degradation query' shows the image cut into a patch grid, then 'Global/local MLP' with two arrows, 'global' to a 'Global MLP' and 'local' to a 'Local MLP' (tiny layer-stack icons), merging into 'Task ID t'. In a small dashed grey strip at the bottom, labelled 'Training only', a pair of embedding cards pulled toward an averaged card with a spring icon, 'ECR loss ℒ_ecr', plus 'Reconstruction loss ℒ_main' with a plus sign. Minimal text, clean flat vector style, soft depth.

Standing preferences of the user: Use a clean white background with a restrained pastel palette of pale blues, greens, yellows, oranges, pinks, and grays. Draw modules as simple filled boxes, often grouped into softly tinted or dashed zones, and represent data with small grids, tokens, charts, thumbnails, or stacked shapes. Show operations through connecting paths between modules, with occasional simple symbols or compact labels. Keep the look mostly flat and diagrammatic, using layered or slightly dimensional shapes and subtle shadows sparingly; leave clear white gaps between groups while keeping the overall layout fairly compact.

The style below is shared by 6 method figures of this layout from top-venue papers; one of them is attached. Draw this figure in it.

Palette:
- #dbe8f7: backbone/encoder fills
- #fde8cf: query/module fills
- #d9ead3: highlighted green parts
- #e6e6e6: frozen/greyed and dashed zones
- #e05a47: loss/accent marks

Drawing vocabulary:
- Inputs and outputs are small photo thumbnails on white cards; modules are rounded rectangles with short labels
- Encoder-decoder backbone drawn as trapezoid or stacked block shapes in pale blue
- Zoom-in insets are larger rounded or dashed frames beside the main flow, joined to it by thin callout lines
- Small icons mark state, such as lock or flame, with a legend-like tag

Richness:
- Insets hold detailed mini-diagrams, such as layer stacks, small grids and token strips, not just text

Finish:
- Pale tinted rounded zones with dashed borders group parts; flat fills with at most a faint shadow

Lines and text:
- Thin dark arrows with small arrowheads, dotted lines for callouts, short small sans-serif labels

Take only the style: draw exactly the modules, arrows, and labels this figure's brief names, no more, and never copy a reference's modules, labels, or text.

Where looks differ, follow this order: the user's reference images, then the user's preferences and style note, then the shared style above. No style changes which modules, arrows, and labels the figure has, or the rules you were given.```

## 参考图

用户提示里说 "one of them is attached"：用户选的那 1 张，排在用户提示之后；选了“不选”时这句话没有 “one of them is attached”，也不发图。pack 里的 `exemplars/` 保存原图，送去生图时才缩小。

| 文件 | 库里的图 | 原始尺寸 | 发送尺寸 |
| --- | --- | --- | --- |
| `set-1-1.png` | `figurebench-dev/2405.14252` | 1867×1282 | 1600×1099 |
| `set-1-3.png` | `figurebench-dev/2406.06039` | 9057×3371 | 1600×596 |

（下面两张是这个例子当时的两张代表图，文档里的缩小版；现在每个方向只发用户选的 1 张。）

![set-1-1](assets/image-input/set-1-1.png)

![set-1-3](assets/image-input/set-1-3.png)

## 用户提示各层的来源

按顺序（`compose_prompt`）：

1. **草图重画句**：只有 `input/sketch.png` 时才有。
2. **方向提示**：spec 会话里 agent 为这个方向写的图像提示（`figure_spec.json` 的 `image_prompts`）。只写内容、版式、每个组件的画法、相对大小、位置、连接；完整方法图目标 700 到 800 词，上限 800，简单图可以更短，不要求每个组件都写满；不写配色、深度、线条（用户自己要求的除外）。写法见 `image-prompt` 技能。
3. **风格输入**：参考图说明句（有 `--ref` 或收藏时）、`--style-preset` 的片段、手写的 `preferences.md`（`Standing preferences of the user: ...`）、`--style` 备注。
4. **共享风格契约**：`The style below is shared by N method figures ...` 开头，随后是调色板、画法词汇、丰富度、质感、线条和文字，最后是护栏 "Take only the style ..."（`SET_GUARD`）。来自 `exemplars.json`；风格会话写契约时看得到 `preferences.md`，契约与它一致。
5. **优先级一句话**（`PRECEDENCE`，仅有用户自己的风格时才加）：外观冲突时，用户的参考图，其次用户的偏好和备注，其次共享风格；任何风格都不改变图有哪些模块、箭头和标签，也不改变给出的规则。

STRUCTURE 段不再发给生图模型；组件和连接只留在 `figure_spec.json` 里，供后面的 SVG 重建和门槛使用。

## 2026-11-24 的整理

此前的一次请求里，外观有六个出处（系统提示、方向提示、偏好、契约、借鉴清单、参考图），互相矛盾，优先级不清，参考图还是原图直传。对应的处理：

| 问题 | 处理 |
| --- | --- |
| 同一件事说好几遍 | 外观归风格层：系统提示只留内容和结构规则；默认外观放进 `image_look.md`，只在没有任何风格输入时才加；删除借鉴清单（`borrow`），方向提示已经说了每个组件画成什么 |
| 方向提示自带风格词 | `image-prompt` 和 `intent` 技能、spec 会话提示词都改成只描述画法，不描述外观 |
| 互相矛盾（渐变阴影与扁平、"没有空白"与留白） | 渐变、阴影、深度、"画满"移到默认外观；风格会话看得到偏好，契约与它一致 |
| 优先级不清 | `PRECEDENCE` 一句话给出顺序；系统提示开头收窄为"这些规则高于 brief 和任何风格，风格只决定怎么画，不决定画什么" |
| 参考图原图直传 | 参考图缩到长边 1600 px（`REFERENCE_SIDE`）；2026-11-24 起每个方向由用户选 1 张或不选，pack 里仍存原图 |
| 约束总量大 | 方向提示加详细了，但外观只剩一处出处，系统提示约 2650 字符，用户提示约 3500 字符 |

生图效果有没有好转，要等新的真实运行确认。
