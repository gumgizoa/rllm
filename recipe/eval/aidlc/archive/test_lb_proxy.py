import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lb_proxy import Proxy, parse_upstreams  # noqa: E402


def test_parse_upstreams():
    assert parse_upstreams(["http://a:1", "http://b:2/=0.5"]) == (["http://a:1", "http://b:2/"], [1.0, 0.5])


def test_new_conversations_follow_capacity():
    p = Proxy(["http://big", "http://small"], [5.0, 0.77])
    picks = [p.pick_for(f"c{i}", 100) for i in range(8)]
    assert picks.count("http://small") == 1  # 0.77 / 5.77 of 8 conversations


def test_equal_weights_balance_and_rebalance():
    p = Proxy(["http://a", "http://b"])
    assert {p.pick_for("x", 1), p.pick_for("y", 1)} == {"http://a", "http://b"}
    up = p.affinity["x"][0]
    other = next(u for u in p.upstreams if u != up)
    p.inflight[up] = 3
    assert p.pick_for("x", 1) == other and p.moves == 1


def test_weighted_rebalance_has_no_flip_back():
    p = Proxy(["http://big", "http://small"], [5.0, 0.77])
    p.affinity["s"] = ("http://small", 0.0, 1)
    p.inflight.update({"http://big": 6, "http://small": 1})
    assert p.pick_for("s", 1) == "http://small"  # 1/0.154 - 6 < 3: stays
    p.inflight["http://small"] = 2
    assert p.pick_for("s", 1) == "http://big"


def test_no_move_onto_a_small_upstream_that_would_be_busier():
    p = Proxy(["http://big", "http://small"], [5.0, 0.77])
    p.affinity["b"] = ("http://big", 0.0, 1)
    p.inflight.update({"http://big": 4, "http://small": 0})
    assert p.pick_for("b", 1) == "http://big" and p.moves == 0  # 1/0.154 on small > 4 on big
