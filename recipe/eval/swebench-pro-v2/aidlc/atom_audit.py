#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["anthropic>=2.8"]
# ///
"""Audit the hidden atoms of the C6-L2 rollouts that ended within the context window.

    uv run --script recipe/eval/swebench-pro-v2/aidlc/atom_audit.py <run-name> [--limit N] [--workers 8]

Question: a hidden atom is meant to be information the agent cannot have unless the simulator gives it.
Rollouts that recovered few hidden atoms were still resolved, so for every hidden atom Claude Opus 5.5
judges, from the agent spec, the final patch, the gold patch, the test patch, the simulator's answers and
the conversation excerpts where the atom's identifiers appear:

  reflected        does the final patch implement the atom (yes / partial / no)
  tests_require    would a patch that violates the atom fail the hidden tests (required / partly / not_required)
  source           where the agent got it (simulator, existing_code, visible_spec, convention, ...)
  discoverable     could a competent engineer derive it from the visible spec and the repository alone

Writes ``out/runs/<run>/atom_audit.json``; the trace (delivered, identifier first channels) comes from
``out/analysis/atom_trace.py`` logic reimplemented here so the script is self-contained.
"""

from __future__ import annotations

import argparse
import glob
import gzip
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE / "out" / "runs"
ATOMS = HERE / "out" / "atoms"
JUDGE_MODEL = "claude-opus-5-5"
ROLLOUT_RE = re.compile(r"\[(instance_[^:\]]+):\d+\] Rollout completed\. Rewards: \[[^:\]]+: ([0-9.]+)\]")
PATCH_CHARS = 40000
EXCERPT_CHARS = 700

SOURCES = ["simulator", "existing_code", "visible_spec", "convention", "language_default", "uat_feedback", "identifier_leak", "agent_guess", "not_reflected"]
SCHEMA = {
    "type": "object",
    "properties": {
        "atoms": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "atom_id": {"type": "string"},
                    "reflected": {"type": "string", "enum": ["yes", "partial", "no"]},
                    "tests_require": {"type": "string", "enum": ["required", "partly", "not_required"]},
                    "source": {"type": "string", "enum": SOURCES},
                    "discoverable": {"type": "string", "enum": ["yes", "partly", "no"]},
                    "discoverable_from": {"type": "string", "enum": ["existing_code", "visible_spec", "convention", "language_default", "none"]},
                    "evidence": {"type": "string"},
                },
                "required": ["atom_id", "reflected", "tests_require", "source", "discoverable", "discoverable_from", "evidence"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["atoms"],
    "additionalProperties": False,
}

PROMPT = """You audit an experiment on hiding information from a coding agent.

A software task's spec was split into atoms. Some atoms were HIDDEN: deleted from the spec the agent
received (the agent spec below). The agent could ask a user-simulator questions; the simulator disclosed
hidden atoms only when asked about them. A hidden atom is supposed to be information the agent cannot get
any other way and that the hidden tests need. In this rollout the agent's final patch PASSED the hidden
tests. Judge every hidden atom listed below.

For each atom:
- reflected: does the agent's final patch implement what the atom states? "partial" if only some of it.
  If the atom says to keep existing behaviour unchanged and the patch does not break it, that is "yes".
- tests_require: would a reasonable patch that implements the task but VIOLATES this atom fail the
  hidden tests (the test patch below)? "required" if the tests check it directly, "partly" if they check
  only part of it, "not_required" if no test would catch a violation.
- source: if reflected (yes/partial), where the agent most likely got it. Use "simulator" only if the
  atom was delivered (see the delivered list and simulator answers) before the agent implemented it.
  Otherwise choose: "existing_code" (the agent read it in the repository: an existing function, file,
  error type, pattern it mirrored), "visible_spec" (deducible from the agent spec), "convention" (the
  obvious default or the repository's or ecosystem's standard way, e.g. a sibling module's choices),
  "language_default" (falls out of the language/library, e.g. a standard error message),
  "uat_feedback" (the agent learned it from the acceptance-test failure feedback), "identifier_leak"
  (a simulator answer about another atom revealed it), "agent_guess" (a specific choice the agent made
  that happened to match without such support). If not reflected, "not_reflected".
- discoverable: independent of this rollout, could a competent engineer who reads the agent spec and the
  repository (before the gold patch) derive this atom without asking? "partly" if only some of it.
  discoverable_from names the main way ("none" if not discoverable).
- evidence: one or two sentences citing the concrete patch lines, excerpts or spec text you relied on.

Excerpts show where the atom's identifiers first appeared in the agent's conversation, labelled with the
channel: repo (tool output from reading the repository), agent (the agent itself wrote it first), docs
(aidlc-docs files, which hold the agent's documents and the simulator's answers), user (simulator or
workflow messages), uat (acceptance-test feedback), brief (the task message).

<agent_spec>
{agent_spec}
</agent_spec>

<hidden_atoms>
{atoms}
</hidden_atoms>

<delivered>
{delivered}
</delivered>

<simulator_answers>
{answers}
</simulator_answers>

<identifier_excerpts>
{excerpts}
</identifier_excerpts>

<uat_feedback>
{uat}
</uat_feedback>

<agent_final_patch>
{final}
</agent_final_patch>

<gold_patch>
{gold}
</gold_patch>

<test_patch>
{tests}
</test_patch>

Return one entry per hidden atom, in the order given."""


def load_env_file(path: Path) -> None:
    if path.is_file():
        for line in path.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.removeprefix("export ").strip(), v.strip().strip("'\""))


def upstream_dir(iid: str) -> Path:
    home = os.environ.get("RLLM_HOME", "/data/MMI/eungizoa/rllm-home")
    return Path(home) / "datasets/_upstream/SWE-bench_Pro-os@v2.0.0/v2/tasks" / iid


def texts(content) -> str:
    if isinstance(content, str):
        return content
    return "\n".join(c.get("text", "") for c in content or [] if isinstance(c, dict))


def stream(conv: Path) -> list[tuple[str, str]]:
    """Ordered (channel, text) segments of the conversation the agent saw or produced."""
    actions, out, first_user = {}, [], True
    for line in gzip.open(conv, "rt"):
        e = json.loads(line)
        k = e.get("kind")
        if k == "ActionEvent":
            act = json.dumps(e.get("action") or {})
            actions[e.get("tool_call_id")] = act
            out.append(("agent", texts(e.get("thought")) + (e.get("reasoning_content") or "") + "\n" + act))
        elif k == "ObservationEvent":
            a = actions.get(e.get("tool_call_id"), "")
            ch = "rules" if "/opt/aidlc-swe" in a else ("docs" if "aidlc-docs" in a else "repo")
            out.append((ch, texts((e.get("observation") or {}).get("content"))))
        elif k == "MessageEvent":
            m = e.get("llm_message") or {}
            t = texts(m.get("content")) + (m.get("reasoning_content") or "")
            if e.get("source") == "user":
                ch = "brief" if first_user else ("uat" if "acceptance tests failed" in t else "user")
                first_user = False
            else:
                ch = "agent"
            out.append((ch, t))
    return out


def cut(text: str, n: int) -> str:
    return text if len(text) <= n else text[:n] + f"\n... [{len(text) - n} more chars cut]"


def dossier(att: Path, iid: str) -> tuple[dict, list[dict]]:
    atoms = json.loads((ATOMS / iid / "atoms.json").read_text())["atoms"]
    hidden = [a for a in atoms if a["visibility"] == "hidden"]
    ledger = [json.loads(l) for l in open(att / "ledger.jsonl")]
    delivered, answers = {}, []
    for r in ledger:
        hid = [x for x in r.get("hidden_atom_ids") or [] if any(a["id"] == x for a in hidden)]
        for x in hid:
            delivered.setdefault(x, f'{r.get("disclosure_path")} at {r.get("gate")}')
        if r.get("response_type") in ("disclose", "contradiction") or hid:
            q = (r.get("question") or r.get("quote") or "")[:600]
            a = r.get("text") or r.get("correction") or ""
            answers.append(f'[{r.get("gate")} {r.get("response_type")} atoms={r.get("atom_ids")}]\nQ: {q}\nA: {a[:1200]}')
    segs = stream(att / "conversation.jsonl.gz")
    excerpts, trace = [], []
    for a in hidden:
        ids = [i for i in (a.get("own_identifiers") or []) if len(i) >= 4]
        first = {}
        for i in ids:
            for ch, t in segs:
                pos = t.find(i)
                if pos >= 0:
                    first[i] = ch
                    lo = max(0, pos - EXCERPT_CHARS // 2)
                    excerpts.append(f"[{a['id']} `{i}` first in {ch}]\n{t[lo:lo + EXCERPT_CHARS]}")
                    break
            else:
                first[i] = "never"
        trace.append({"atom_id": a["id"], "stage": a["stage"], "text": a["text"], "ids": ids, "first": first, "delivered": delivered.get(a["id"])})
    uat = "\n\n".join(t for ch, t in segs if ch == "uat")
    up = upstream_dir(iid)
    final = (att / "final.patch").read_text(errors="replace") if (att / "final.patch").exists() else ""
    spec = (ATOMS / iid / "agent_spec.md").read_text()
    atoms_txt = "\n".join(
        f"- {a['id']} [{a['stage']}]: {a['text']}\n  (test coupling noted at build time: {a.get('coupling_evidence', '')})" for a in hidden
    )
    fields = {
        "agent_spec": spec,
        "atoms": atoms_txt,
        "delivered": "\n".join(f"- {k}: {v}" for k, v in delivered.items()) or "(none)",
        "answers": cut("\n\n".join(answers), 30000) or "(none)",
        "excerpts": cut("\n\n".join(excerpts), 30000) or "(none)",
        "uat": cut(uat, 8000) or "(none: passed the first acceptance run)",
        "final": cut(final, PATCH_CHARS),
        "gold": cut((up / "solution/gold_patch.diff").read_text(errors="replace"), PATCH_CHARS),
        "tests": cut((up / "tests/test_patch.patch").read_text(errors="replace"), PATCH_CHARS),
    }
    return fields, trace


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("run")
    p.add_argument("--label", default="c6-L2")
    p.add_argument("--limit", type=int)
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--all", action="store_true", help="also audit unresolved rollouts that ended within the context window")
    a = p.parse_args()
    run = RUNS / a.run
    log = re.sub(r"\x1b\[[0-9;]*m", "", (run / f"{a.label}.log").read_text(errors="replace"))
    verdict = {i: float(r) >= 1 for i, r in ROLLOUT_RE.findall(log)}
    jobs = []
    for summ in sorted(glob.glob(str(run / a.label / "*/attempt*/summary.json"))):
        s = json.loads(Path(summ).read_text())
        iid = s["instance_id"]
        if s["termination"] == "context_exceeded" or not (verdict.get(iid) or a.all):
            continue
        if not any(x["visibility"] == "hidden" for x in json.loads((ATOMS / iid / "atoms.json").read_text())["atoms"]):
            continue
        jobs.append((Path(summ).parent, iid, bool(verdict.get(iid))))
    jobs = jobs[: a.limit] if a.limit else jobs
    out_path = run / "atom_audit.json"
    done = {r["instance_id"]: r for r in json.loads(out_path.read_text())} if out_path.exists() else {}
    load_env_file(HERE / ".env")
    import anthropic

    client = anthropic.Anthropic(max_retries=6, timeout=900.0)
    usage = {"input_tokens": 0, "output_tokens": 0}

    def judge(job):
        att, iid, resolved = job
        if iid in done:
            return done[iid]
        fields, trace = dossier(att, iid)
        with client.messages.stream(
            model=JUDGE_MODEL,
            max_tokens=32000,
            messages=[{"role": "user", "content": PROMPT.format(**fields)}],
            output_config={"format": {"type": "json_schema", "schema": SCHEMA}},
        ) as st:
            msg = st.get_final_message()
        usage["input_tokens"] += msg.usage.input_tokens
        usage["output_tokens"] += msg.usage.output_tokens
        verdicts = {v["atom_id"]: v for v in json.loads(next(b.text for b in msg.content if b.type == "text"))["atoms"]}
        row = {"instance_id": iid, "resolved": resolved, "rollout": str(att), "atoms": [{**t, **verdicts.get(t["atom_id"], {})} for t in trace]}
        print(f"{iid[9:50]} {len(trace)} atoms, in {msg.usage.input_tokens} out {msg.usage.output_tokens}", flush=True)
        return row

    results = []
    with ThreadPoolExecutor(a.workers) as ex:
        for row in ex.map(judge, jobs):
            results.append(row)
            done[row["instance_id"]] = row
            out_path.write_text(json.dumps(list(done.values()), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(results)} rollouts, usage {usage}")


if __name__ == "__main__":
    main()
