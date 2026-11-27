"""agentos_bugfix_s7 compliance: ``rubric.yaml`` interpreted by the common rubric engine.

The rubric is agentos_bugfix_s3's without the items about the files tasks.md names, with this workflow's review
changes (``../derive_rubric.py``); the ``agentos_bugfix_s7/*`` signals come from it (``agentos_bugfix_s7/compliance``
is the reward signal). Its plugin kinds are agentos_v2's, registered under ``agentos_bugfix_s7.*`` in ``checks.py``.

The rubric also holds seven ``log_only`` penalty items (kind ``agentos_bugfix_s7.penalty``), about the test behaviour of
implement-tasks. Their code is agentos_bugfix's (``..agentos_bugfix.reward.penalty``, ``penalty_tests``), used as it is.
They are not part of ``compliance``; :func:`post` reports them by the rule every workflow shares, with one difference
(the rubric review's I-1, 2026-11-27): ``agentos_bugfix_s7/penalty`` is the mean of the items' four groups
(``phase2_run``, ``phase2_fail``, ``phase3_run``, ``phase3_fail``), not of the seven items -- the three PHASE 3 failure
items take one value on 94-95% of the runs (what "the final code was tested" gives a run that saw no failure), so one
fact was three sevenths of the signal. No item is judged against the task's reference fix here, so
``agentos_bugfix_s7/penalty_solved`` equals ``agentos_bugfix_s7/penalty``.

:func:`post` also reports two counts that score nothing (G-4): ``valid_test_runs`` and ``unreadable_test_calls``, the
test runner calls whose output holds no result summary (a ``| head`` cut it off). A few report and penalty items do not
count such a call against the run (``ticked_passing``'s ``unread_na``, the report's ``no_run_na``); this count shows
whether runs learn to hide results that way.
"""

from pathlib import Path

from recipe.grpo.qwen3_5.workflow_rubric.evaluation import RubricEvaluation

from ...agentos_bugfix.reward import penalty


def test_calls(report) -> dict[str, float]:
    """``valid_test_runs`` and ``unreadable_test_calls`` (runner calls without a result summary) of a finished report."""
    runs = getattr(getattr(report, "facts", None), "runs", None) or []
    return {
        "valid_test_runs": float(sum(1 for r in runs if r.valid)),
        "unreadable_test_calls": float(sum(1 for r in runs if not r.valid and str(r.reason).startswith("no test summary"))),
    }


def post(report) -> dict[str, float]:
    """agentos_bugfix's penalty signals with ``penalty`` taken over the item groups, and the test-call counts."""
    out = penalty.post(report, groups=True)
    for k, v in test_calls(report).items():
        out.setdefault(k, v)
    return out


class Evaluation(RubricEvaluation):
    def __init__(self):
        super().__init__(Path(__file__).with_name("rubric.yaml"), prefix="agentos_bugfix_s7", plugins=[f"{__package__}.checks"], inputs=penalty.inputs, post=post)
