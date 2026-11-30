"""Item results -> stage scores -> signals, by the rubric's ``scoring`` block.

The block's shape is shared; its values are the workflow's own::

    scoring:
      item_weight: {must: 1.0, should: 0.25}
      stage: {formula: sigma_kappa}        # sigma_kappa (default) | linear | band8_5_2 (legacy AI-DLC)
      substantive_threshold: 0.5           # an artifact write counts for order only above this quality
      signals: [order, process, "stage:*"]
      compliance: mean                     # the reward signal = mean of the signals present

``sigma_kappa``: s_k = min(cap_k, sigma_k * kappa_k), where sigma_k is the weighted pass rate of the
stage's ``structure`` items (a multiplier: headings and labels alone earn nothing), kappa_k that of
its ``content`` and ``evidence`` items, and cap_k the smallest ``cap_stage`` among its failed gate
items; a failed ``zero_stage`` gate makes the stage 0. Gate items are gates only -- they do not
also count in sigma or kappa. ``not_applicable`` and ``unavailable`` items leave both numerator
and denominator.

``log_only`` items are evaluated and reported (``log_only_rate``, ``adapter_rate``) but never scored.
Global items (``stage: global``) feed two signals: ``order`` (kind ``order``) and ``process``
(everything else global). A signal with no applicable items is left out of the mean.

``aggregate: kind_matrix`` scores by what kind of rule fails in which stage instead (see
:func:`kind_matrix`); ``total`` names its total signal and ``item_signals: true`` also reports every
scored item under its id.

``process_scale: stage_mean`` makes ``process`` the global items' pass rate times the mean stage
score. Most global items are prohibitions and write rules that a run doing nothing satisfies; scaled,
they act like the structure items -- a multiplier on the work they govern, never credit by
themselves (a frontmatter stub would otherwise keep a whole signal, 1/7 of the reward, for not
installing anything). The unscaled rate is the ``process_rate`` diagnostic.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .context import Result
from .schema import Item, Rubric

DEFAULT_SCORING = {
    "item_weight": {"must": 1.0, "should": 0.25},
    "stage": {"formula": "sigma_kappa"},
    "substantive_threshold": 0.5,
    "signals": ["order", "process", "stage:*"],
    "compliance": "mean",
}
SCORED = ("pass", "fail")


def scoring_of(rubric: Rubric) -> dict:
    s = {**DEFAULT_SCORING, **(rubric.scoring or {})}
    s["item_weight"] = {**DEFAULT_SCORING["item_weight"], **(rubric.scoring or {}).get("item_weight", {})}
    s["stage"] = {**DEFAULT_SCORING["stage"], **(rubric.scoring or {}).get("stage", {})}
    return s


def weight(item: Item, scoring: dict) -> float:
    return float(item.weight) * float(scoring["item_weight"].get(item.requirement, 1.0))


def _wmean(pairs: list[tuple[float, float]]) -> float | None:
    den = sum(w for _, w in pairs)
    return None if den <= 0 else sum(s * w for s, w in pairs) / den


@dataclass
class StageScore:
    score: float
    sigma: float | None
    kappa: float | None
    cap: float
    zeroed: bool
    n_items: int


def group_score(items: list[Item], results: dict[str, Result], scoring: dict) -> StageScore:
    """Score one group of items (a stage, or the items targeting one artifact)."""
    formula = scoring["stage"].get("formula", "sigma_kappa")
    struct, cont, cap, zeroed, n = [], [], 1.0, False, 0
    for it in items:
        r = results.get(it.id)
        if it.log_only or r is None or r.status not in SCORED:
            continue
        n += 1
        w = weight(it, scoring)
        if it.gate:
            if r.status == "fail":
                if it.gate.get("zero_stage"):
                    zeroed = True
                if it.gate.get("cap_stage") is not None:
                    cap = min(cap, float(it.gate["cap_stage"]))
            continue
        (struct if it.cls == "structure" else cont).append((r.score, w))
    sigma, kappa = _wmean(struct), _wmean(cont)
    if n == 0:
        return StageScore(0.0, None, None, cap, zeroed, 0)
    if formula == "linear":
        base = _wmean(struct + cont) or 0.0
    elif formula == "band8_5_2":
        failed = sum(1 for it in items if not it.gate and it.cls != "structure" and results.get(it.id) and results[it.id].status == "fail")
        base = 1.0 if failed == 0 else 4 / 7 if failed == 1 else 2 / 7
    else:
        base = (1.0 if sigma is None else sigma) * (1.0 if kappa is None else kappa)
    score = 0.0 if zeroed else min(cap, base)
    return StageScore(score, sigma, kappa, cap, zeroed, n)


def artifact_quality(rubric: Rubric, results: dict[str, Result]) -> dict[str, float]:
    """Artifact id -> structure x content score of the non-order items targeting it."""
    scoring = scoring_of(rubric)
    out = {}
    for aid in rubric.artifacts:
        items = [i for i in rubric.items if i.target.type == "artifact" and i.target.ref == aid and i.check.kind != "order" and i.cls != "evidence" and not i.log_only]
        out[aid] = group_score(items, results, scoring).score if items else 0.0
    return out


@dataclass
class Scores:
    signals: dict[str, float]
    compliance: float
    stages: dict[str, StageScore]
    diagnostics: dict[str, float] = field(default_factory=dict)
    total_name: str = "compliance"  # the name the total (the reward signal) is reported under
    items: dict[str, float] = field(default_factory=dict)  # item id -> score, with ``item_signals``


def _report_substance(rubric: Rubric, results: dict[str, Result]) -> dict[str, float]:
    """Artifact id -> structure x content of its items, gates aside (a failed gate is the stage's own factor)."""
    scoring = scoring_of(rubric)
    out = {}
    for aid in rubric.artifacts:
        items = [i for i in rubric.items if i.target.type == "artifact" and i.target.ref == aid and i.check.kind != "order" and i.cls != "evidence" and not i.log_only]
        s = group_score(items, results, scoring)
        out[aid] = (1.0 if s.sigma is None else s.sigma) * (1.0 if s.kappa is None else s.kappa) if s.n_items else 0.0
    return out


def kind_matrix(rubric: Rubric, results: dict[str, Result], scoring: dict) -> tuple[dict[str, float], float]:
    """Rule -> cell (category x stage) -> category -> total, every level an unweighted mean.

    A rule's score is the mean of its scored items (``Item.rule``; an item without one is its own rule);
    a cell's the mean of its rules'; a category's the mean of its cells' (each stage alike); the total
    the mean of the categories' (each category alike, however many rules it has). Stages are numbered
    in rubric order from 1; ``global`` items are stage 0.

    A stage not carried out -- its ``done_rule`` item (``scoring.matrix.done_rule``) did not pass --
    scores 0 in every cell a carried-out stage can have (the cells of its items that are not
    ``unavailable``), whatever its items measured, except the ``R`` (forbidden action) cell: a
    prohibition kept by not doing the stage earns nothing, so that cell is left out. A cell no item
    measures in a carried-out stage is left out. Stage 0 cells are never filled in.

    ``matrix.kind: rules`` makes a category the mean of its rules instead, every (rule, stage) pair
    alike, so a rule weighs the same whichever cell it sits in (one-rule cells otherwise weigh as much
    as eighteen-rule ones); a stage not carried out puts a 0 for each of its rules, ``R`` left out as
    before. The cells are still reported, as diagnostics.

    ``matrix.optional`` lists stages a run may rightly skip (a later round after a passing verification): one the
    run was not called on to carry out -- its ``done_rule`` item not applicable -- is left out instead of scoring 0;
    one it was called on to carry out and skipped scores 0, so carrying it out never scores below skipping it.

    ``matrix.gates: multiply`` makes the items carrying a ``gate`` gates only (out of the cells) and multiplies
    every cell of their stage by a factor: 0 for a failed ``zero_stage`` gate, ``cap_stage`` for a failed cap
    gate (a factor, not a ceiling, so work done in a capped stage still counts). Each stage's cell mean times
    its factor is reported as ``stage.<id>``.

    ``matrix.substance: ramp`` scales a carried-out stage's cells by how much of a real report it wrote: its
    artifact's structure x content, gates aside, over ``substantive_threshold``, capped at 1. A report of headings
    or front matter alone earns its stage next to nothing; past the threshold the form counts only as items.

    ``matrix.weighted: true`` weighs items by ``scoring.item_weight`` (``should`` below ``must``): a rule's score
    is its items' weighted mean, its weight the largest of theirs, and a cell or category the weighted mean of
    its rules.

    ``matrix.forbidden: {factor: f, rules: {<rule>: f}}`` takes the ``R`` items out of the mean: a prohibition
    kept earns nothing, one broken multiplies the total by ``f`` (``f ** (1 - score)`` for a ratio score;
    ``rules`` sets a rule's own factor). A run that does nothing then scores 0, and breaking a prohibition
    always costs, however many other items there are. ``forbidden_factor`` reports the product.
    ``matrix.forbidden: {deduct: d, rules: {<rule>: d}}`` subtracts instead: ``d x (1 - score)`` off the total
    for each (rule, stage) pair broken, the pair's score its lowest item's. Every break then costs the same,
    whatever else the run did or broke; the total can go below 0. ``forbidden_deduction`` reports the sum.

    ``matrix.kind_weights: {<category>: w}`` makes the total the weighted mean of the categories (one not named
    weighs 1; a category the run has no scored item in is left out, the rest keep their proportions). Without it
    every category weighs the same, as before.

    ``matrix.rounds: {<later round stage>: <its first round stage>}`` makes the rounds share one stage slot in the
    category means: a rule's value in the slot is its mean over the slot's stages that have it (a later round
    the run was not called on is left out, one called for and skipped is 0), so the number of rounds a run
    needed does not change any rule's weight. Cells and ``stage.<id>`` stay per stage.

    Signals: ``score`` (or ``scoring.total``), ``kind/<C>``, ``cat/<C><n>``, ``done_stages``.
    """
    number = {st.id: k for k, st in enumerate(rubric.stages, start=1)} | {"global": 0}
    matrix = scoring.get("matrix") or {}
    done_rule = matrix.get("done_rule")
    items = [i for i in rubric.items if not i.log_only and i.weight > 0]  # weight 0: recorded, not yet scored
    done = {number[i.stage] for i in items if i.rule == done_rule and results.get(i.id) and results[i.id].status == "pass"}
    gated = matrix.get("gates") == "multiply"
    forbidden = matrix.get("forbidden")
    factor: dict[int, float] = {}  # stage -> its failed gates' product (gates: multiply)
    penalty = 1.0  # broken prohibitions' product (forbidden factor)
    deduct = "deduct" in (forbidden or {})
    broken: dict[tuple[str, int], float] = {}  # (rule, stage) -> its lowest R item score (forbidden deduct)
    weighted = bool(matrix.get("weighted"))
    per_rule: dict[tuple[str, str, int], list[tuple[float, float]]] = {}  # rule -> its items' (score, weight)
    expected: set[tuple[str, str, int]] = set()  # (rule, category, stage) a carried-out stage can score
    rule_w: dict[tuple[str, str, int], float] = {}  # rule -> its weight: the largest of its items' (weighted)
    for i in items:
        r = results.get(i.id)
        n = number[i.stage]
        if r is None or r.status == "unavailable":
            continue
        if gated and i.gate:
            if r.status == "fail":
                factor[n] = factor.get(n, 1.0) * (0.0 if i.gate.get("zero_stage") else float(i.gate.get("cap_stage", 1.0)))
            continue
        if forbidden is not None and i.category == "R":
            if r.status in SCORED and deduct:
                k = (i.rule or i.id, n)
                broken[k] = min(broken.get(k, 1.0), r.score)
            elif r.status in SCORED:
                f = float((forbidden.get("rules") or {}).get(i.rule or i.id, forbidden.get("factor", 0.5)))
                penalty *= f ** (1.0 - r.score)
            continue
        key = (i.rule or i.id, i.category, n)
        w = weight(i, scoring) if weighted else 1.0
        rule_w[key] = max(rule_w.get(key, 0.0), w)
        if n > 0:
            expected.add(key)
        if r.status in SCORED:
            per_rule.setdefault(key, []).append((r.score, w))
    if matrix.get("substance") == "ramp":
        quality = _report_substance(rubric, results)
        bar = float(scoring.get("substantive_threshold", DEFAULT_SCORING["substantive_threshold"])) or 1.0
        for i in items:
            if i.rule == done_rule and i.target.type == "artifact" and number[i.stage] in done:
                n = number[i.stage]
                factor[n] = factor.get(n, 1.0) * min(1.0, quality.get(i.target.ref, 0.0) / bar)
    vals: dict[tuple[str, str, int], tuple[float, float]] = {}  # (rule, category, stage) -> (score, weight)
    for key, values in per_rule.items():
        _, cat, n = key
        if (n == 0 or n in done) and sum(w for _, w in values) > 0:
            vals[key] = (_wmean(values) * factor.get(n, 1.0), rule_w[key])
    # an optional stage the run was not called on to carry out (its done_rule item not applicable) is left out;
    # one it was called on to carry out and skipped (the item judged fail) scores 0 like any other stage
    optional = {number[sid] for sid in matrix.get("optional") or ()}
    called = {number[i.stage] for i in items if i.rule == done_rule and results.get(i.id) and results[i.id].status in SCORED}
    optional -= called
    for key in expected:
        _, cat, n = key
        if n not in done and n not in optional and cat != "R":
            vals[key] = (0.0, rule_w[key])
    rules: dict[tuple[str, int], list[tuple[float, float]]] = {}  # cell -> its rules' (score, weight)
    for (_, cat, n), v in vals.items():
        rules.setdefault((cat, n), []).append(v)
    cells = {c: _wmean(v) or 0.0 for c, v in rules.items()}
    # rounds share a slot: a rule's value there is its mean over the slot's stages (matrix.rounds)
    slot = {number[k]: number[v] for k, v in (matrix.get("rounds") or {}).items()}
    pooled: dict[tuple[str, str, int], list[tuple[float, float]]] = {}
    for (rule, cat, n), v in vals.items():
        pooled.setdefault((rule, cat, slot.get(n, n)), []).append(v)
    slotted = {key: (sum(s for s, _ in vs) / len(vs), max(w for _, w in vs)) for key, vs in pooled.items()}
    slot_cells: dict[tuple[str, int], list[tuple[float, float]]] = {}
    for (_, cat, n), v in slotted.items():
        slot_cells.setdefault((cat, n), []).append(v)
    if matrix.get("kind") == "rules":
        cats = {c: [v for (k, _), vs in slot_cells.items() if k == c for v in vs] for c in sorted({k for k, _ in slot_cells})}
    else:
        cats = {c: [(_wmean(vs) or 0.0, 1.0) for (k, _), vs in slot_cells.items() if k == c] for c in sorted({k for k, _ in slot_cells})}
    kinds = {c: _wmean(v) or 0.0 for c, v in cats.items()}
    deduction = sum(float((forbidden.get("rules") or {}).get(rule, forbidden["deduct"])) * (1.0 - v) for (rule, _), v in broken.items()) if deduct else 0.0
    kind_w = {c: float((matrix.get("kind_weights") or {}).get(c, 1.0)) for c in kinds}
    wsum = sum(kind_w.values())
    total = (sum(kinds[c] * kind_w[c] for c in kinds) / wsum if wsum > 0 else 0.0) * penalty - deduction
    signals = {f"cat/{c}{n}": v for (c, n), v in sorted(cells.items())} | {f"kind/{c}": v for c, v in kinds.items()}
    if gated or matrix.get("substance"):
        for st in rubric.stages:
            vs = [v for (_, n), v in cells.items() if n == number[st.id]]
            if vs:
                signals[f"stage.{st.id}"] = sum(vs) / len(vs)
    if forbidden is not None and deduct:
        signals["forbidden_deduction"] = deduction
    elif forbidden is not None:
        signals["forbidden_factor"] = penalty
    signals[scoring.get("total") or "score"] = total
    signals["done_stages"] = float(len(done))
    return signals, total


def score(rubric: Rubric, results: dict[str, Result], engine_errors: int = 0) -> Scores:
    scoring = scoring_of(rubric)
    if scoring.get("aggregate") == "kind_matrix":
        signals, total = kind_matrix(rubric, results, scoring)
        items = {i.id: results[i.id].score for i in rubric.items if scoring.get("item_signals") and results.get(i.id) and results[i.id].status in SCORED}
        stages = {k.removeprefix("stage."): StageScore(v, None, None, 1.0, False, 1) for k, v in signals.items() if k.startswith("stage.")}
        return Scores(signals, total, stages, _diagnostics(rubric, results, engine_errors), total_name=scoring.get("total") or "score", items=items)
    stages = {st.id: group_score(rubric.items_for(st.id), results, scoring) for st in rubric.stages}
    glob = [i for i in rubric.items_for("global") if not i.log_only]
    signals: dict[str, float] = {}
    process_rate = None
    for name in scoring["signals"]:
        if name == "stage:*":
            for sid, s in stages.items():
                if s.n_items:
                    signals[f"stage.{sid}"] = s.score
        elif name == "order":
            pairs = [(results[i.id].score, weight(i, scoring)) for i in glob if i.check.kind == "order" and results.get(i.id) and results[i.id].status in SCORED]
            v = _wmean(pairs)
            if v is not None:
                signals["order"] = v
        elif name == "process":
            pairs = [(results[i.id].score, weight(i, scoring)) for i in glob if i.check.kind != "order" and results.get(i.id) and results[i.id].status in SCORED]
            v = process_rate = _wmean(pairs)
            if v is not None:
                signals["process"] = v * _process_scale(scoring, stages)
        elif name.startswith("stage:"):
            sid = name[6:]
            if sid in stages and stages[sid].n_items:
                signals[f"stage.{sid}"] = stages[sid].score
    compliance = sum(signals.values()) / len(signals) if signals else 0.0
    diag = _diagnostics(rubric, results, engine_errors)
    if process_rate is not None:
        diag["process_rate"] = process_rate
    return Scores(signals, compliance, stages, diag)


def _diagnostics(rubric: Rubric, results: dict[str, Result], engine_errors: int) -> dict[str, float]:
    def rate(req: str | None = None, pick=None) -> float:
        its = [i for i in rubric.items if (req is None or i.requirement == req) and (pick is None or pick(i))]
        rs = [results[i.id] for i in its if results.get(i.id) and results[i.id].status in SCORED]
        return sum(r.score for r in rs) / len(rs) if rs else 0.0

    return {
        "must_rate": rate("must"),
        "should_rate": rate("should"),
        "adapter_rate": rate(pick=lambda i: i.derived_by == "adapter"),
        "log_only_rate": rate(pick=lambda i: i.log_only),
        "unavailable": float(sum(1 for r in results.values() if r.status == "unavailable")),
        "not_applicable": float(sum(1 for r in results.values() if r.status == "not_applicable")),
        "engine_errors": float(engine_errors),
        "items_scored": float(sum(1 for r in results.values() if r.status in SCORED)),
    }


def _process_scale(scoring: dict, stages: dict[str, StageScore]) -> float:
    """The factor on the ``process`` signal: 1, or the mean stage score with ``process_scale: stage_mean``
    (``schema.validate`` rejects other values at load time)."""
    if scoring.get("process_scale") != "stage_mean":
        return 1.0
    vals = [s.score for s in stages.values() if s.n_items]
    return sum(vals) / len(vals) if vals else 0.0
