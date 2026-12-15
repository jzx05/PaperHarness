"""Candidates and the blueprint: the image models draw, you choose, the SVG follows.

The spec holds one image prompt per layout direction. Every configured model
draws every direction (``docs/design.md`` §10); each candidate is kept as

* ``blueprint/candidates/<name>.png``: the image;
* ``blueprint/candidates/<name>.txt``: the system and user prompts, so the
  chain from spec to picture can be read without a log;
* ``blueprint/candidates/<name>.json``: the record, the provenance (API,
  model, size, the user prompt, time, usage, error), and the OCR lines.

Screening reads each candidate's text with OCR and compares it with the
spec's labels, and lists the text lines no spec text accounts for
(``extra``: a module the image model made up, or a caption); it annotates,
it never discards. The user picks one, or writes
feedback that an image edit applies to one candidate, which adds a new
candidate (``c1-e1``, ``c1-e2``, ...) to choose from. The chosen image is
copied to ``blueprint/blueprint.png``; every candidate, the chosen one too,
stays in ``blueprint/candidates/`` so the pick can be compared with the rest.
Its text lines go to ``blueprint/ocr.json``.

Every step lands in ``pack.json`` (``blueprint``) before the next one starts,
so an interrupted run resumes without drawing again.
"""

from __future__ import annotations

import re
import shutil
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import httpx

from figo.ask import Answer, Asker, Brief, Question
from figo.figure.exemplars import (
    PICKED_PRECEDENCE,
    PRECEDENCE,
    ExemplarInput,
    exemplar_inputs,
)
from figo.figure.pack import Pack
from figo.figure.spec import FigureSpec
from figo.figure.style import StyleInputs, style_inputs
from figo.imagegen import ImageModel, ImageResult, ImageSettings, generate_image
from figo.ocr import TextBox, read_text, words
from figo.utils.clock import now
from figo.utils.io import (
    read_json,
    write_bytes_atomic,
    write_json_atomic,
    write_text_atomic,
)
from figo.utils.logging import get_logger

logger = get_logger("blueprint")

#: The fixed system prompt of every image request: what a method figure is,
#: how little text it carries, and how clean its structure must be for the SVG
#: to reproduce it. The user prompt (the spec's image prompt) says what this
#: figure shows.
SYSTEM_PROMPT_PATH = Path(__file__).resolve().parent / "guides" / "image_system.md"
#: The look a figure gets when no style comes with the request: depth, palette,
#: density. With any style (the user's images, preferences or note, a preset,
#: or a shared style) the look is the style's alone, so these lines stay out.
DEFAULT_LOOK_PATH = Path(__file__).resolve().parent / "guides" / "image_look.md"
#: The house shapes: square corners and right-angle arrows. They hold unless
#: the request carries a picture whose look the figure takes (a reference the
#: user picked or gave, or the candidate an edit starts from): the picture's
#: own corners and curves win there (docs/design.md §9).
SHAPES_PATH = Path(__file__).resolve().parent / "guides" / "image_shapes.md"


def system_prompt(*, styled: bool, shapes: bool = True) -> str:
    """The rules of every request, the house shapes unless a picture sets the
    look, then the default look unless a style speaks."""
    parts = [SYSTEM_PROMPT_PATH.read_text(encoding="utf-8").strip()]
    if shapes:
        parts.append(SHAPES_PATH.read_text(encoding="utf-8").strip())
    if not styled:
        parts.append(DEFAULT_LOOK_PATH.read_text(encoding="utf-8").strip())
    return "\n\n".join(parts)


def is_styled(style: StyleInputs, exemplar: ExemplarInput) -> bool:
    """Whether any style comes with the request, so the look is not the default."""
    return bool(style.images or style.preferences or style.note or style.preset
                or exemplar.lines)  # fmt: skip


#: Prompt of an edit; the user's words go in as they are.
EDIT_TEMPLATE = (
    "Edit this method figure as follows: {feedback}\n"
    "Keep everything else as it is: the components, labels, layout, and style."
)
#: How many times one endpoint is asked for a candidate before the next one
#: (``[[image.fallbacks]]``) takes over: an endpoint (or the local proxy)
#: drops a request now and then, but one that is out of quota (HTTP 429) or
#: down stays so for minutes, which another relay is not.
ATTEMPTS = 2
#: Two OCR lines whose boxes share more than this fraction of the smaller one
#: are reported as crowded.
CROWDED_OVERLAP = 0.15
#: Letters an OCR line needs before it can count as extra text.
MIN_EXTRA_LETTERS = 3

#: A live event channel, as the pipeline's: ``emit(type, data)``.
Emit = Callable[[str, Any], None]
#: Draws one image, with :func:`figo.imagegen.generate_image`'s signature.
Generate = Callable[..., ImageResult]


class BlueprintError(RuntimeError):
    """No candidate could be drawn, so there is nothing to choose from."""


# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------


def compose_prompt(
    direction: str,
    *,
    style: StyleInputs | None = None,
    sketch: bool = False,
    exemplar: ExemplarInput | None = None,
) -> str:
    """The user prompt of one candidate: a request to redraw the sketch if there
    is one, the spec's direction, the style (:mod:`figo.figure.style`), and what
    to borrow from the direction's exemplar (:mod:`figo.figure.exemplars`).
    The rules live in :func:`system_prompt`."""
    parts = []
    if sketch:
        parts.append(
            "Redraw the attached sketch as a clean, publication-quality method figure "
            "that keeps its layout."
        )
    parts.append(direction.strip())
    picked = exemplar is not None and bool(exemplar.images)
    if style is not None:
        # A figure the user picked from the library sets the colors: the
        # standing preferences (the palette) give way to it.
        parts += style.lines(preferences=not picked)
    parts += exemplar.lines if exemplar is not None else ()
    if exemplar is not None and exemplar.lines and style is not None:
        if picked and (own := _own_above_picked(style)):
            parts.append(PICKED_PRECEDENCE.format(own=", ".join(own)))
        elif not picked and style.own:
            parts.append(PRECEDENCE)
    return "\n\n".join(parts)


def _own_above_picked(style: StyleInputs) -> list[str]:
    """What of the user's own style outranks a figure picked from the library:
    their words for this figure, then their own reference images."""
    own = ["the user's style note"] if style.note or style.preset else []
    return own + (["the user's own reference images"] if style.images else [])


def prompt_record(system: str, prompt: str) -> str:
    """What a candidate's ``.txt`` holds: both prompts, under headings."""
    return f"=== SYSTEM PROMPT ===\n\n{system}\n\n=== USER PROMPT ===\n\n{prompt}\n"


# ---------------------------------------------------------------------------
# Screening
# ---------------------------------------------------------------------------


def screen(lines: Sequence[TextBox], spec: FigureSpec) -> dict[str, Any]:
    """Compare a candidate's text with the spec's labels.

    A label counts as ``found`` when all its words occur in the OCR text,
    ``partial`` when at least half do (often a misspelling or a missing
    line), and ``missing`` otherwise. Formulas are not compared (see
    :func:`figo.ocr.words`). ``score`` is the found share, partial
    labels counting half.

    An OCR line is ``extra`` when fewer than half its words occur in any
    spec text (labels, group titles, edge labels, the title): text the
    blueprint carries that the spec does not, which the draw session would
    have to drop.
    """
    seen: dict[str, int] = {}
    for line in lines:
        for word in words(line.text):
            seen[word] = seen.get(word, 0) + 1
    labels = [(c.id, c.label) for c in spec.components] + [
        (g.id, g.label) for g in spec.groups
    ]
    found, partial, missing = [], [], []
    for item_id, label in labels:
        wanted = words(label)
        if not wanted:
            found.append(item_id)  # a pure formula: nothing to compare
            continue
        share = sum(1 for word in wanted if word in seen) / len(wanted)
        if share == 1:
            found.append(item_id)
        elif share >= 0.5:
            partial.append(item_id)
        else:
            missing.append(item_id)
    crowded = []
    for i, first in enumerate(lines):
        crowded.extend(
            [first.text, second.text]
            for second in lines[i + 1 :]
            if first.box.overlap_ratio(second.box) > CROWDED_OVERLAP
        )
    known = {word for text in spec.texts() for word in words(text)}
    extra = []
    for line in lines:
        said = words(line.text)
        # Lines of one or two letters are OCR reading a glyph or an arrowhead.
        if sum(len(w) for w in said if not w.isdigit()) < MIN_EXTRA_LETTERS:
            continue
        if sum(1 for w in said if w in known) < len(said) / 2:
            extra.append(line.text)
    total = len(labels) or 1
    return {
        "score": round((len(found) + 0.5 * len(partial)) / total, 3),
        "labels": len(labels),
        "found": found,
        "partial": partial,
        "missing": missing,
        "crowded": crowded[:10],
        "extra": extra[:10],
        "extra_lines": len(extra),
        "text_lines": len(lines),
    }


def screening_line(candidate: dict[str, Any]) -> str:
    """One line about a candidate, for the question and the report."""
    screening = candidate.get("screening") or {}
    what = f"{candidate['name']}: {candidate['model']}"
    if candidate.get("redraw_of"):
        what += f", redraw of {candidate['redraw_of']}"
    elif candidate.get("feedback"):
        what += f", edit of {candidate['parent']}"
    else:
        what += f", direction {candidate['direction'] + 1}"
    if not screening:
        return what
    text = f"{what}; labels {len(screening['found'])}/{screening['labels']} found"
    if screening["partial"]:
        text += f", {len(screening['partial'])} misspelled or partial"
    if screening["missing"]:
        text += f", missing {', '.join(screening['missing'][:4])}"
    if screening["crowded"]:
        text += f", {len(screening['crowded'])} crowded text pair(s)"
    if screening.get("extra_lines"):
        text += f", {screening['extra_lines']} line(s) not in the spec"
    return text


# ---------------------------------------------------------------------------
# Drawing candidates
# ---------------------------------------------------------------------------


def _draw(
    pack: Pack,
    name: str,
    prompt: str,
    *,
    aspect_ratio: float,
    endpoints: Sequence[ImageModel],
    images: Sequence[tuple[str, bytes]],
    references: Sequence[tuple[str, bytes]],
    spec: FigureSpec,
    generate: Generate,
    transport: httpx.BaseTransport | None,
    extra: dict[str, Any],
    styled: bool,
    shapes: bool = True,
    events: Emit | None = None,
) -> dict[str, Any]:
    """Draw and screen one candidate, writing its three files; the record goes into ``pack.json``.

    ``endpoints`` are tried in order, :data:`ATTEMPTS` times each, until one
    draws; the record names the one that did (``model``, ``api``, and
    ``fallback``, its place among the fallbacks, ``None`` for the model's own).
    With ``events``, each failed attempt and the finished drawing are reported
    as ``candidate`` events, so a front end shows progress while requests wait;
    the failure of the last try carries ``final``.
    """
    directory = pack.candidates_dir
    directory.mkdir(parents=True, exist_ok=True)
    # The prompt is written before the request, so it is on disk even when
    # the request fails or the run is interrupted.
    system = system_prompt(styled=styled, shapes=shapes)
    write_text_atomic(directory / f"{name}.txt", prompt_record(system, prompt))
    # Every try in order: each endpoint ATTEMPTS times, the model's own first.
    tries = [
        (index, model) for index, model in enumerate(endpoints) for _ in range(ATTEMPTS)
    ]
    result, attempt = None, 0
    for attempt, (_, model) in enumerate(tries, 1):
        result = generate(
            prompt,
            system=system,
            aspect_ratio=aspect_ratio,
            model=model,
            images=images,
            references=references,
            transport=transport,
        )
        if result.png is not None:
            break
        logger.warning(
            "%s attempt %d (%s) failed: %s", name, attempt, model.base_url, result.error
        )
        if events is not None:
            failure = {"name": name, "attempt": attempt, "error": result.error}
            # The last try: the candidate stays undrawn; a front end shows it failed.
            events(
                "candidate",
                failure | ({"final": True} if attempt == len(tries) else {}),
            )
    assert result is not None
    used, model = tries[attempt - 1]
    record: dict[str, Any] = {
        "name": name,
        "model": model.model,
        "api": model.api,
        "fallback": used - 1 if used else None,
        **extra,
        "image": f"blueprint/candidates/{name}.png" if result.png else None,
        "prompt": f"blueprint/candidates/{name}.txt",
        "error": result.error if result.png is None else None,
        "attempts": attempt,
        "created_at": now(),
    }
    lines: list[TextBox] = []
    if result.png is not None:
        write_bytes_atomic(directory / f"{name}.png", result.png)
        lines = read_text(result.png)
        record["screening"] = screen(lines, spec)
        if events is not None:
            events("candidate", {"name": name, "image": record["image"]})
    write_json_atomic(
        directory / f"{name}.json",
        {
            **record,
            "provenance": result.provenance,
            "ocr": [line.to_dict() for line in lines],
        },
    )
    return record


def make_candidates(
    pack: Pack,
    spec: FigureSpec,
    settings: ImageSettings,
    *,
    generate: Generate | None = None,
    transport: httpx.BaseTransport | None = None,
    events: Emit | None = None,
) -> list[dict[str, Any]]:
    """Draw every model x direction once, in parallel, and record them in ``pack.json``.

    A candidate an earlier call drew for the same model and direction is kept,
    so a run whose relay dropped some requests draws only those again. With
    ``events``, a ``drawing`` event announces the jobs and each candidate
    reports its progress (:func:`_draw`).

    Raises:
        ValueError: If the spec has fewer image prompts than directions.
        BlueprintError: If not one candidate could be drawn.
    """
    prompts = spec.image_prompts
    if len(prompts) < settings.directions:
        raise ValueError(
            f"config.toml asks for {settings.directions} layout direction(s), but the spec "
            f"has {len(prompts)} image prompt(s)"
        )
    generate = generate or generate_image
    sketch = pack.sketch_path.is_file()
    images = _sketch(pack)
    style = style_inputs(pack)
    exemplars = exemplar_inputs(pack)
    jobs = [(m, d) for m in settings.models for d in range(settings.directions)]
    drawn_before = {
        c["name"]: c
        for c in pack.blueprint.get("candidates") or []
        if c.get("image") and (pack.root / c["image"]).is_file()
    }
    kept = {
        name: record
        for index, (model, direction) in enumerate(jobs, 1)
        if (record := drawn_before.get(name := f"c{index}"))
        and (record.get("model"), record.get("direction")) == (model.model, direction)
    }
    logger.info("drawing %d candidate(s), keeping %d", len(jobs) - len(kept), len(kept))
    if events is not None:
        models = sorted({model.model for model in settings.models})
        # Every job is named up front, so each slot is labeled before it is
        # drawn; directions count from 1 here, as the reference event's do.
        named = [
            {"name": f"c{index}", "model": model.model, "direction": direction + 1}
            for index, (model, direction) in enumerate(jobs, 1)
            if f"c{index}" not in kept
        ]
        events("drawing", {"total": len(named), "models": models, "jobs": named})
    # Requests wait on the network for minutes, so they run side by side.
    with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
        futures = {
            name: pool.submit(
                _draw,
                pack,
                f"c{index}",
                compose_prompt(
                    prompts[direction],
                    style=style,
                    sketch=sketch,
                    exemplar=exemplars.for_prompt(direction),
                ),
                aspect_ratio=spec.aspect_ratio,
                endpoints=settings.endpoints(model),
                images=images,
                references=[*style.images, *exemplars.for_prompt(direction).images],
                spec=spec,
                generate=generate,
                transport=transport,
                styled=is_styled(style, exemplars.for_prompt(direction)),
                shapes=not [*style.images, *exemplars.for_prompt(direction).images],
                extra={
                    "direction": direction,
                    "parent": None,
                    "feedback": None,
                    "style": style.source,
                    "exemplar": exemplars.for_prompt(direction).id,
                },
                events=events,
            )
            for index, (model, direction) in enumerate(jobs, 1)
            if (name := f"c{index}") not in kept
        }
        records = [
            kept[name] if name in kept else futures[name].result()
            for name in (f"c{index}" for index in range(1, len(jobs) + 1))
        ]
    pack.update(blueprint={"candidates": records, "chosen": None, "rounds": []})
    drawn = [record for record in records if record["image"]]
    if not drawn:
        errors = "; ".join(f"{r['name']}: {r['error']}" for r in records)
        raise BlueprintError(f"no candidate could be drawn ({errors})")
    return records


def _edit(
    pack: Pack,
    spec: FigureSpec,
    settings: ImageSettings,
    parent: dict[str, Any],
    feedback: str,
    **request: Any,
) -> dict[str, Any]:
    """Apply the user's feedback to one candidate with an image edit; a new candidate."""
    return _derive(
        pack,
        spec,
        settings,
        parent,
        kind="e",
        prompt=compose_prompt(EDIT_TEMPLATE.format(feedback=feedback.strip())),
        images=[_image_of(pack, parent)],
        references=(),  # the parent already has the look
        styled=True,  # so no default look comes on top of it
        shapes=False,  # nor the house shapes over the parent's own
        extra={"parent": parent["name"], "feedback": feedback.strip()},
        **request,
    )


def _redraw(
    pack: Pack,
    spec: FigureSpec,
    settings: ImageSettings,
    parent: dict[str, Any],
    **request: Any,
) -> dict[str, Any]:
    """Draw a candidate again from its own prompt and inputs; a new candidate."""
    source = _candidate(pack, parent["parent"]) if parent.get("parent") else None
    style = style_inputs(pack)
    exemplar = exemplar_inputs(pack).for_prompt(parent.get("direction") or 0)
    return _derive(
        pack,
        spec,
        settings,
        parent,
        kind="r",
        # The provenance keeps the user prompt as given, before any prefix the
        # client adds for its API.
        prompt=_candidate_file(pack, parent["name"])["provenance"]["prompt"],
        images=[_image_of(pack, source)] if source else _sketch(pack),
        # An edit already has its parent's look; a first drawing had the style
        # references and its direction's reference picture, if the user took one.
        references=() if source else [*style.images, *exemplar.images],
        styled=bool(source) or is_styled(style, exemplar),
        shapes=not (source or style.images or exemplar.images),
        extra={
            "parent": parent.get("parent"),
            "feedback": parent.get("feedback"),
            "redraw_of": parent["name"],
        },
        **request,
    )


def _derive(
    pack: Pack,
    spec: FigureSpec,
    settings: ImageSettings,
    parent: dict[str, Any],
    *,
    kind: str,
    prompt: str,
    images: list[tuple[str, bytes]],
    extra: dict[str, Any],
    generate: Generate,
    transport: httpx.BaseTransport | None,
    references: Sequence[tuple[str, bytes]],
    styled: bool,
    shapes: bool,
) -> dict[str, Any]:
    """Draw a candidate made from ``parent`` with the parent's model, and add it."""
    model = next(
        (m for m in settings.models if m.model == parent["model"]), settings.models[0]
    )
    record = _draw(
        pack,
        _next_name(pack, parent["name"], kind),
        prompt,
        aspect_ratio=spec.aspect_ratio,
        endpoints=settings.endpoints(model),
        images=images,
        references=references,
        spec=spec,
        generate=generate,
        transport=transport,
        styled=styled,
        shapes=shapes,
        extra={"direction": parent.get("direction"), **extra},
    )
    blueprint = pack.blueprint
    pack.update(
        blueprint={**blueprint, "candidates": [*blueprint["candidates"], record]}
    )
    return record


def _sketch(pack: Pack) -> list[tuple[str, bytes]]:
    """The sketch as an input image, or nothing without one."""
    if not pack.sketch_path.is_file():
        return []
    return [("sketch.png", pack.sketch_path.read_bytes())]


def _image_of(pack: Pack, candidate: dict[str, Any]) -> tuple[str, bytes]:
    return f"{candidate['name']}.png", (pack.root / candidate["image"]).read_bytes()


def _next_name(pack: Pack, base: str, kind: str) -> str:
    """``<base>-<kind><n>`` with the first free ``n``: ``c1-e1``, ``c1-e1-r2``."""
    taken = {c["name"] for c in pack.blueprint["candidates"]}
    index = 1
    while f"{base}-{kind}{index}" in taken:
        index += 1
    return f"{base}-{kind}{index}"


def _candidate(pack: Pack, name: str) -> dict[str, Any]:
    return next(c for c in pack.blueprint["candidates"] if c["name"] == name)


def _candidate_file(pack: Pack, name: str) -> dict[str, Any]:
    """A candidate's ``.json``: its record, provenance, and OCR lines."""
    return read_json(pack.candidates_dir / f"{name}.json")


# ---------------------------------------------------------------------------
# Choosing
# ---------------------------------------------------------------------------


#: Screening scores closer than this count as a tie, which the first layout
#: direction wins: it is the composition the user prefers (the inset one).
SCORE_TIE = 0.05


def _ranked(candidates: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Drawn candidates, best screening first; near ties go to the one with
    fewer lines the spec does not name, then the earlier direction, then the
    drawing order."""
    drawn = [c for c in candidates if c["image"]]
    best = max(((c.get("screening") or {}).get("score", 0) for c in drawn), default=0)

    def key(candidate: dict[str, Any]) -> tuple[bool, int, int, float]:
        screening = candidate.get("screening") or {}
        score = screening.get("score", 0)
        return (
            best - score > SCORE_TIE,
            screening.get("extra_lines", 0),
            candidate.get("direction") or 0,
            -score,
        )

    return sorted(drawn, key=key)


#: The extra option of the choice, while there is room for one: draw the
#: recommended candidate again from the same prompt and inputs.
REDRAW = "Draw the recommended one again from the same prompt"


def _question(
    options: Sequence[dict[str, Any]], round_index: int, pack: Pack
) -> Question:
    files = ", ".join(str(pack.root / c["image"]) for c in options)
    lines = [screening_line(c) for c in options]
    if len(lines) < 4:
        lines.append(REDRAW)
    return Question(
        id=f"q-blueprint-{round_index}",
        question="Which candidate becomes the blueprint? Pick one, or type feedback "
        "to edit one (e.g. 'c2: move the encoder to the left'; without a name the "
        "recommended one is edited).",
        why=f"The SVG follows the blueprint's layout and style. Images: {files}",
        options=lines,
        recommended=0,
        images=[str(pack.root / c["image"]) for c in options],
    )


def _target(
    reply: str, options: Sequence[dict[str, Any]]
) -> tuple[dict[str, Any], str]:
    """Which candidate typed feedback is about, and the feedback itself."""
    match = re.match(r"^\s*(c\d+(?:-[er]\d+)*)\s*[:,-]\s*(.+)$", reply, flags=re.DOTALL)
    if match:
        for candidate in options:
            if candidate["name"] == match.group(1):
                return candidate, match.group(2)
    return options[0], reply


def choose_blueprint(
    pack: Pack,
    spec: FigureSpec,
    settings: ImageSettings,
    asker: Asker | None,
    *,
    generate: Generate | None = None,
    transport: httpx.BaseTransport | None = None,
) -> dict[str, Any]:
    """Let the user pick the blueprint, editing candidates on request.

    Without an asker the best-screened candidate is taken and the record says
    nobody chose. The chosen image is copied to ``blueprint/blueprint.png``.
    """
    request = {"generate": generate or generate_image, "transport": transport}
    blueprint = pack.blueprint
    rounds: list[dict[str, Any]] = list(blueprint.get("rounds") or [])
    ranked = _ranked(blueprint["candidates"])
    options = ranked[:4]
    chosen, by = None, "default"
    while asker is not None and chosen is None:
        question = _question(options, len(rounds) + 1, pack)
        answer: Answer = asker.ask(question, accepted=Brief())
        entry = {"question": question.id, "options": [c["name"] for c in options]}
        if answer.option == len(options):  # the redraw option
            parent = options[0]
            rounds.append({**entry, "redraw": parent["name"]})
            pack.update(blueprint={**pack.blueprint, "rounds": rounds})
            logger.info("drawing %s again", parent["name"])
            record = _redraw(pack, spec, settings, parent, **request)
        elif answer.option is not None or answer.answer == "done":
            index = answer.option if answer.option is not None else 0
            chosen = options[index]
            by = (
                "default"
                if answer.accepted_default or answer.answer == "done"
                else "user"
            )
            rounds.append({**entry, "chose": chosen["name"]})
            break
        else:
            parent, feedback = _target(answer.answer, options)
            rounds.append({**entry, "edit": parent["name"], "feedback": feedback})
            pack.update(blueprint={**pack.blueprint, "rounds": rounds})
            logger.info("editing %s: %s", parent["name"], feedback)
            record = _edit(pack, spec, settings, parent, feedback, **request)
        if record["image"] is None:
            logger.warning("drawing failed: %s", record["error"])
            rounds[-1]["error"] = record["error"]
            continue
        # The new drawing leads, then what it was made from, then the rest.
        rest = [c for c in options if c["name"] != parent["name"]]
        options = [record, parent, *rest][:4]
        by = "user"
    if chosen is None:
        chosen = options[0]
    shutil.copyfile(pack.candidate_image(chosen["name"]), pack.blueprint_path)
    lines = _candidate_file(pack, chosen["name"]).get("ocr", [])
    write_json_atomic(
        pack.blueprint_ocr_path, {"blueprint": chosen["name"], "lines": lines}
    )
    pack.update(
        blueprint={
            **pack.blueprint,
            "rounds": rounds,
            "chosen": chosen["name"],
            "chosen_by": by,
        }
    )
    logger.info("blueprint: %s (%s)", chosen["name"], by)
    return chosen
