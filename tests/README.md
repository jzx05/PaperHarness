# 测试组织

```text
tests/
├── unit_tests/            # 离线、CPU、无浏览器、无网络、无模型
│   ├── conftest.py        # 共享 fixture（figure_toolkit 等）
│   ├── helpers.py         # 构造 SVG 片段的小工具
│   ├── paperharness/      # 镜像 paperharness/ 的模块结构
│   │   ├── canvas/
│   │   ├── planner/       # MCP 桥、SDK 选项构造（缺依赖时跳过）
│   │   ├── session/
│   │   ├── tasks/         # 任务发现、prompt 与工具一致性
│   │   └── tools/
│   └── tasks/             # 镜像 tasks/ 插件
│       ├── figure/
│       └── poster/
└── e2e_tests/             # 需要 Playwright 和浏览器，缺失时跳过
```

## 放置规则

- 核心模块的测试放在 `tests/unit_tests/paperharness/<module>/`，任务插件的测试放在 `tests/unit_tests/tasks/<task>/`。
- 端到端流程用 scripted planner 和 null 渲染器，在单元测试里离线运行。依赖浏览器测量的行为放在 `e2e_tests`。
- 单元测试可以经过本机回环（例如 HTTP MCP server），但不能访问外部服务。
- 测试可观察的行为和具体的回归。不要逐行复述实现，也不要为了通过而改弱断言。

## 运行

```bash
pytest tests/unit_tests -v
pytest tests/e2e_tests -v
```

- 端到端测试用的浏览器和正式运行一样，依次找 Edge、Chrome、Playwright 的 Chromium；要固定某一个，设置 `PAPERHARNESS_BROWSER`（例如 `chromium`）。
- `test_dsh_planner.py` 需要 `dsh` 依赖，没装时跳过。
