"""Docker exec stream errors are retried, and a malformed review item is the simulator's tool error."""

import subprocess

import pytest
from aidlc_exp import harness
from aidlc_exp.simulator import ToolError, _review_items


class FlakySandbox:
    """Runs commands in a local shell; raises docker-py's demux error on chosen calls, after running them."""

    def __init__(self, fail_calls=()):
        self.calls = 0
        self.fail_calls = set(fail_calls)

    def exec(self, cmd, timeout=None, user=None):
        self.calls += 1
        out = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, check=True).stdout
        if self.calls in self.fail_calls:
            raise ValueError("100 is not a valid stream")
        return out


def orch(sb):
    o = harness.Orchestrator.__new__(harness.Orchestrator)
    o.sb = sb
    return o


def test_sh_retries_stream_error(monkeypatch):
    monkeypatch.setattr(harness.time, "sleep", lambda s: None)
    o = orch(FlakySandbox(fail_calls={1, 2}))
    assert o.sh("echo hi") == "hi\n"


def test_sh_gives_up_and_other_errors_propagate(monkeypatch):
    monkeypatch.setattr(harness.time, "sleep", lambda s: None)
    o = orch(FlakySandbox(fail_calls=set(range(1, harness.EXEC_ATTEMPTS + 1))))
    with pytest.raises(ValueError, match="valid stream"):
        o.sh("true")

    class Boom(FlakySandbox):
        def exec(self, cmd, timeout=None, user=None):
            raise ValueError("something else")

    with pytest.raises(ValueError, match="something else"):
        orch(Boom()).sh("true")


def test_put_survives_retried_chunk(monkeypatch, tmp_path):
    """A chunk command that ran but whose output read failed is run again; the file is still exact."""
    monkeypatch.setattr(harness.time, "sleep", lambda s: None)
    content = "".join(f"line {i} é\n" for i in range(20000))  # several 60000-char base64 chunks
    for fail in (2, 3, 4):
        path = tmp_path / f"f{fail}.md"
        orch(FlakySandbox(fail_calls={fail})).put(str(path), content)
        assert path.read_text(encoding="utf-8") == content
        assert not list(tmp_path.glob(f"f{fail}.md.*"))
    empty = tmp_path / "empty.md"
    orch(FlakySandbox()).put(str(empty), "")
    assert empty.read_text() == ""


def test_review_items():
    item = {"atom_id": "a1", "artifact_path": "p", "quote": "q", "correction": "c"}
    assert _review_items([item]) == [item]
    assert _review_items(['{"atom_id": "a1", "artifact_path": "p", "quote": "q", "correction": "c"}']) == [item]
    for bad in (["not json"], [{"atom_id": "a1"}], "x", [3]):
        with pytest.raises(ToolError):
            _review_items(bad)
