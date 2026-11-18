"""UAT runner (design doc section 9): grade the agent's patch in a clean container, build feedback.

A script, not an LLM:
  1. the agent's code patch (``git diff`` of the shadow snapshots, ``aidlc-docs/`` excluded)
  2. a clean container from the task image (``rllm-task-<instance_id>``, built by rLLM)
  3. the patch is applied, the task's v2 ``tests/`` is copied to ``/tests`` and ``test.sh`` runs
     unchanged, so the verdict equals the official one
  4. ``/logs/verifier/`` (reward.txt, output.json, run-script stdout/stderr) is read back

Feedback levels:
  L0  pass or fail only
  L1  names of the failing tests, split into fail-to-pass and pass-to-pass
  L2  L1 plus the error message of each failing test (a short excerpt of the test output)
  L3  L1 plus the full failure output of each failing test (longer excerpts, stack traces)

L2 and L3 excerpts are cut from the run-script output around each failing test's name; the test
frameworks differ per repository (go test, pytest, jest, mocha), so the cut is generic: the lines that
mention the test and the lines that follow them, up to a per-test budget.
"""

from __future__ import annotations

import ast
import json
import re
import shutil
import subprocess
import time
import uuid
from pathlib import Path

LEVELS = ("L0", "L1", "L2", "L3")
VERIFIER_TIMEOUT = 1000
EXCERPT_LINES = {"L2": 12, "L3": 60}
FEEDBACK_CHARS = {"L2": 8000, "L3": 20000}
HEADER = "Request Changes: acceptance tests failed"


def parse_list(value) -> list[str]:
    if isinstance(value, list):
        return value
    value = (value or "").strip()
    if not value:
        return []
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return list(ast.literal_eval(value))


def task_image(instance_id: str) -> str:
    """The task image rLLM built for this task: same expression as ``rllm/eval/_resolution.py``
    (``_build_docker_image``). Docker requires lowercase repository names."""
    return "rllm-task-" + re.sub(r"[^a-zA-Z0-9_.-]", "-", instance_id).lower()


def docker(*args: str, timeout: float = 600, check: bool = True, input_bytes: bytes | None = None) -> subprocess.CompletedProcess:
    proc = subprocess.run(["docker", *args], capture_output=True, timeout=timeout, input=input_bytes)
    if check and proc.returncode != 0:
        raise RuntimeError(f"docker {' '.join(args[:3])} failed: {proc.stderr.decode(errors='replace')[-1500:]}")
    return proc


def run_uat(*, instance_id: str, tests: Path, patch: str, workdir: str, log_dir: Path, level: str) -> dict:
    log_dir.mkdir(parents=True, exist_ok=True)
    (log_dir / "agent.patch").write_text(patch, encoding="utf-8")
    start = time.time()
    name = f"aidlc-uat-{uuid.uuid4().hex[:12]}"
    image = task_image(instance_id)
    result = {"passed": False, "reward": 0.0, "f2p_failed": [], "p2p_failed": [], "error": None, "infra_error": False, "feedback": "", "seconds": 0.0}
    cfg = json.loads((tests / "config.json").read_text())
    f2p, p2p = parse_list(cfg.get("fail_to_pass")), parse_list(cfg.get("pass_to_pass"))
    try:
        docker("run", "-d", "--name", name, "--cpus", "4", "--memory", "16g", "--entrypoint", "sleep", image, "infinity", timeout=300)
        docker("cp", str(log_dir / "agent.patch"), f"{name}:/tmp/agent.patch")
        docker("cp", str(tests), f"{name}:/tests")
        if patch.strip():
            ap = docker("exec", name, "bash", "-c", f"cd {workdir} && git apply --binary --whitespace=nowarn /tmp/agent.patch", check=False, timeout=300)
            if ap.returncode != 0:
                result["error"] = "patch did not apply: " + ap.stderr.decode(errors="replace")[-1000:]
        run = docker("exec", name, "bash", "-c", f"mkdir -p /logs/verifier && timeout {VERIFIER_TIMEOUT} bash /tests/test.sh", check=False, timeout=VERIFIER_TIMEOUT + 120)
        (log_dir / "test_sh.log").write_bytes(run.stdout[-200000:] + b"\n--- stderr ---\n" + run.stderr[-200000:])
        files = {}
        for fname in ("reward.txt", "output.json", "run-script-stdout.txt", "run-script-stderr.txt"):
            out = docker("exec", name, "cat", f"/logs/verifier/{fname}", check=False, timeout=120)
            files[fname] = out.stdout.decode(errors="replace") if out.returncode == 0 else ""
            (log_dir / fname).write_text(files[fname], encoding="utf-8")
        reward = float((files["reward.txt"] or "0").strip() or 0)
        result["reward"] = reward
        result["passed"] = reward >= 1.0
        status = {}
        try:
            for t in json.loads(files["output.json"] or "{}").get("tests", []):
                status[t["name"]] = t["status"]
        except json.JSONDecodeError:
            pass
        result["f2p_failed"] = [t for t in f2p if status.get(t) != "PASSED"]
        result["p2p_failed"] = [t for t in p2p if status.get(t) != "PASSED"]
        if not result["passed"] and not result["f2p_failed"] and not result["p2p_failed"] and not result["error"]:
            # failed before the tests ran (e.g. the test patch did not apply or the build broke)
            tail = (run.stdout.decode(errors="replace") + run.stderr.decode(errors="replace"))[-3000:]
            result["error"] = "the test run did not produce results: " + tail
        result["feedback"] = feedback(level, result, files["run-script-stdout.txt"] + "\n" + files["run-script-stderr.txt"])
    except Exception as e:  # noqa: BLE001 - the acceptance run itself failed (docker), not the agent's code
        result["error"] = f"{type(e).__name__}: {e}"
        result["infra_error"] = True
        result["feedback"] = feedback(level, result, "")
    finally:
        docker("rm", "-f", name, check=False, timeout=300)
        result["seconds"] = round(time.time() - start, 1)
        (log_dir / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return result


def _excerpt(output: str, test: str, n_lines: int) -> str:
    lines = output.splitlines()
    key = test.split("::")[-1].split(" ")[-1]
    key = re.sub(r"\[.*\]$", "", key)[-120:]
    if len(key) < 4:
        return ""
    hits = [i for i, line in enumerate(lines) if key in line]
    if not hits:
        return ""
    # prefer a hit that looks like a failure line
    fail = [i for i in hits if re.search(r"FAIL|Error|error|assert|✕|×|Expected|panic", lines[i])]
    i = (fail or hits)[0]
    return "\n".join(lines[i : i + n_lines]).strip()


def feedback(level: str, r: dict, output: str) -> str:
    if r["passed"]:
        return ""
    if level == "L0" or (not r["f2p_failed"] and not r["p2p_failed"]):
        msg = HEADER + "."
        if level != "L0" and r.get("error"):
            msg += "\n\nThe acceptance run could not complete. Output:\n" + r["error"][-2000:]
        return msg
    parts = [HEADER + "."]
    if r["f2p_failed"]:
        parts.append("Failing acceptance tests for the requested change:\n" + "\n".join(f"- {t}" for t in r["f2p_failed"]))
    if r["p2p_failed"]:
        parts.append("Existing tests that must keep passing but now fail:\n" + "\n".join(f"- {t}" for t in r["p2p_failed"]))
    if level in ("L2", "L3"):
        budget = FEEDBACK_CHARS[level]
        chunks = []
        for t in r["f2p_failed"] + r["p2p_failed"]:
            ex = _excerpt(output, t, EXCERPT_LINES[level])
            if ex:
                chunks.append(f"### {t}\n```\n{ex}\n```")
        text = "\n\n".join(chunks)
        if len(text) > budget:
            text = text[:budget] + "\n[... truncated]"
        if text:
            parts.append(("Error messages:\n" if level == "L2" else "Failure output:\n") + text)
    return "\n\n".join(parts)


def cleanup_stale(prefix: str = "aidlc-uat-") -> None:
    """Remove UAT containers left behind by an interrupted run."""
    out = docker("ps", "-aq", "--filter", f"name={prefix}", check=False).stdout.decode().split()
    if out:
        docker("rm", "-f", *out, check=False)


if shutil.which("docker") is None:  # pragma: no cover - the harness needs docker on the host
    raise RuntimeError("docker CLI is not available on the host")
