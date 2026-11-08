# skills

这里放交给 coding agent 直接使用的 skill（`SKILL.md` 加脚本）。目前只有从 ResearchStudio-Reel 拷来的两个：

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

- 暂无。
