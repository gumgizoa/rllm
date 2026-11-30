#!/usr/bin/env python3
"""What fills the agent's context: token breakdown of saved conversations (``conversation.jsonl.gz``).

    python3 recipe/eval/swebench-pro-v2/aidlc/context_breakdown.py <run-name> [--only-overflow]
        [--tokenize-url http://127.0.0.1:18000/tokenize] [--model Qwen3.8-Flash-Next]

Each rollout directory of the run that holds a conversation dump (runner ``dump_conversation``) is split
into the parts the model sees on its last call, tokenized with the served model's tokenizer (vLLM
``/tokenize``, through the local proxy):

  system         system prompt, tool schemas and dynamic context (AI-DLC core workflow suffix included)
  user           user / orchestrator messages (simulator answers, fixed gate messages, UAT feedback)
  reasoning      replayed reasoning of past assistant turns (``reasoning_content``)
  agent_text     assistant messages (gate presentations, questions)
  args:<tool>    tool-call arguments (terminal commands, file contents the agent writes)
  obs:<class>    tool results; terminal results are classed by their command:
                 rules (reads /opt/aidlc-swe), docs (aidlc-docs), tests (test runners), code (other)

The sum approximates the last prompt (chat-template tokens are not counted); the last measured prompt
size from the turn events is printed next to it. Writes ``out/runs/<run>/context_breakdown.json``.
"""

from __future__ import annotations

import argparse
import gzip
import json
import re
import urllib.request
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE / "out" / "runs"
TEST_RE = re.compile(r"\b(pytest|go test|npm (run )?test|jest|yarn test|mocha|tox|unittest|make test)\b")


def tokens(text: str, url: str, model: str = "Qwen3.8-Flash-Next") -> int:
    if not text:
        return 0
    body = json.dumps({"model": model, "prompt": text}).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return int(json.loads(r.read())["count"])


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    return "".join(c.get("text", "") for c in content or [] if isinstance(c, dict))


def classify_terminal(cmd: str) -> str:
    if "/opt/aidlc-swe" in cmd:
        return "rules"
    if "aidlc-docs" in cmd:
        return "docs"
    if TEST_RE.search(cmd):
        return "tests"
    return "code"


def breakdown(path: Path) -> dict[str, str]:
    parts: dict[str, list[str]] = defaultdict(list)
    events = [json.loads(x) for x in gzip.open(path, "rt", encoding="utf-8")]
    actions = {}
    seen_reasoning = set()
    for e in events:
        k = e.get("kind")
        if k == "SystemPromptEvent":
            parts["system"].append(json.dumps(e.get("system_prompt")) + json.dumps(e.get("tools")) + json.dumps(e.get("dynamic_context")))
        elif k == "MessageEvent":
            m = e["llm_message"]
            if e.get("source") == "user":
                parts["user"].append(text_of(m.get("content")))
            else:
                parts["agent_text"].append(text_of(m.get("content")))
                if m.get("reasoning_content"):
                    parts["reasoning"].append(m["reasoning_content"])
        elif k == "ActionEvent":
            actions[e.get("tool_call_id")] = e
            rid = e.get("llm_response_id")
            if e.get("reasoning_content") and rid not in seen_reasoning:
                seen_reasoning.add(rid)
                parts["reasoning"].append(e["reasoning_content"])
            parts[f"args:{e.get('tool_name')}"].append((e.get("tool_call") or {}).get("arguments") or "")
        elif k == "ObservationEvent":
            obs = text_of((e.get("observation") or {}).get("content"))
            tool = e.get("tool_name")
            if tool == "terminal":
                cmd = ((actions.get(e.get("tool_call_id")) or {}).get("action") or {}).get("command") or ""
                parts[f"obs:terminal-{classify_terminal(cmd)}"].append(obs)
            else:
                parts[f"obs:{tool}"].append(obs)
    return {k: "\n".join(v) for k, v in parts.items()}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("run")
    p.add_argument("--only-overflow", action="store_true")
    p.add_argument("--tokenize-url", default="http://127.0.0.1:18000/tokenize")
    p.add_argument("--model", default="Qwen3.8-Flash-Next", help="served model name of the tokenize endpoint")
    a = p.parse_args()
    run = RUNS / a.run
    rows = []
    for dump in sorted(run.glob("*/*/attempt*/conversation.jsonl.gz")):
        roll = dump.parent
        summary = json.loads((roll / "summary.json").read_text()) if (roll / "summary.json").is_file() else {}
        if a.only_overflow and summary.get("termination") != "context_exceeded":
            continue
        turns = [json.loads(x) for x in (roll / "events.jsonl").read_text().splitlines() if '"kind": "turn"' in x]
        prompts = [t for e in turns for t in e.get("prompt_tokens") or []]
        counts = {k: tokens(v, a.tokenize_url, a.model) for k, v in breakdown(dump).items()}
        rows.append(
            {
                "condition": roll.parent.parent.name,
                "instance_id": roll.parent.name,
                "termination": summary.get("termination"),
                "last_prompt_tokens": max(prompts) if prompts else None,
                "sum_tokens": sum(counts.values()),
                "parts": dict(sorted(counts.items(), key=lambda kv: -kv[1])),
            }
        )
        r = rows[-1]
        print(f"{r['condition']:6} {r['instance_id'][9:40]:32} {r['termination'] or '-':38} sum={r['sum_tokens']:>7} max_prompt={r['last_prompt_tokens']}")
        print("    " + ", ".join(f"{k} {v} ({100 * v / max(1, r['sum_tokens']):.0f}%)" for k, v in r["parts"].items()))
    if rows:
        total = defaultdict(int)
        for r in rows:
            for k, v in r["parts"].items():
                total[k] += v
        s = sum(total.values())
        print("\nmean share: " + ", ".join(f"{k} {100 * v / s:.1f}%" for k, v in sorted(total.items(), key=lambda kv: -kv[1])))
    (run / "context_breakdown.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
