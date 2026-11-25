"""``figo batch`` and ``figo eval``: bench runs and the judge's scores."""

from __future__ import annotations

import argparse
import time
from pathlib import Path
from typing import Any

from figo.cli.catalog import Action, Arg
from figo.cli.output import fields, show, table

STUDY = Arg("study", "Which study?", source="study")
HELP = {
    "batch": "bench studies: run items unattended, report, judge, stop",
    "eval": "judge one figure against a PaperBanana-Bench original",
}
ACTIONS = (
    Action("batch", "run", ("batch", "run"),
           "run PaperBanana-Bench items unattended, one fresh pi each; or "
           "reconstruct test figures as SVG (paperbanana/<id>, figurebench/<id>, "
           "or --sample N)",
           (Arg("study", "Name the study (e.g. 20261121-baseline)"),
            Arg("items", "Which test items?", source="item", many=True, required=False),
            Arg("--sample", "Reconstruct how many figures of each bench?", required=False,
                options=("5", "15")),
            # pi fills the model it runs with; the extension knows it.
            Arg("--model", "Which model draws?", source="pi-model"),
            Arg("--thinking", "Thinking level?", required=False,
                options=("low", "medium", "high")),
            Arg("--jobs", "Runs at once?", required=False, options=("1", "2", "3"))),
           level="confirm", effect="real runs: about US$4 and 20-40 minutes each; "
           "runs apart from pi until done or /figo-stop", detached=True),
    Action("batch", "report", ("batch", "report"),
           "a row per run: status, gate, refusals, time, cost, score",
           (STUDY,)),
    Action("batch", "judge", ("batch", "report"),
           "the report, after the judge scores the figures not yet scored",
           (STUDY, Arg("--judge", "", flag=True)),
           level="confirm", effect="asks the judge model 12 questions per figure "
           "(paid); results go to evaluations/<study>/", background=True),
    Action("batch", "stop", ("batch", "stop"), "stop a study's running batch",
           (Arg("study", "Which running study?", source="running-study"),),
           level="confirm", effect="no new run starts; the runs in flight stop "
           "(running the batch again goes on from there)"),
    Action("eval", "", ("eval",),
           "judge one figure against a PaperBanana-Bench original",
           (Arg("item", "Which test item?", source="item"),
            Arg("images", "Which image? (NAME=PATH, e.g. figo=packs/x/exports/figure.png)",
                many=True),
            Arg("--judge", "Which judge?", source="judge", required=False)),
           level="confirm", effect="asks the judge model 12 questions per image (paid)",
           background=True),
)  # fmt: skip


def register(commands: Any) -> None:
    evaluate = commands.add_parser(
        "eval",
        help="judge figures against a PaperBanana-Bench original with the configured judge",
    )
    evaluate.add_argument("item", help="a test-split id, e.g. test_250")
    evaluate.add_argument(
        "images", nargs="+", metavar="NAME=PATH", help="images to judge, each named"
    )
    evaluate.add_argument("--repeats", type=int, default=3, help="default 3")
    evaluate.add_argument(
        "--judge", help="model of an [[eval.judges]] table (default: the first)"
    )
    evaluate.add_argument(
        "--study", help="directory under evaluations/ (default: today's date)"
    )
    evaluate.set_defaults(handler=_eval)

    batch = commands.add_parser(
        "batch", help="run PaperBanana-Bench items unattended in pi, and report a study"
    )
    steps = batch.add_subparsers(dest="action", required=True)
    ran = steps.add_parser(
        "run",
        help="one fresh pi per item: /figo-paper <idea> --no-ask --aspect <ratio>",
    )
    ran.add_argument("study", help="folder under evaluations/, e.g. 20261121-baseline")
    ran.add_argument(
        "items",
        nargs="*",
        help="PaperBanana test ids to draw (test_12), or test figures to "
        "reconstruct as SVG (paperbanana/test_12, figurebench/2212.09561)",
    )
    ran.add_argument(
        "--sample",
        type=int,
        metavar="N",
        help="reconstruct N figures of each bench (PaperBanana spread over its "
        "topics, FigureBench at random), instead of naming items",
    )
    ran.add_argument(
        "--seed", type=int, default=0, help="the sample's seed (default 0)"
    )
    ran.add_argument(
        "--model", required=True, help="pi's model, provider/id (as in /model)"
    )
    ran.add_argument("--thinking", default="medium", help="pi's thinking level")
    ran.add_argument(
        "--jobs", type=int, default=1, help="runs at once (each its own pi)"
    )
    reported = steps.add_parser(
        "report", help="a row per run: status, gate, refusals, time, cost, score"
    )
    reported.add_argument("study")
    reported.add_argument(
        "--judge",
        nargs="?",
        const="",
        help="judge exported figures not yet judged (default judge: the first)",
    )
    reported.add_argument("--repeats", type=int, default=3, help="default 3")
    stopped = steps.add_parser("stop", help="stop a study's running batch")
    stopped.add_argument("study")
    batch.set_defaults(handler=_batch)


def _batch(args: argparse.Namespace) -> int:
    from figo.evaluation import batch
    from figo.evaluation import report as reporting
    from figo.utils.io import write_json_atomic

    study = batch.Study(args.study)
    if args.action == "run":
        from figo.utils.logging import setup_logging

        # pi starts a batch apart from itself, with no terminal: its log is the
        # study's own, beside its record.
        study.root.mkdir(parents=True, exist_ok=True)
        setup_logging(args.log_level, study.root / "run.log")
        from figo.evaluation.items import sample
        from figo.evaluation.reconstruct import is_reconstruction

        names = sample(args.sample, args.seed) if args.sample else args.items
        if not names:
            raise ValueError("name the items, or give --sample N")
        items = (
            batch.reconstruction_items(names)
            if is_reconstruction(names)
            else batch.bench_items(names)
        )
        study.start(batch.conditions(args.model, args.thinking))
        done = batch.run_study(study, items, args.model, args.thinking, args.jobs)
        outcome = {"study": str(study.root), "items": len(items), "ran": done,
                   "stopped": batch.STOP.is_set()}  # fmt: skip
        show(
            fields(outcome)
            + f"\n\n`/figo-batch report {study.name}` shows the results.",
            outcome,
        )
        return 0
    if args.action == "stop":
        pid = batch.stop(study)
        show(f"Told batch {study.name} (process {pid}) to stop.", {"pid": pid})
        return 0
    judge_model = None
    if args.judge is not None:
        from figo.evaluation.judge import Judge

        judge = Judge.from_config(args.judge or None)
        batch.judge_runs(study, judge, args.repeats)
        judge_model = judge.model
    rows = reporting.report(study, judge_model)
    totals = reporting.summary(rows)
    if judge_model is not None:
        totals["judge"] = judge_model
    write_json_atomic(study.root / batch.SUMMARY, totals)
    running = " (running)" if batch.running_pid(study) is not None else ""
    head = {k: v for k, v in totals.items() if k != "rows"}
    show(f"**{study.name}**{running}\n\n{reporting.table(rows)}\n\n{fields(head)}", totals)
    return 0


def _eval(args: argparse.Namespace) -> int:
    from figo.evaluation.judge import Judge
    from figo.evaluation.paperbanana import bench_items, compare, record
    from figo.utils.config import home_dir
    from figo.utils.io import write_json_atomic

    paths = dict(text.partition("=")[::2] for text in args.images)
    if any(not name or not path for name, path in paths.items()):
        raise ValueError("images are NAME=PATH")
    if len(paths) < len(args.images):
        raise ValueError("image names must differ")
    judge = Judge.from_config(args.judge)
    item = bench_items([args.item])[args.item]
    images = {name: Path(path).read_bytes() for name, path in paths.items()}
    results = compare(judge, item, images, repeats=args.repeats)
    study = home_dir() / "evaluations" / (args.study or time.strftime("%Y%m%d"))
    out = study / f"{args.item}.{judge.model}.json"
    sources = {name: Path(path) for name, path in paths.items()}
    write_json_atomic(out, record(judge, item, sources, results, args.repeats))
    rows = [
        {"image": name, **{k: v for k, v in c.scores.items()}}
        for name, c in results.items()
    ]
    columns = ["image", *next(iter(results.values())).scores]
    show(f"Judged by {judge.model} against {args.item} (0 = the original wins, "
         f"100 = the figure wins)\n\n{table(rows, columns)}\n\nSaved: {out}",
         {"judge": judge.model, "item": args.item, "out": str(out),
          "scores": {name: c.scores for name, c in results.items()}})  # fmt: skip
    return 0
