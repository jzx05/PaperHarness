# 测试组织

```text
tests/
├── conftest.py            # 整个测试会话共用一个浏览器（renderer fixture）
├── unit_tests/            # 离线：不联网、不调模型；测量用浏览器，和正式运行一样
│   ├── conftest.py        # 隔离的 FIGO_HOME、make_pack、figure_toolkit、measure
│   ├── helpers.py         # SVG 片段、规格、PDF 的构造工具
│   └── figo/      # 镜像 figo/ 的模块结构
│       ├── assets/        # 图标、生成素材、出处
│       ├── canvas/        # 解析、测量、检查、diff
│       ├── cli/           # 命令组、catalog、doctor
│       ├── edit/          # 改图和还原
│       ├── figure/        # 规格和门槛、两个会话的工具集、流水线（经命令行，用回放 planner）
│       ├── fonts/         # 字体集和公式
│       ├── library/       # 范例库和海报库的导入、标注、检索、导出
│       ├── planner/       # planner、pi 通道（BridgeAsker、PiPlanner）
│       ├── poster/        # 海报
│       ├── session/
│       ├── skills/        # 技能目录和阶段列表
│       ├── sources/       # PDF 抽取和遮挡、idea、草图、素材包
│       ├── tools/
│       ├── test_imagegen.py   # 生图客户端，走 httpx 的 MockTransport
│       └── test_judge.py      # 裁判（figo/judge.py）
└── e2e_tests/             # 需要外部 agent 运行时的流程（现在是 pi 扩展），缺依赖时跳过
```

## 放置规则

- 测试放在 `tests/unit_tests/figo/<module>/`，镜像被测模块的位置。
- 整条链路（建素材包 → 规格 → 绘图 → 交付 → 判定）用 `fake_planner.py` 的回放经命令行跑，不调模型。脚本按阶段写，见 `examples/scripts/figure_demo/script.json`。
- 生图用 httpx 的 `MockTransport`，不联网。`conftest.py` 会把 `FIGO_HOME` 指到临时目录，并清掉 `FIGO_IMAGE_API_KEY`，测试碰不到真实的素材包、配置和 key。
- 单元测试可以经过本机回环（例如 pi 通道的管道），但不能访问外部服务。
- 测试可观察的行为和具体的回归。不要逐行复述实现，也不要为了通过而改弱断言。

## 运行

```bash
.venv/bin/poe test        # 单元测试
.venv/bin/poe e2e         # 端到端测试
.venv/bin/poe cov         # 两者一起跑，带分支覆盖率
.venv/bin/poe core        # 屏蔽全部 extra 后检查导入（tests/unit_tests/figo/test_core_imports.py）
```

- 测试用的浏览器和正式运行一样，依次找 Edge、Chrome、Playwright 的 Chromium；要固定某一个，设置 `FIGO_BROWSER`（例如 `chromium`）。
- `test_pi_extension.py` 需要本机装有 pi，没装时跳过。
