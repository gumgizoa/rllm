"""UAT result readers and feedback for the three task formats (pro, feat, bugfix); no docker."""

import json

import pytest
from aidlc_exp import uat


def files(**kw):
    return {f: kw.get(f.replace(".", "_").replace("-", "_"), "") for f in uat.VERIFIER_FILES}


@pytest.fixture
def pro(tmp_path):
    tmp_path = tmp_path / "pro"
    tmp_path.mkdir()
    (tmp_path / "config.json").write_text(json.dumps({"fail_to_pass": json.dumps(["test_a", "test_b"]), "pass_to_pass": ["test_c"]}))
    return tmp_path


@pytest.fixture
def feat(tmp_path):
    tmp_path = tmp_path / "feat"
    tmp_path.mkdir()
    (tmp_path / "instance.json").write_text(json.dumps({"FAIL_TO_PASS": ["t.py::a"], "PASS_TO_PASS": ["t.py::b"]}))
    return tmp_path


@pytest.fixture
def bugfix(tmp_path):
    tmp_path = tmp_path / "bugfix"
    tmp_path.mkdir()
    (tmp_path / "run_tests.sh").write_text("#!/bin/bash\n")
    (tmp_path / "config.json").write_text(json.dumps({"test_files": ["x_test.go"]}))
    (tmp_path / "pass_evidence_required.ere").write_text("^[[:space:]]*--- PASS: TestNull([[:space:]/]|$)\n^[[:space:]]*--- PASS: TestOther([[:space:]/]|$)\n")
    return tmp_path


def test_task_format(pro, feat, bugfix, tmp_path_factory):
    assert uat.task_format(pro) == "pro"
    assert uat.task_format(feat) == "feat"
    assert uat.task_format(bugfix) == "bugfix"
    with pytest.raises(ValueError):
        uat.task_format(tmp_path_factory.mktemp("empty"))


def test_task_image_matches_rllm():
    assert uat.task_image("swe_bugfix/pion__dtls-759_version-3.0") == "rllm-task-swe_bugfix-pion__dtls-759_version-3.0"
    assert uat.task_image("instance_Foo__Bar-1") == "rllm-task-instance_foo__bar-1"


def test_results_pro(pro):
    out = json.dumps({"tests": [{"name": "test_a", "status": "PASSED"}, {"name": "test_c", "status": "FAILED"}]})
    r = uat.results_pro(pro, files(output_json=out, run_script_stdout_txt="test_b FAILED: AssertionError boom"))
    assert r["f2p_failed"] == ["test_b"] and r["p2p_failed"] == ["test_c"] and r["ran"]


def test_results_feat_and_sections(feat):
    meta = {"f2p_failed": ["t.py::a"], "p2p_broken_tests": [], "failures": {"t.py::a": "E   assert 1 == 2"}}
    r = uat.results_feat(feat, files(reward_json=json.dumps({"reward": 0.0, "metadata": meta})))
    assert r["f2p_failed"] == ["t.py::a"] and r["p2p_failed"] == []
    fb = uat.feedback("L2", {"passed": False, "format": "feat", **{k: r[k] for k in ("f2p_failed", "p2p_failed")}}, r)
    assert "- t.py::a" in fb and "assert 1 == 2" in fb


def test_results_bugfix_missing_pass_lines(bugfix):
    log = "=== RUN   TestNull\n--- PASS: TestNull (0.00s)\n=== RUN   TestOther\n--- FAIL: TestOther (0.00s)\nOMNIGRIL_EXIT_CODE=1\n"
    r = uat.results_bugfix(bugfix, files(run_tests_log=log, reward_json=json.dumps({"reward": 0.0, "metadata": {"reason": "tests_failed"}})))
    assert r["f2p_failed"] == ["TestOther"] and r["reason"] == "tests_failed" and r["test_files"] == ["x_test.go"]
    res = {"passed": False, "format": "bugfix", "f2p_failed": r["f2p_failed"], "p2p_failed": []}
    assert "TestOther" in uat.feedback("L1", res, r) and "x_test.go" in uat.feedback("L1", res, r)
    assert "--- FAIL: TestOther" in uat.feedback("L2", res, r) and "=== RUN   TestOther" in uat.feedback("L2", res, r)
    assert "TestNull" not in r["sections"]["TestOther"]
    assert uat.feedback("L0", res, r) == uat.HEADER + "."


@pytest.mark.parametrize(
    ("pattern", "label"),
    [
        ("^[[:space:]]*--- PASS: TestPtrToAny_Null([[:space:]/]|$)", "TestPtrToAny_Null"),
        ("PASSED[[:space:]]+([^[:space:]]*/)?test_cli\\.py::", "test_cli.py"),
        ("(^|[[:space:]/])test_tx\\.py::[^[:space:]]*[[:space:]]+PASSED", "test_tx.py"),
        ("(PASS|✓)[[:space:]].*utils\\.test\\.ts", "utils.test.ts"),
    ],
)
def test_evidence_label(pattern, label):
    assert uat.evidence_label(pattern) == label


def test_feedback_without_test_names():
    r = {"passed": False, "format": "pro", "f2p_failed": [], "p2p_failed": [], "error": "the test run did not produce results:\nbuild failed"}
    assert "build failed" in uat.feedback("L1", r, {})
    assert uat.feedback("L0", r, {}) == uat.HEADER + "."
