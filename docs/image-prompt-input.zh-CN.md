# 生图模型的完整输入（blueprint 候选）

一张 blueprint 候选发出去的时候，生图模型看到什么。下面用当前代码在真实 pack `packs/paper/test_6` 的方向 1 上重建了一份完整输入（没有真的调用模型），逐层标出每段文字的来源。2026-11-29 按两轮 grill 重整过一次，改动的理由和做法见文末，决策记录在 [design.md](design.zh-CN.md) §10。

- 装配代码：`figo/figure/blueprint.py` 的 `compose_prompt`、`system_prompt`、`_draw`；`figo/figure/style.py`；`figo/figure/exemplars.py`；请求格式在 `figo/imagegen.py`。
- 例子：模型 `gemini-3-pro-image`，方向 1（`stage_panels`），比例 16:9。这个 pack 没有草图，没有 `--ref`，`preferences/` 根目录没有收藏的 `*.png`，没有 `--style`、`--style-preset`；`preferences.md` 是 Tableau 10 配色。
- 与新规则的差别（这个 pack 是重整之前跑的）：方向提示只有 450 词，现在的 `submit_spec` 会退回它（15 个组件至少要 600 词）。

## 一次请求包含什么

| 部分 | 内容 | 来源 |
| --- | --- | --- |
| 系统提示 | 内容和结构规则；没有图片决定风格时加固定形状（直角、直角箭头）；没有任何风格输入时再加默认外观 | `figo/figure/guides/image_system.md`、`image_shapes.md`、`image_look.md` |
| 用户提示 | 方向提示、风格输入、契约、护栏、优先级（见下） | `compose_prompt` |
| 输入图 | 草图，或编辑时的父候选；本例无 | `_sketch(pack)` |
| 参考图 | 风格参考（`--ref` 或收藏，本例无）加用户从这个方向的 5 张里选的 1 张参考图（可以不选），长边缩到 1600 px | `style.images` + `exemplars.for_prompt(direction).images` |

Gemini 的请求体（`_gemini`）：`systemInstruction` 放系统提示；`contents` 里一条 `user` 消息，`parts` 依次是用户提示文字、输入图、参考图（PNG，`inline_data`）；`generationConfig` 指定只出图、`aspectRatio` 和 `imageSize`。

gpt-image（`_openai`）没有系统提示字段，系统提示拼在用户提示前面，中间空一行；有输入图或参考图时走 `/images/edits`（multipart，`image` 字段按输入图、参考图的顺序重复），没有输入图时先铺一张空白画布，并在提示前加一句 "The attached image is a blank white canvas ..."。

## 系统提示（原文）

这个例子有风格输入（偏好和契约），所以没有 `DEFAULT LOOK` 一段。没有任何风格输入时，系统提示末尾会再加 `figo/figure/guides/image_look.md`：只有一条默认配色（每个色相标一类部件、一个强调色）。编辑候选（用户给了修改意见）时不加默认外观，父候选已经有它的外观。

```text
You draw the method overview figure of a machine-learning paper, as an expert
designer would for a top-venue publication. The user prompt is the brief: the
method, the layout, and what each part is drawn as. These rules come first,
and no brief or style overrides them. A style decides how the figure looks,
never what it shows.

CONTENT
- Draw every module, step, and arrow the brief names, and nothing else. Never
  invent a module, dataset, result, label, formula, or number.
- Draw, don't box: show each part by what it is or does, as vividly as the
  brief allows. A bare labeled box is the last resort.
  - Inputs and outputs are concrete pictures: a photo-like thumbnail of the
    scene, a robot arm, a rendered object, a document page, a point cloud, a
    waveform. Never an icon or a word where a picture can stand.
  - Data looks like data: token strips, grids of cells, stacks of feature
    maps, heatmaps, trajectories, point sets.
  - A module shows its work inside it: cells changing as they pass, a small
    graph in a graph network, a short chain of states in an iterative block.
- Let the data change visibly along the flow. The picture leaving one part is
  the picture entering the next, transformed: noisy to clean, coarse to fine,
  scattered to aligned.
- Explain the key mechanism with a small picture inside or beside its part: a
  before/after pair, a few steps of a process, one input under two
  transformations. It adds no module and no label.
- Give the richest drawing to the parts the brief stresses.

TEXT
- Text only names things: the component labels and short region titles,
  spelled exactly as in the brief. No sentences, notes, status words,
  sublabels, or arrow captions the brief does not name.
- Formulas only where the brief names one, with real subscripts and
  superscripts, never LaTeX source.
- English only, every letter in a Roman serif face like Times, regular or
  bold.

COMPOSITION
- Follow the layout the brief names: side-by-side panels, stacked bands, a
  main flow with a zoom-in inset, or the method's own shape (a loop, mirrored
  branches, a hub).
- Keep one reading direction, with parts on a shared grid: their edges and
  centers line up in rows and columns, and arrows between neighbors are
  short.
- Each region has a short title and an outline. Letter regions (a), (b), (c)
  only when the brief asks.
- An inset opens a part into the two or three steps the brief states for it,
  no further, and is linked to the part by a dashed callout.

SIZE AND DENSITY
- Modules are the largest shapes. Input, output, and data pictures are small,
  about half the height of the module they connect to or less, and have no
  frame of their own unless the brief asks for a card.
- Fill space with detail, not size: where a region has room, draw more inside
  its parts (more cells, a few steps, a small glyph). Never enlarge a shape or
  a picture to fill a gap.
- Pack the parts tightly and evenly: neighbors sit one small gap apart, about
  a label's height, and the gap is the same throughout a region. A region's
  outline hugs its parts with a narrow margin.
- Size each region to its content: a region with less to show is narrower
  or shorter, never stretched to match a neighbor, so no frame holds an
  empty corner or strip. White space separates groups; it is never a large
  blank area.

LOOK
- Outlines may be thin or bold, solid or dashed, as the style chooses. A
  shape that carries meaning keeps it: a tapered encoder, a round node, a
  database cylinder.
- Flat, plain fills. No shadows, gradients, glow, glossy surfaces, or 3D
  blocks; a stack of feature maps is drawn as offset flat sheets.

ARROWS
- Solid for data flow; dashed for losses, gradients, and auxiliary paths.
- An arrow starts and ends on the parts it connects. It never crosses a shape,
  a picture, or text, and avoids crossing other arrows. Where placement
  already shows the flow (a part inside its stage, a module beside the next),
  leave the arrow out.

SHAPES
- Boxes are rectangles with sharp, square corners, never rounded: modules,
  region frames, insets, and data cards alike.
- Every arrow runs straight or bends at right angles, feedback and loops
  included; never a curve. Route a loop around the parts in right-angle
  segments.
```

`SHAPES`（`figo/figure/guides/image_shapes.md`）是我们的固定形状，只在请求里没有可以学风格的图片时才加上。用户从范例库选的参考图、用户自己的 `--ref`、以图改图时的父候选，都不加它：那时以图片自己的圆角和曲线为准（2026-12-15 起）。

## 用户提示（原文）

`compose_prompt` 的输出，各段之间空一行。

```text
Draw a 16:9 method comparison for a printed width of 17.5 cm using a stage-panels layout. Three independent side-by-side panels read left to right: ‘Diffusion Policy’, ‘Our method’, ‘Equivariant Diffusion Policy’. Their processing flows downward, with comparable components aligned across columns. Give the middle panel a little more room. The immediate message is that our method changes the visual encoder while retaining the original standard diffusion backbone; the right baseline uses equivariant perception and denoising. These are alternative methods, so their panels have no interconnecting arrows.

In the left panel, place ‘Image observation’ at the top as a generic manipulation-image thumbnail. Below it draw ‘CNN vision encoder’, a compact encoder silhouette with a small bank of generic feature tiles inside. Below the encoder put ‘Diffusion backbone’, a network block holding a trajectory-and-noise motif. Place ‘Noisy action’ as a small side-input card next to the backbone, containing a disordered trajectory glyph. Finish below with ‘Noise-free action’, an orderly short trajectory or pose sequence. The baseline input and action drawings leave the camera configuration and action coordinate frame unspecified.

In the middle panel, ‘Eye-in-hand image’ is a thumbnail card with a small camera attached to a gripper pictogram inside that card. Beneath it place ‘Equivariant CNN’, drawn with an ordered bank of orientation-sensitive feature tiles inside its encoder silhouette. Make these tiles the main visual explanation of symmetry-aware perception, without adding a separate feature box. Below sits ‘Diffusion backbone’, using the same shape and internal glyph as the left panel's ordinary backbone. Its side input ‘Noisy action (gripper frame)’ contains a disordered trajectory and a local coordinate triad attached to a gripper silhouette. The output ‘Noise-free action (gripper frame)’ below contains an orderly trajectory and the same gripper-anchored triad. The paired local references show that both actions use the gripper frame.

In the right panel, the top ‘Image observation’ card contains generic manipulation imagery. It feeds ‘Equivariant vision encoder’, whose schematic encoder contains orientation-sensitive tiles related to the middle encoder's motif. Beneath it draw ‘Equivariant diffusion backbone’, a network block with orientation-sensitive feature structure as well as the denoising motif. A ‘Noisy action’ side card with a disordered trajectory enters this backbone. A ‘Noise-free action’ card beneath it shows an orderly trajectory. Leave the baseline camera and action frame unspecified.

In each panel, connect image to encoder, encoder to backbone, noisy action to backbone, and backbone to noise-free action. Keep these as separate observation-conditioning and noisy-action inputs to the backbone. The image card in the middle is the sole observation input. Treat the three trajectory outputs as essential endpoints of denoising, with no extra execution stage. Frame Averaging, proprioception, transformation proofs, performance claims, and training details remain in the caption or paper.

The user's standing preferences:

PALETTE
- Start from this palette for the figure's main fills.
- Base colors (accents, outlines, small marks): #4E79A7 #F28E2B #E15759 #76B7B2 #59A14F #EDC948 #B07AA1 #FF9DA7 #9C755F #BAB0AC
- Pastel fills (large shapes; text #222222): #CAD7E5 #FBDDBF #F6CDCD #D6E9E8 #CDE3CA #FAEFC8 #E7D7E3 #FFE2E5 #E1D6CF #EAE7E6
- Neutral: #E4E6E9.
- Use 8-12 of these hues for large fills; up to 14 base hues for small marks, each paired with a label or a distinct shape.

COLOR USE
- Other colors are fine where the drawing needs them: dark #222222 text and outlines, and the colors inside pictures.
- Neighboring or sibling modules take different hues; reuse a hue only for parts of the same kind. Text stays high-contrast on its fill.

TEXT
- Set text in a Roman serif face (Times-like); italic for mathematical identifiers.

SHARED STYLE
The look below is shared by 5 method figures of this layout from top-venue papers; one of them is attached. Draw this figure in that look.

Richness:
- Give each important processing shape a small internal schematic glyph or data motif so the computation is visible without long annotations.

Finish:
- Keep the drawing flat with thin dark outlines, modest corner rounding, and clean white or very light neutral interiors.
- Use restrained neutral outlines or dashed boundaries to separate detail regions while leaving generous white gaps around them.

Lines and text:
- Use sparse short labels in a Times-like serif face, with titles visibly larger or heavier than component labels.
- Use thin solid connectors with small filled heads, routed as straight runs or right-angle elbows between aligned elements.

Take only the look from these figures: never their modules, labels, or text.

Where looks differ, follow this order: the user's reference images, then the user's preferences and style note, then the shared style above. No style changes which modules, arrows, and labels the figure has, or the rules you were given.
```

## 参考图

用户选的那 1 张排在用户提示之后，用户提示里的 `LOOK` 段指向它（2026-12-15 起；上面的例子在这之前，仍是共享风格的写法）。选了“不选”时发共享风格，不发图。pack 里的 `exemplars/` 保存原图，送去生图时才缩到长边 1600 px（`REFERENCE_SIDE`）。

| 文件 | 库里的图 | 原始尺寸 | 发送尺寸 |
| --- | --- | --- | --- |
| `set-1-5.png` | `figurebench-dev/2406.01062` | 2813×971 | 1600×552 |

## 用户提示各层的来源

按顺序（`compose_prompt`）：

1. **草图重画句**：只有 `input/sketch.png` 时才有。
2. **方向提示**：spec 会话里 agent 为这个方向写的图像提示（`figure_spec.json` 的 `image_prompts`），按 `image-prompt` 技能写：每个组件里面和旁边画什么、相对邻居多大、在哪、怎么连，新意机制画成一张小图；不写配色、质感、底色和箭头形状。完整方法图 700 到 800 词；`submit_spec` 退回每个组件不足 40 词（上限 600）、含被排除外观词、或 `labelled '…'` 里有 spec 没有的文字的方向提示。
3. **风格输入**：参考图说明句（有 `--ref` 或收藏时）、`--style-preset` 的片段、手写的 `preferences.md`（独立一段，以 "The user's standing preferences:" 开头，内容是 PALETTE / COLOR USE）（这个方向选了范例库的图时不发）、`--style` 备注。
4. **选中那张图的风格**（选了图时）：`LOOK`，"draw this figure in the look of the attached figure ... Color the data marks (cells, bars, vectors) the way it does"，随后是这张图自己的库内分析里讲风格的 4 节（Palette、Text、Arrows、Depth and finish），前面一句 "Its own parts are named only to show where each color and line goes; draw none of them"。分析是建库时评审模型写的（`figo library analyze`）；图包在 `exemplars/analysis.md` 里存了一份，读的是这一份，所以续跑发出的文字不变。Composition 和 Visual vocabulary 讲的是那张图的版式和部件，不发。分析里没有这几节的（648 份里有 25 份标题写法不同），只发 `LOOK` 那一段。它替代下面的 4 和 5。
4. **共享风格契约**（没选图时）：`SHARED STYLE` 开头，随后是调色板、丰富度、质感、线条和文字，最后是护栏 "Take only the look ..."（`SET_GUARD`）。`preferences.md` 里有 hex 时调色板整段不发，一份请求只有一套调色板，哪个部件用哪个颜色由模型自己定。契约不写部件画成什么，那是方向提示的事。来自 `exemplars.json`；`induce_style` 拒收要求被排除外观的条目。
5. **优先级一句话**：选了图时是 `PICKED_PRECEDENCE`，只在用户有 `--style` 备注、预设或自己的 `--ref` 时才加：这些在前，选中的图在后。没选图时是 `PRECEDENCE`，仅有用户自己的风格时才加：外观冲突时，用户的参考图，其次用户的偏好和备注，其次共享风格；任何风格都不改变图有哪些模块、箭头和标签，也不改变给出的规则。

STRUCTURE 段不发给生图模型；组件和连接只留在 `figure_spec.json` 里，供后面的 SVG 重建和门槛使用。

## 2026-12-15 的改动：选中的图决定风格

选了参考图画出来的候选，颜色和形状仍和参考图差得远（`packs/paper/a-pre-training-framework-for-relational-2`：三张参考图分别是淡紫淡黄、每栏一种浅色、红配黄；三张候选却都是同一套红、青、深蓝，直角，灰底板）。原因是文字压过了图片：

| 问题 | 改法 |
| --- | --- |
| `preferences.md` 里的固定色板压过了参考图自己的颜色，三个方向都是同一套色 | 选了图时不发 `preferences.md`，改发这张图自己库内分析里讲风格的几节：每种颜色和它的用途，小面积的点缀色也在。（第一版是从像素量颜色，结果把暗红算成了黑色墨色，面积不到 2% 的点缀色也丢了，当天就换掉了。） |
| 系统提示一直要求直角和直角箭头，参考图却是圆角、弯曲的引出线 | 这两条挪到 `image_shapes.md`，只在没有图片决定风格时才加 |
| 共享风格描述 5 张图的平均（"很浅的无边框底色块"成了灰底板），还说附上的是"其中一张" | 选了图时不发共享风格，提示词改成"照附上这张图的风格画" |
| `--style` 备注排在参考图后面 | 备注在先，其次用户自己的 `--ref`，最后是选中的图 |

选"不选"时一切照旧：色板、共享风格和固定形状都在。

## 2026-11-29 的整理

`test_6` 的候选内容单薄、缩略图偏大；同一条规则在三层里各说一遍，还有两套调色板。对应的处理：

| 问题 | 处理 |
| --- | --- |
| 白底、扁平、直角箭头在系统提示、偏好、契约里各说一遍 | 固定外观只在系统提示里说一次（LOOK、ARROWS 两段）；`preferences.md` 只剩配色、用色和字体 |
| 一份请求里两套 hex；契约的画法词汇和方向提示重复、冲突（“缩略图带框”） | 用户给了配色时契约的调色板整段不发；画法词汇从契约里删除 |
| 契约带回 band tints、extruded slabs | `induce_style` 按 `EXCLUDED_LOOKS` 拒收 |
| 方向提示漏进 tint、3D block、circular arrow 和自编箭头文字 | `submit_spec` 按同一张表退回，并退回 spec 没有的 `labelled` 文字 |
| 内容单薄：新意机制被剪进 caption，部件内部空着 | `Must show` 保留解释机制；系统提示要求每个部件画出内部内容，并用一张小图解释关键机制 |
| 缩略图偏大：节点少、画布大，模型放大填空 | 系统提示新增 SIZE AND DENSITY（数据图约为模块高度一半、不单独套框、用细节填空）；方向提示写相对大小；节点少时推荐 21:9；方向提示不足 40 词/组件时退回 |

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
