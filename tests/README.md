# Test layout

```text
tests/
├── conftest.py            # one browser shared by the whole test session (renderer fixture)
├── unit_tests/            # offline: no network, no model calls; measuring uses the browser, as in real runs
│   ├── conftest.py        # isolated FIGO_HOME, make_pack, figure_toolkit, measure
│   ├── helpers.py         # builders for SVG snippets, specs, and PDFs
│   └── figo/      # mirrors the module layout of figo/
│       ├── assets/        # icons, generated assets, provenance
│       ├── canvas/        # parsing, measuring, checks, diffs
│       ├── cli/           # command groups, catalog, doctor
│       ├── edit/          # editing and reconstruction
│       ├── figure/        # spec and gate, both sessions' tool sets, the pipeline (through the CLI, with the replay planner)
│       ├── fonts/         # font set and formulas
│       ├── library/       # import, labeling, retrieval, and export of the exemplar and poster libraries
│       ├── planner/       # planner, the pi channel (BridgeAsker, PiPlanner)
│       ├── poster/        # posters
│       ├── session/
│       ├── skills/        # skill catalog and phase lists
│       ├── sources/       # PDF extraction and masking, ideas, sketches, packs
│       ├── tools/
│       ├── test_imagegen.py   # image client, through httpx's MockTransport
│       └── test_judge.py      # the judge (figo/judge.py)
└── e2e_tests/             # flows that need an external agent runtime (currently the pi extension); skipped when missing
```

## Where tests go

- Put tests in `tests/unit_tests/figo/<module>/`, mirroring the module under test.
- The whole chain (make pack → spec → drawing → delivery → gate) runs through the CLI with the replay in `fake_planner.py`, without calling a model. Scripts are written per phase; see `examples/scripts/figure_demo/script.json`.
- Image generation uses httpx's `MockTransport`, with no network. `conftest.py` points `FIGO_HOME` at a temporary directory and clears `FIGO_IMAGE_API_KEY`, so tests never touch real packs, config, or keys.
- Unit tests may go through local loopback (for example, the pi channel's pipes) but must not reach external services.
- Test observable behavior and concrete regressions. Don't restate the implementation line by line, and don't weaken assertions to make a test pass.

## Running

```bash
.venv/bin/poe test        # unit tests
.venv/bin/poe e2e         # end-to-end tests
.venv/bin/poe cov         # both, with branch coverage
.venv/bin/poe core        # check imports with every extra blocked (tests/unit_tests/figo/test_core_imports.py)
```

- Tests find a browser the same way real runs do: Edge, then Chrome, then Playwright's Chromium. To pin one, set `FIGO_BROWSER` (for example, `chromium`).
- `test_pi_extension.py` needs pi installed locally and is skipped without it.
