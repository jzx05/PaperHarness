# ResearchStudio-Reel 参考实现

> **只作参考实现。** PaperHarness 本身不调用这里的脚本，只借鉴其中的机制（见 [docs/design.md](../../docs/design.md) §4）。

这里是从 ResearchStudio-Reel 拷来的两个 skill（`SKILL.md` 加脚本），原本交给 coding agent 直接使用：

| skill | 作用 |
|---|---|
| `paper2assets/` | 论文 PDF → 共享素材包：全文、图注、清洗后的原图、9 节摘要、稳定的节 ID、口播稿、机构 logo、二维码 |
| `paper2poster/` | 素材包 → HTML 海报（分档填充循环）→ PDF、PNG，并经 `html2pptx/` 导出可编辑的 PPTX |

开发 PaperHarness 时用的 skill 在 `.agents/skills/`，与这里无关。

## 来源

- 上游：[microsoft/ResearchStudio](https://github.com/microsoft/ResearchStudio) 的 `ResearchStudio-Reel/skills/`，commit `063f10088af49909e1a4a7ea8d29efe19633f34e`（2026-09-22）。
- 许可：MIT，原文见 [LICENSE](LICENSE)。字体、KaTeX、MathJax 各自的许可证在 `paper2poster/assets/` 下。
- 论文：[ResearchStudio-Reel](https://arxiv.org/abs/2607.04438)。
- 未拷贝：`paper2video`（依赖外部 skill ppt-master 和 pptx2video）、`paper2blog`、`paper2reel`。

## 与上游的差异

第一次提交是原样拷贝，之后的每处修改单独提交，并记在这里。

- **脚本路径**：上游在命令里写死了 `~/.claude/skills/`，只有把 skill 装进全局 Claude 目录才能用。现在改为 `$PAPERHARNESS_SKILLS/`，共 34 处，分布在两个 `SKILL.md`、`paper2poster/references/` 下的两份说明和 `paper2poster/scripts/utils/deliverables.py` 的提示文字里。两个 `SKILL.md` 的标题下各加了一段说明。
- **位置**：M0 把整个目录从 `skills/` 挪到了 `reference/reel/`，两个 `SKILL.md` 里的路径说明随之更新，脚本没有改动。

## 用法

1. 设置脚本根目录：

   ```bash
   export PAPERHARNESS_SKILLS=/path/to/PaperHarness/reference/reel
   ```

2. 让 agent 找到 skill。不要装进全局 `~/.claude/skills`，在工作目录里建链接即可：

   ```bash
   mkdir -p work/.claude/skills
   ln -s "$PAPERHARNESS_SKILLS/paper2assets" "$PAPERHARNESS_SKILLS/paper2poster" work/.claude/skills/
   cd work && claude
   ```

   然后在会话里先调用 `/paper2assets` 处理论文 PDF，再调用 `/paper2poster`。Reel 的安装脚本对 Codex 的做法相同，链接到 `.codex/skills/`。

3. 依赖。上游只给了部分依赖清单（`paper2poster/requirements.txt`、`paper2poster/html2pptx/requirements.txt`），下面是按脚本里的 import 补全的：
   - Python 包：PyMuPDF、cairosvg、numpy、Pillow、qrcode、playwright、lxml、python-pptx、pdf2image、pyphen、fonttools；配音还需要 edge-tts。
   - Playwright 自带的 Chromium：脚本用 `p.chromium.launch()` 启动，需要先运行 `playwright install chromium`。PaperHarness 自己的渲染器依次找系统的 Edge、Chrome，最后才用 Playwright 自带的 Chromium；Reel 的脚本只用自带的 Chromium。
   - 系统工具：`pdfinfo`（poppler-utils）、`fc-cache`（fontconfig）。`html2pptx` 校验输出时还会用到 LibreOffice。

## 注意

- **`html2pptx` 会改用户目录下的字体配置。** 它会把字体装进 `~/.local/share/fonts` 并运行 `fc-cache`。`auto_correct_loop.py --reference-pdf` 还会写入 `~/.config/fontconfig/conf.d/00-html2pptx-runtime.conf`，强制把一些字体族映射成别的字体。这个文件靠进程正常退出时的清理钩子删除，进程被杀掉就会留下，影响整台机器的字体匹配。建议放在单独的用户或容器里运行。
- `paper2assets` 的 logo 抓取（Wikimedia Commons、Wikidata）和 arXiv 原图下载需要联网。
- **不要用 `generate_audio.py --provider azure`。** 它写死了上游作者自己的 Azure 地址（`paper2poster/scripts/generate_audio.py:90`），你的 `AZURE_API_KEY` 和要转语音的文本会被发到别人的资源上。默认的 Edge TTS 不需要 key。
- `html2pptx` 的视觉校验默认开启：只要设置了 Anthropic 的 key，就会把渲染图发给付费的视觉模型。另外，`paper2poster/references/fit_logos.py` 以 `--no-sandbox` 启动 Chromium。
