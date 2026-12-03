"""AgentWorkflowEngine.transform_results_for_verl reports the episodes it drops.

The verl trainer counts them in its metric denominators (``meta_info["dropped_episodes"]``,
``agent_workflow_trainer``). The DataProto conversion itself is stubbed: only the dropping is under test.
"""

import sys
import types

import numpy as np

from rllm.engine.agent_workflow_engine import AgentWorkflowEngine


class _Batch:
    def __init__(self, episodes):
        self.episodes = episodes
        self.meta_info = {}


class _Term:
    def __init__(self, value):
        self.value = value


class _Ep:
    def __init__(self, id, termination_reason=None, steps=0):
        self.id = id
        self.termination_reason = termination_reason
        self.trajectories = [types.SimpleNamespace(steps=[object()] * steps)]


def test_transform_results_includes_dropped_episodes_meta(monkeypatch):
    fake = types.ModuleType("rllm.trainer.verl.transform")
    fake.transform_episodes_to_dataproto = lambda episodes, *a, **k: _Batch(episodes)
    monkeypatch.setitem(sys.modules, "rllm.trainer.verl.transform", fake)

    engine = object.__new__(AgentWorkflowEngine)
    engine.config = types.SimpleNamespace(data=types.SimpleNamespace(max_prompt_length=8, max_response_length=8))
    engine.rollout_engine = object()

    kept = _Ep("t2:0", steps=1)
    episodes = [None, _Ep("t1:0", termination_reason=_Term("max_prompt_length_exceeded")), kept]
    out = engine.transform_results_for_verl(episodes, np.array(["t0", "t1", "t2"]))

    assert out.episodes == [kept]
    assert out.meta_info["dropped_episodes"] == [
        {"task_id": "t0", "episode_id": None, "termination_reason": "unknown"},
        {"task_id": "t1", "episode_id": "t1:0", "termination_reason": "max_prompt_length_exceeded"},
    ]
