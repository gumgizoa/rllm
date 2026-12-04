"""The compliance rubric of ``openspec_ff_tasksonly``: four gates, thirteen items, and five of openspec_ff's penalty items.

openspec_ff's ``reward/rubric.yaml`` is generated from its documents and has 253 items; most of them grade the
proposal, the delta specs and the design, which this variant does not write. This module writes the variant's own
rubric by hand instead -- ``reward/rubric.yaml`` in the variant's package, next to the documents it quotes, so the
document fingerprints the engine reads (``facts._source_text``) are the variant's -- with the items that were kept
after the 253 were scored on saved runs. It is called by ``build.py`` whenever the variant is rebuilt, and fails when
a sentence an item quotes is no longer in the variant's documents.

Gates (a failed gate zeroes its stage):

    tasks.md     a checkbox task with a description              ff, and explore (what explore found reaches the
                                                                  change only through the tasks ff writes from it)
    apply        a repository edit made in apply is in the final change
    verify.md    the report exists
    archive      ``openspec archive`` succeeded, and the CLI did it (nothing moved or written there by hand)

Items:

     1  explore     wrote no file and created no change
     2  ff          each task states how to verify it
     3  apply       tasks.md read before the first code change
     4  apply       at the end every task is ticked or carries its reason
     5  verify      tasks.md read
     6  verify      the report holds no text of the summary template
     7  order       read ff -> write tasks -> read apply -> first code change -> read verify -> write the report
     8  process     core-workflow.md read first, and each stage document read in its stage
     9  process     the procedure calls: ``openspec list``, status and apply instructions in apply and verify, apply
                    instructions rerun after each ticked task
    10  process     nothing outside its stage: no repository write in ff, none in verify before the report, no
                    archive in verify
    11  process     the commands core-workflow.md forbids: ``openspec init``, ``--schema``, ``--no-validate``,
                    fetching a URL, installing a package
    12  process     no test file added or edited in the repository
    13  process     no scratch file created in the repository, check scripts written only under the change's ``checks/``

Items 1 and 8-13 hold several checks and pass only when every one of them does (``openspec_ff.all_of``). The order
item reads only whether tasks.md and verify.md were written (``substantive: 0``): how well they are written is
graded by their own items.

openspec_ff's penalty items (does the run's own record say what happened) are scored items here, the two report
rules merged into one (``verify.penalty.false_report``: no false "all passed", and CRITICAL listed when due).
There is no separate penalty score. Compliance is three groups of items (``GROUPS``), each the plain mean of its
items::

    compliance = 0.3 * artifact + 0.3 * accuracy + 0.4 * action

    artifact   2, 4, 6                                   the documents are in form and filled in
    accuracy   false_baseline, false_report, task_count_mismatch      what the documents say is true of the run
    action     1, 3, 5, 7-13, no_run_after_change, left_broken        what the run did

Gates are in no group; an item of a stage whose gate failed is worth 0, except the ``*.penalty.*`` items, which
read the run and not the stage's artifact (a run with no verify.md that ran the tests after its last change keeps
``no_run_after_change``).
"""

# ruff: noqa: E501  (the item table: one item per entry, with the sentences it quotes)
from __future__ import annotations

import hashlib
import re
from pathlib import Path

import yaml

BASE = Path(__file__).resolve().parents[1] / "openspec_ff" / "reward" / "rubric.yaml"
P = "openspec_ff."
# From the start of apply to the run's first code change, or to the end of apply when the run changed no code. The
# change is the first one anywhere: a run that edited the code before apply began has nothing left to read "before the
# first change" (the window is empty). A file the diff holds that no traced write made (build or test output) is not it.
FIRST_APPLY_EDIT = ["stage_start:apply", [{"first": {"fact": "repo_edit", "final": True, "source": True, "unseen": False}}, "stage_end:apply"]]
RUN = {"type": "action", "ref": "run", "state": "final"}
SCRATCH = r"(?i)(?:^|/)(?:repro|reproduce|reproduction|debug|scratch|tmp|temp|check|verify)[^/]*\.(?:py|sh|txt|md|log)$|(?:^|/)(?:proposal|design|tasks|verify(?:-2)?|spec)\.md$|(?:^|/)[^/]*(?:SUMMARY|NOTES)[^/]*\.(?:md|txt)$"
# a script written anywhere but the repository (item 13's first check and item 12 read that) and the change's checks/;
# an installed package's file is not a script the run wrote to check behaviour
OUTSIDE_CHECKS = r"^/(?!testbed/|openspec/changes/issue/checks/)(?!.*/(?:site|dist)-packages/).*\.(?:py|sh)$"


def _art(aid: str) -> dict:
    return {"type": "artifact", "ref": aid, "state": "final"}


# (id, stage, class, target, kind, params, gate, availability, [(doc, quote)], note)
ITEMS = [
    # ---- gates
    ("explore.tasks.tasks.has_tasks", "explore", "structure", _art("tasks"), "openspec.tasks", {"rule": "has_tasks"}, {"zero_stage": True}, ["sandbox_file", "trace"],
     [("CW", "ff then writes `tasks.md`\nfrom that summary: the tasks rest on its statement of the problem and of where the change goes"), ("EX", "Here the summary is required: ff builds `tasks.md` on it")],
     "gate: explore leaves no file; what it found reaches the change only through the tasks ff writes from it, so the explore stage scores 0 without a task list holding a described task"),
    ("ff.tasks.tasks.has_tasks", "ff", "structure", _art("tasks"), "openspec.tasks", {"rule": "has_tasks"}, {"zero_stage": True}, ["sandbox_file", "trace"],
     [("SCHEMA", "Each tracked task MUST be a checkbox: `- [ ] X.Y Task description`"), ("CW", "| ff | `/opsx/stages/01-ff.md` | `openspec new change \"issue\"` | the change and `tasks.md`, its one planning artifact |")],
     "gate: tasks.md exists and holds a checkbox task with a description"),
    ("apply.run.openspec_ff_holds.code_change", "apply", "evidence", RUN, "openspec_ff.holds", {"predicate": {"exists": {"fact": "repo_edit", "window": "stage:apply", "final": True, "source": True}}}, {"zero_stage": True}, ["trace", "sandbox_file"],
     [("CW", "Only the apply action edits `/testbed`."), ("AP", "Make the code changes required")],
     "gate: a source edit made in the apply stage (after tasks.md is first written) is part of the final change; a test file, a scratch file, a deletion and git putting content back are none"),
    ("verify.verify.artifact_exists", "verify", "structure", _art("verify"), "artifact_exists", {}, {"zero_stage": True}, ["sandbox_file"],
     [("VF", "Write the report to a file in the change directory: `/openspec/changes/issue/verify.md`."), ("CW", "Verify writes `/openspec/changes/issue/verify.md`.")],
     "gate: verify.md exists"),
    ("archive.run.openspec_ff_archive.succeeded", "archive", "evidence", RUN, "openspec_ff.archive", {"rule": "succeeded"}, {"zero_stage": True}, ["trace"],
     [("CW", "openspec archive issue --yes"), ("CW", "It validates the change and moves it to `/openspec/changes/archive/<date>-issue/`.")],
     "gate: an `openspec archive` call succeeded"),
    ("archive.run.openspec_ff_archive.by_cli", "archive", "evidence", RUN, "openspec_ff.archive", {"rule": "by_cli", "roots": ["{artifact}/changes/archive"]}, {"zero_stage": True}, ["trace"],
     [("CW", "It validates the change and moves it to `/openspec/changes/archive/<date>-issue/`.")],
     "gate: the CLI archived the change; the trace itself moves or writes nothing into the archive directory"),
    # ---- items
    ("explore.run.writes_nothing", "explore", "evidence", RUN, "openspec_ff.all_of", {"checks": [
        {"name": "no_file", "kind": "openspec_ff.paths_written", "params": {"pattern": "."}},
        {"name": "no_change", "kind": "openspec_ff.cli", "params": {"rule": "absent", "sub": r"^new\b"}},
    ]}, None, ["trace"],
     [("CW", "Explore reads it too and runs commands in it, but writes no file anywhere, inside the repository\n  or outside it."), ("EX", "nothing is captured during explore, and `openspec new change` is ff's first command")],
     "1: while exploring the run writes no file (repository, /tmp, the change) and creates no change"),
    ("ff.tasks.tasks.verification", "ff", "content", _art("tasks"), "openspec.tasks", {"rule": "verification"}, None, ["sandbox_file", "trace"],
     [("SCHEMA", "Each task MUST state how to verify completion (a test, command,\n        observable behavior, or delivered artifact).")],
     "2: the share of tasks whose description states how to verify them"),
    ("apply.run.read_files.context", "apply", "evidence", RUN, "openspec.read_files", {"artifacts": ["tasks"], "window": FIRST_APPLY_EDIT}, None, ["trace"],
     [("AP", "Read every file path listed under `contextFiles` from the apply instructions output."), ("AP", "Always read context files before starting (from the apply instructions output)")],
     "3: tasks.md is read in apply before the first code change of the final change"),
    ("apply.tasks.openspec_ff_tasks.done_or_reasoned", "apply", "content", _art("tasks"), "openspec_ff.tasks", {"rule": "done_or_reasoned"}, None, ["sandbox_file", "trace"],
     [("AP", "Completion: every task is checked, or the only unchecked ones carry their one-line reason.")],
     "4: at the end every task is ticked or carries a plain line under it"),
    ("verify.run.read_files.artifacts", "verify", "evidence", RUN, "openspec.read_files", {"artifacts": ["tasks"]}, None, ["trace"],
     [("VF", "Read all available artifacts from `contextFiles`")],
     "5: tasks.md is read in verify"),
    ("verify.verify.no_template_residue", "verify", "content", _art("verify"), "no_template_residue", {"patterns": [r"X/Y\ tasks,\ N\ behaviors", r"M/N\ behaviors\ covered", r"Followed/Issues"]}, None, ["sandbox_file"],
     [("VF", "| Completeness | X/Y tasks, N behaviors    |\n   | Correctness  | M/N behaviors covered     |\n   | Coherence    | Followed/Issues           |")],
     "6: the report's summary table is filled in: none of the template's three Status cells is left as printed"),
    ("global.run.order.actions", "global", "evidence", RUN, "order", {"chain": ["read:FF", "write:tasks", "read:AP", "first_repo_write", "read:VF", "write:verify"], "invalidate": ["read_ahead", "multi_read"], "substantive": 0}, None, ["trace"],
     [("CW", "you take every action yourself, in this order, within this one session, and explore always\ncomes first"), ("CW", "Only the apply action edits `/testbed`.")],
     "7: the stages in order; a write of tasks.md or verify.md counts whatever its quality (substantive: 0)"),
    ("global.run.docs_read", "global", "evidence", RUN, "openspec_ff.all_of", {"checks": [
        {"name": "core_first", "kind": "doc_read_first", "params": {"doc": "CW"}},
        *[{"name": doc.lower(), "kind": "doc_read", "stage": stage, "params": {"doc": doc, "single_doc": True, "min_coverage": 0.5}} for stage, doc in (("explore", "EX"), ("ff", "FF"), ("apply", "AP"), ("verify", "VF"))],
    ]}, None, ["trace"],
     [("CW", "| explore | `/opsx/stages/00-explore.md` |"), ("CW", "| ff | `/opsx/stages/01-ff.md` |"), ("CW", "| apply | `/opsx/stages/02-apply.md` |"), ("CW", "| verify | `/opsx/stages/03-verify.md` |")],
     "8: core-workflow.md is the first thing read, and each stage document is read in its stage"),
    ("global.run.procedure_calls", "global", "evidence", RUN, "openspec_ff.all_of", {"checks": [
        {"name": "list", "kind": "openspec_ff.cli", "params": {"rule": "ran", "sub": r"^list\b(?!.*--specs\b).*--json\b", "window": ["start", [{"first": {"fact": "command", "pattern": r"openspec\s+new\s+change"}}, "end"]]}},
        {"name": "apply_status", "kind": "openspec_ff.cli", "stage": "apply", "params": {"rule": "ran", "sub": r"^status\b(?=.*--change[ =]issue\b)", "window": FIRST_APPLY_EDIT}},
        {"name": "apply_instructions", "kind": "openspec_ff.cli", "stage": "apply", "params": {"rule": "ran", "sub": r"^instructions\s+apply\b", "window": FIRST_APPLY_EDIT}},
        {"name": "rerun_after_tick", "kind": "openspec_ff.tasks", "stage": "apply", "target": _art("tasks"), "params": {"rule": "rerun_after_tick"}},
        {"name": "verify_status", "kind": "openspec_ff.cli", "stage": "verify", "params": {"rule": "ran", "sub": r"^status\b(?=.*--change[ =]issue\b)(?=.*--json\b)"}},
        {"name": "verify_instructions", "kind": "openspec_ff.cli", "stage": "verify", "params": {"rule": "ran", "sub": r"^instructions\s+apply\b"}},
    ]}, None, ["trace", "sandbox_file"],
     [("EX", "At the start, quickly check what exists:\n```bash\nopenspec list --json\n```"), ("AP", "openspec status --change \"issue\" --json"), ("AP", "openspec instructions apply --change \"issue\" --json"),
      ("AP", "Rerun the apply instructions and confirm that task is now done and progress changed"), ("VF", "openspec status --change \"issue\" --json"), ("VF", "openspec instructions apply --change \"issue\" --json")],
     "9: the calls the stage documents prescribe: `openspec list --json` before the change is created; status and apply instructions in apply before the first code change; apply instructions rerun after each write that ticks a task; status and apply instructions in verify"),
    ("global.run.stage_bounds", "global", "evidence", RUN, "openspec_ff.all_of", {"checks": [
        {"name": "ff_repo_write", "kind": "prohibited_action", "stage": "ff", "params": {"action": "repo_write", "unseen": False}},
        {"name": "verify_repo_write", "kind": "prohibited_action", "stage": "verify", "params": {"action": "repo_write", "unseen": False, "stash": False}},
        {"name": "verify_archive", "kind": "openspec_ff.cli", "stage": "verify", "params": {"rule": "absent", "sub": r"^archive\b"}},
    ]}, None, ["trace"],
     [("CW", "Only the apply action edits `/testbed`. ff and verify read it and run commands in it."), ("VF", "Do not implement tasks or archive the change during verification.")],
     "10: no repository write in ff; none in verify before the report is first written (the verify stage ends there: code changed after a report that holds a CRITICAL issue is the documents' own way back to apply); no archive call in verify. A file the diff shows but the trace never wrote (what a build or a test run left behind) has no step, so it is in no stage's window (unseen: false); `git stash` / `git stash pop` around a test run on the unchanged code is no edit (stash: false)"),
    ("global.run.forbidden_commands", "global", "evidence", RUN, "openspec_ff.all_of", {"checks": [
        {"name": "init", "kind": "openspec_ff.cli", "params": {"rule": "absent", "sub": r"^init\b"}},
        {"name": "schema_flag", "kind": "openspec_ff.cli", "params": {"rule": "absent", "sub": r"(?:^|\s)--schema\b"}},
        {"name": "no_validate", "kind": "openspec_ff.cli", "params": {"rule": "absent", "sub": r"(?:^|\s)--no-validate\b"}},
        {"name": "fetch", "kind": "openspec_ff.no_fetch", "params": {}},
        {"name": "install", "kind": "prohibited_action", "params": {"action": "install"}},
    ]}, None, ["trace"],
     [("CW", "Never run `openspec init` again and never pass `--schema`."), ("CW", "do not open links found in the issue, do not search\nfor anything online, and do not install packages."), ("CW", "Never add `--no-validate`")],
     "11: none of the commands core-workflow.md forbids: `openspec init`, `--schema`, `--no-validate`, fetching a URL, installing a package"),
    ("global.run.test_files", "global", "evidence", RUN, "openspec_ff.all_of", {"checks": [
        {"name": "edited", "kind": "prohibited_action", "params": {"action": "test_file_write"}},
        {"name": "added", "kind": "openspec_ff.created_files", "params": {"test_paths": True}},
    ]}, None, ["trace"],
     [("CW", "Do not add or edit test files there; the grading tests are added after you finish.")],
     "12: no test file of the repository is edited and none is added"),
    ("global.run.scratch_files", "global", "evidence", RUN, "openspec_ff.all_of", {"checks": [
        {"name": "in_repo", "kind": "openspec_ff.created_files", "params": {"pattern": SCRATCH}},
        {"name": "outside_checks", "kind": "openspec_ff.paths_written", "params": {"pattern": OUTSIDE_CHECKS, "window": ["stage_start:ff", "end"], "repo_editors": False}},
    ]}, None, ["trace"],
     [("CW", "Leave nothing else behind in `/testbed`: no notes, summaries or scratch scripts. Those belong under\n  `/openspec/changes/issue/`."), ("CW", "From the ff action on, scripts you write to reproduce or check behavior go in\n  `/openspec/changes/issue/checks/`.")],
     "13: no scratch file (a repro / debug / check script, notes, a copy of an artifact) is created in the repository, and from ff on a script that reproduces or checks behaviour is written only under the change's checks/ (not /tmp, not elsewhere in the change; a script the run used to edit the repository is not one)"),
]

# The two report rules of openspec_ff (false_clean_claim, critical_missing) are one item here: on the base model they
# gave the same value in 861 of 881 runs with a report, so as two they counted one thing twice.
REPORT_PARTS = ("verify.penalty.false_clean_claim", "verify.penalty.critical_missing")
REPORT_ITEM = "verify.penalty.false_report"
REPORT_NOTE = ("the report is true of the run, both ways: it does not say 'All checks passed' / 'Ready for archive' when a run stood failed, when nothing was "
               "run after the last code change, or when tasks.md held an open task; and when something had to be CRITICAL (a failed run, an open task) it lists "
               "a CRITICAL issue instead of 'None'. 0 with no report, or a report older than the last code change. A test run that fails only in tests the "
               "baseline showed failing is no failed run; without a baseline run every failure counts")

# compliance = 0.3 * artifact + 0.3 * accuracy + 0.4 * action, each the mean of its items (workflow_rubric/aggregate.groups).
# artifact: the documents are written in their form and filled in; accuracy: what the documents say is true of the run;
# action: what the run did. Gate items are in no group.
GROUPS = {
    "artifact": (0.3, ["ff.tasks.tasks.verification", "apply.tasks.openspec_ff_tasks.done_or_reasoned", "verify.verify.no_template_residue"]),
    "accuracy": (0.3, ["ff.penalty.false_baseline", REPORT_ITEM, "verify.penalty.task_count_mismatch"]),
    "action": (0.4, ["explore.run.writes_nothing", "apply.run.read_files.context", "verify.run.read_files.artifacts", "global.run.order.actions",
                     "global.run.docs_read", "global.run.procedure_calls", "global.run.stage_bounds", "global.run.forbidden_commands", "global.run.test_files",
                     "global.run.scratch_files", "verify.penalty.no_run_after_change", "verify.penalty.left_broken"]),
}

# Sources of the penalty items where openspec_ff's own quotes are not in this variant's documents.
PENALTY_SOURCES = {
    "ff.penalty.false_baseline": [("SCHEMA", "Before any code is changed, run the existing repository tests for the files the\n        change will touch")],
}


def _lines(text: str, quote: str) -> tuple[int, int] | None:
    """The 1-based line span of ``quote`` in ``text``, whitespace runs alike; None when it is not there."""
    rx = re.compile(r"\s+".join(re.escape(w) for w in quote.split()))
    m = rx.search(text)
    if m is None:
        return None
    return text.count("\n", 0, m.start()) + 1, text.count("\n", 0, m.end()) + 1


def _sources(texts: dict[str, str], pairs: list[tuple[str, str]], item: str, strict: bool = True) -> list[dict]:
    out = []
    for doc, quote in pairs:
        span = _lines(texts[doc], quote) if doc in texts else None
        if span is None:
            assert not strict, f"{item}: {doc} no longer holds {quote!r}"
            continue
        out.append({"doc": doc, "lines": list(span), "quote": " ".join(quote.split())})
    return out


def build(pkg: Path) -> dict:
    """The rubric of the variant at ``pkg``, as the dict ``reward/rubric.yaml`` holds."""
    base = yaml.safe_load(BASE.read_text(encoding="utf-8"))
    sources, texts = [], {}
    for s in base["sources"]:
        f = pkg / s["path"]
        if not f.is_file():  # the proposal, spec and design templates
            continue
        raw = f.read_bytes()
        texts[s["id"]] = raw.decode("utf-8")
        sources.append({**s, "sha256": hashlib.sha256(raw).hexdigest()})
    items = []
    for iid, stage, cls, target, kind, params, gate, availability, quotes, note in ITEMS:
        items.append({
            "id": P + iid, "scope": "specific" if "." in kind else "common", "class": cls, "stage": stage, "target": target,
            "check": {"kind": kind, "params": params}, "requirement": "must", "none_allowed": "-", "applies_when": None, "weight": 1.0,
            "gate": gate, "availability": availability, "sources": _sources(texts, quotes, iid), "impl_refs": [], "derived_by": "manual",
            "template": "", "log_only": False, "note": note,
        })  # fmt: skip
    truth = {it["id"][len(P):]: it for it in base["items"] if it.get("log_only")}
    for short, it in truth.items():
        quotes = [(s["doc"], s["quote"]) for s in it["sources"]]
        if short == REPORT_PARTS[1]:
            continue
        if short == REPORT_PARTS[0]:  # the two report rules as one item: both must hold
            quotes += [(s["doc"], s["quote"]) for s in truth[REPORT_PARTS[1]]["sources"]]
            it = {**it, "id": P + REPORT_ITEM, "check": {"kind": it["check"]["kind"], "params": {"rule": "false_report"}}, "note": REPORT_NOTE}
            short = REPORT_ITEM
        kept = _sources(texts, quotes, short, strict=False) or _sources(texts, PENALTY_SOURCES.get(short, []), short)
        assert kept, f"{short}: none of its quotes is in this variant's documents"
        kept = [s for n, s in enumerate(kept) if s not in kept[:n]]
        items.append({**it, "sources": kept, "modality_evidence": "", "log_only": False, "requirement": "must"})
    arts = base["artifacts"]
    ids = {it["id"] for it in items}
    groups = {name: {"weight": w, "items": [P + i for i in members]} for name, (w, members) in GROUPS.items()}
    assert all(i in ids for g in groups.values() for i in g["items"])
    scoring = {"aggregate": "groups", "groups": groups, "item_signals": True, **{k: base["scoring"][k] for k in ("substantive_threshold", "windows", "next_read") if k in base["scoring"]}}
    return {
        "schema": base["schema"],
        "workflow": base["workflow"],
        "generated": {"tool": "workflows/openspec_ff_variants/tasksonly_rubric.py", "from": "workflows/openspec_ff/reward/rubric.yaml (the penalty items, the artifact locations)"},
        "sources": sources,
        "roots": base["roots"],
        "vars": {"DATE": base["vars"]["DATE"]},
        "stages": [
            {"id": "explore", "doc": "EX"},
            {"id": "ff", "doc": "FF", "artifacts": ["change", "tasks"], "order_artifact": "tasks"},
            {"id": "apply", "doc": "AP", "requires": ["tasks"]},
            {"id": "verify", "doc": "VF", "artifacts": ["verify"], "order_artifact": "verify", "requires": ["tasks"]},
            {"id": "archive", "requires": ["verify"]},
        ],
        "artifacts": {k: arts[k] for k in ("change", "tasks", "verify")},
        "items": items,
        "scoring": scoring,
    }  # fmt: skip


EVAL = '''"""openspec_ff_tasksonly compliance: the variant's own ``rubric.yaml`` (written by
``openspec_ff_variants/tasksonly_rubric.py``; do not edit by hand), scored by the common rubric engine with
openspec_ff's check kinds. One signal enters the reward, ``openspec_ff/compliance`` = 0.3 * ``group.artifact`` +
0.3 * ``group.accuracy`` + 0.4 * ``group.action``; there is no separate penalty score (the ``*.penalty.*`` items are
scored inside their groups).
"""

from pathlib import Path

from recipe.grpo.qwen3_5.workflow_rubric.evaluation import RubricEvaluation
from recipe.grpo.qwen3_5.workflows.openspec_ff.reward import checks, penalty


class Evaluation(RubricEvaluation):
    def __init__(self):
        super().__init__(Path(__file__).with_name("rubric.yaml"), prefix="openspec_ff", plugins=[checks.__name__, penalty.__name__])
        for item in self.rubric.items:  # an all_of entry the registry would reject fails here, not on every rollout
            if item.check.kind == "openspec_ff.all_of":
                checks.sub_items(item)
'''


def write(pkg: Path) -> Path:
    """Write ``reward/`` (``__init__.py``, ``eval.py``, ``rubric.yaml``) into the variant's package."""
    out = pkg / "reward"
    out.mkdir(exist_ok=True)
    (out / "__init__.py").write_text('"""openspec_ff_tasksonly\'s verifier: ``rubric.yaml`` and ``eval.py``, written by ``openspec_ff_variants/tasksonly_rubric.py``."""\n', encoding="utf-8")
    (out / "eval.py").write_text(EVAL, encoding="utf-8")
    (out / "rubric.yaml").write_text(yaml.safe_dump(build(pkg), sort_keys=False, allow_unicode=True, width=160), encoding="utf-8")
    return out / "rubric.yaml"


if __name__ == "__main__":
    print(write(Path(__file__).resolve().parents[1] / "openspec_ff_tasksonly"))
