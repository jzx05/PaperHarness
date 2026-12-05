# 交接说明：paperdata

目标：从会议官方论文集出发，收集论文的 arXiv LaTeX 源码，解析方法节和图注，筛出方法总览图，交给人工挑选。现在只做了 ICML 2026（PMLR 卷 306，官方名单 6552 篇）。下一步是扩展到 2026 年所有 CCF-A 会议的论文。

## 先跑通

```bash
cd paperdata
python -m venv .venv && . .venv/bin/activate
pip install -e . pytest
pytest tests -q                      # 22 个离线单测，应全部通过
python -m paperdata.cli sample --limit 20 --reset
```

需要 TeX Live（pdflatex、lualatex）来编译 TikZ 图；缺 algorithm.sty 之类的宏包时装 texlive-science 或 texlive-full。

## 代码结构（每个模块一件事）

| 模块 | 作用 |
|---|---|
| roster.py | 官方论文列表。现在只有 PMLR 的解析 |
| match.py | 标题归一化后精确匹配 arXiv，作者姓氏核对；arXiv 限流时改用 OpenAlex |
| source.py | 下载 arXiv 源码包并安全解压 |
| extract.py | 解析章节、方法节、图注、图文件 |
| render.py | 每张图出一张 PNG（includegraphics 直接渲染，TikZ 从编译后的页面裁） |
| overview.py | 只按图注和图像形状判断是不是方法总览图，图注不明确一律丢弃 |
| score.py | 给审核页排序用的粗排，不是质量分 |
| gallery.py / export.py | 审核页（缩略图加勾选）和 test_meta.json 导出 |
| http.py | 统一的请求层：强制 IPv4、重试、429 退避 |
| cli.py | 各阶段命令：roster、match、fetch、extract、render、sample、manifest、gallery、select、export |

每个阶段都落盘、可续跑。样例的论文清单固定在 data/cache/samples/，重建不会换论文。data/ 不进 git。

## 已验证的数字（20 篇样例）

- 匹配：试过 81 篇，匹配上 27 篇（约三分之一）；27 篇里 26 篇靠 OpenAlex 找到，因为 arXiv API 对这个网络限流。
- 编译：20 篇里有 12 篇编译失败（缺宏包等），TikZ 图裁不出来，includegraphics 的图不受影响。
- 筛选：209 张图保留 10 张，来自 10 篇论文。

## 扩展到 2026 年全部 CCF-A

1. 会议清单：参考仓库里 research/ccf_a_tracks_2026-11.md 的 CCF-A 主题，先确定 2026 年有论文集的会议和各自的官方来源。
2. roster 做成适配器：每个来源一个解析函数，返回统一的 Entry（key、title、authors、venue、abs_url）。现在 Entry 的 venue 和 cli.py 里的 id 前缀 icml2026 是写死的，要改成按会议传入。
3. 各来源已确认的情况：ICML 2026 在 proceedings.mlr.press/v306/，可用。NeurIPS 2026 的 papers.nips.cc 还没上线，neurips.cc 有列表页，OpenReview 的 API 返回 403。AAAI、ACL、CVPR、ICCV、ECCV、ICLR、KDD、SIGIR 等都还没有查，需要逐个确认官方论文集或 OpenReview 是否已发布。
4. 匹配率是最大风险：不做模糊匹配、不做 PDF 回退，匹配不上就丢。扩到全部会议前，先在每个会议抽一二十篇看匹配率，再决定要不要放宽。
5. 请求速度：arXiv 要求间隔至少 3 秒（现在是 4 秒），几万篇要跑很多天，需要断点续跑和多会议并行；OpenAlex 可以更快但也要礼貌限速。
6. 方法总览图的筛选目前只靠图注关键词，recall 偏低。下一步可以加视觉模型判断，规则版保留作为兜底。
7. 人工筛选结果回灌用 select 命令；以后要接到 figo 的范例库，需要另写一个单向导出，figo 不 import 这里的代码。

## 已知问题

- export.py 里 category 现在多数是 unknown（score.py 的主题词表很粗）。
- 许可字段取自 arXiv 摘要页，取不到时为空。
- EPS 图不支持（需要 Ghostscript）。
- 2603.13428 的 fig03 是评测流程图，规则分不出来，需要人工判断。
- 数据只在私有范围使用，不要对外分发。
