"""UAT runner: grade the agent's patch in a clean container with the task's own verifier, build feedback.

A script, not an LLM:
  1. the agent's code patch (``git diff`` of the shadow snapshots, ``aidlc-docs/`` excluded)
  2. a clean container from the rollout's task image
  3. the patch is applied, the task's ``tests/`` is copied to ``/tests`` and ``test.sh`` runs unchanged,
     so the verdict (``/logs/verifier/reward.txt``) equals the official one
  4. the per-test results are read back; their files depend on the task format:

     format   tests/ has          failing tests from
     pro      config.json         output.json (SWE-bench Pro: fail_to_pass / pass_to_pass, per-test status)
              (fail_to_pass)
     feat     instance.json       reward.json (swe-feature feat-py / feat-go: metadata.f2p_failed,
                                  metadata.p2p_broken_tests, failure output per test in metadata.failures)
     bugfix   run_tests.sh        run_tests.log against pass_evidence_required.ere (swe-feature bugfix: one pass
                                  line per graded test; a missing line is a failing test); no fail/pass-to-pass split

Feedback levels:
  L0  pass or fail only
  L1  names of the failing tests (split into fail-to-pass and pass-to-pass where the format has the split)
  L2  L1 plus the error message of each failing test (a short excerpt of the test output)
  L3  L1 plus the full failure output of each failing test (longer excerpts, stack traces)

Excerpts per failing test: the verifier's own failure section (feat); the test output from the line that names the
test on (pro; the frameworks differ per repository, so the cut is generic); the test log from the test's first line
to its failure line (bugfix). Where the log names no failing test (e.g. the build broke), the end of the log.
"""

from __future__ import annotations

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
EXCERPT_CHARS = {"L2": 1200, "L3": 5000}  # per test, for verifier-recorded failure sections
LOG_TAIL_LINES = {"L2": 60, "L3": 200}
LOG_SECTION_LINES = 80  # bugfix: per failing test, cut to the level's EXCERPT_CHARS
FEEDBACK_CHARS = {"L2": 8000, "L3": 20000}
HEADER = "Request Changes: acceptance tests failed"
VERIFIER_FILES = ("reward.txt", "reward.json", "output.json", "run-script-stdout.txt", "run-script-stderr.txt", "eval.log", "run_tests.log")


def parse_list(value) -> list[str]:
    if isinstance(value, list):
        return value
    value = (value or "").strip()
    if not value:
        return []
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        import ast

        return list(ast.literal_eval(value))


def task_image(task_id: str) -> str:
    """The image rLLM built for a task with a Dockerfile: same expression as ``rllm/eval/_resolution.py``
    (``_build_docker_image``) on the rLLM task id. Docker requires lowercase repository names."""
    return "rllm-task-" + re.sub(r"[^a-zA-Z0-9_.-]", "-", task_id).lower()


def task_format(tests: Path) -> str:
    if (tests / "instance.json").is_file():
        return "feat"
    if (tests / "run_tests.sh").is_file():
        return "bugfix"
    if (tests / "config.json").is_file() and "fail_to_pass" in json.loads((tests / "config.json").read_text()):
        return "pro"
    raise ValueError(f"unknown task format: {tests} has none of instance.json, run_tests.sh, config.json (fail_to_pass)")


def docker(*args: str, timeout: float = 600, check: bool = True, input_bytes: bytes | None = None) -> subprocess.CompletedProcess:
    proc = subprocess.run(["docker", *args], capture_output=True, timeout=timeout, input=input_bytes)
    if check and proc.returncode != 0:
        raise RuntimeError(f"docker {' '.join(args[:3])} failed: {proc.stderr.decode(errors='replace')[-1500:]}")
    return proc


# ------------------------------------------------------------------ per-format results


def _json(text: str) -> dict:
    try:
        data = json.loads(text or "{}")
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def results_pro(tests: Path, files: dict[str, str]) -> dict:
    cfg = json.loads((tests / "config.json").read_text())
    f2p, p2p = parse_list(cfg.get("fail_to_pass")), parse_list(cfg.get("pass_to_pass"))
    status = {t["name"]: t["status"] for t in _json(files["output.json"]).get("tests", []) if isinstance(t, dict) and "name" in t}
    output = files["run-script-stdout.txt"] + "\n" + files["run-script-stderr.txt"]
    return {"f2p_failed": [t for t in f2p if status.get(t) != "PASSED"], "p2p_failed": [t for t in p2p if status.get(t) != "PASSED"], "ran": bool(status), "output": output, "sections": {}}


def results_feat(tests: Path, files: dict[str, str]) -> dict:
    meta = _json(files["reward.json"]).get("metadata") or {}
    return {
        "f2p_failed": list(meta.get("f2p_failed") or []),
        "p2p_failed": list(meta.get("p2p_broken_tests") or []),
        "ran": bool(meta),
        "output": files["eval.log"],
        "sections": dict(meta.get("failures") or {}),
    }


def _ere_to_python(pattern: str) -> str:
    return pattern.replace("[:space:]", r"\s")


def evidence_label(pattern: str) -> str:
    """A readable name for a pass-evidence regex (e.g. ``^[[:space:]]*--- PASS: TestX([[:space:]/]|$)`` -> TestX)."""
    s = pattern
    for token in ("([[:space:]/]|$)", "(^|[[:space:]/])", "(^|/)", "([^[:space:]]*/)?", "[^[:space:]]*", "[.sxX]*\\.", "(PASS|✓)", "[[:space:]]+", "[[:space:]]*", "[[:space:]]", ".*"):
        s = s.replace(token, " ")
    s = s.replace("\\.", ".").strip("^$ ")
    s = re.sub(r"^(--- PASS:|PASSED|PASS)\s+|\s+(PASSED|PASS)$", "", s.strip())
    return re.sub(r"\s+", " ", s).strip().removesuffix("::")


def _section(log: str, name: str, max_lines: int) -> str:
    """The log lines from the first mention of ``name`` to its failure line (go: ``=== RUN`` .. ``--- FAIL``)."""
    lines = log.splitlines()
    hits = [i for i, line in enumerate(lines) if name in line]
    if len(name) < 4 or not hits:
        return ""
    fails = [i for i in hits if re.search(r"FAIL|Error|error|✕|×|panic", lines[i])]
    end = (fails[-1] if fails else hits[0]) + 1
    start = max(hits[0], end - max_lines)
    return "\n".join(lines[start:end]).strip()


def results_bugfix(tests: Path, files: dict[str, str]) -> dict:
    log = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", files["run_tests.log"])
    required = tests / "pass_evidence_required.ere"
    patterns = [p for p in required.read_text().splitlines() if p.strip()] if required.is_file() else []
    missing = []
    for p in patterns:
        try:
            found = re.search(_ere_to_python(p), log, re.M)
        except re.error:
            found = True  # not translatable: the verdict (reward.txt) still decides
        if not found:
            missing.append(evidence_label(p))
    sections = {t: sec for t in missing if (sec := _section(log, t, LOG_SECTION_LINES))}
    cfg = json.loads((tests / "config.json").read_text()) if (tests / "config.json").is_file() else {}
    reason = (_json(files["reward.json"]).get("metadata") or {}).get("reason", "")
    return {"f2p_failed": missing, "p2p_failed": [], "ran": bool(log.strip()), "output": log, "sections": sections, "test_files": parse_list(cfg.get("test_files")), "reason": reason}


READERS = {"pro": results_pro, "feat": results_feat, "bugfix": results_bugfix}


# ------------------------------------------------------------------ run


def run_uat(*, image: str, tests: Path, patch: str, workdir: str, log_dir: Path, level: str) -> dict:
    log_dir.mkdir(parents=True, exist_ok=True)
    (log_dir / "agent.patch").write_text(patch, encoding="utf-8")
    start = time.time()
    name = f"aidlc-uat-{uuid.uuid4().hex[:12]}"
    fmt = task_format(tests)
    result = {"format": fmt, "passed": False, "reward": 0.0, "f2p_failed": [], "p2p_failed": [], "error": None, "infra_error": False, "feedback": "", "seconds": 0.0}
    try:
        docker("run", "-d", "--name", name, "--cpus", "4", "--memory", "16g", "--entrypoint", "sleep", image, "infinity", timeout=300)
        docker("cp", str(log_dir / "agent.patch"), f"{name}:/tmp/agent.patch")
        docker("cp", str(tests), f"{name}:/tests")
        if patch.strip():
            ap = docker("exec", name, "bash", "-c", f"cd {workdir} && git apply --binary --whitespace=nowarn /tmp/agent.patch", check=False, timeout=300)
            if ap.returncode != 0:
                result["error"] = "patch did not apply: " + ap.stderr.decode(errors="replace")[-1000:]
        run = docker(
            "exec", "-e", f"RLLM_TASK_WORKDIR={workdir}", "-w", workdir, name, "bash", "-c",
            f"mkdir -p /logs/verifier && timeout {VERIFIER_TIMEOUT} bash /tests/test.sh",
            check=False, timeout=VERIFIER_TIMEOUT + 120,
        )  # fmt: skip
        (log_dir / "test_sh.log").write_bytes(run.stdout[-200000:] + b"\n--- stderr ---\n" + run.stderr[-200000:])
        files = {}
        for fname in VERIFIER_FILES:
            out = docker("exec", name, "cat", f"/logs/verifier/{fname}", check=False, timeout=120)
            files[fname] = out.stdout.decode(errors="replace") if out.returncode == 0 else ""
            if files[fname]:
                (log_dir / fname).write_text(files[fname], encoding="utf-8")
        try:
            result["reward"] = float(files["reward.txt"].strip() or 0)
        except ValueError:
            result["reward"] = 0.0
        result["passed"] = result["reward"] >= 1.0
        res = READERS[fmt](tests, files)
        if not result["passed"]:
            result["f2p_failed"], result["p2p_failed"] = res["f2p_failed"], res["p2p_failed"]
        if res.get("reason"):
            result["reason"] = res["reason"]
        if not result["passed"] and not result["f2p_failed"] and not result["p2p_failed"] and not result["error"]:
            # failed without a per-test result (the build broke, the test patch did not apply, no pass line ...)
            tail = res["output"][-3000:] if res["ran"] else (run.stdout.decode(errors="replace") + run.stderr.decode(errors="replace"))[-3000:]
            result["error"] = (f"the test run failed ({res['reason']}):\n" if res.get("reason") else "the test run did not produce results:\n") + tail
        result["feedback"] = feedback(level, result, res)
    except Exception as e:  # noqa: BLE001 - the acceptance run itself failed (docker), not the agent's code
        result["error"] = f"{type(e).__name__}: {e}"
        result["infra_error"] = True
        result["feedback"] = feedback(level, result, {})
    finally:
        docker("rm", "-f", name, check=False, timeout=300)
        result["seconds"] = round(time.time() - start, 1)
        (log_dir / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return result


# ------------------------------------------------------------------ feedback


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


def _truncate(text: str, budget: int) -> str:
    return text if len(text) <= budget else text[:budget] + "\n[... truncated]"


def feedback(level: str, r: dict, res: dict) -> str:
    if r["passed"]:
        return ""
    failed = r["f2p_failed"] + r["p2p_failed"]
    if level == "L0" or not failed:
        msg = HEADER + "."
        if level != "L0" and r.get("error"):
            msg += "\n\nThe acceptance run could not complete. Output:\n" + r["error"][-2000:]
        return msg
    parts = [HEADER + "."]
    if r["format"] == "bugfix":
        parts.append("These acceptance tests did not pass:\n" + "\n".join(f"- {t}" for t in r["f2p_failed"]))
        if res.get("test_files"):
            parts.append("Graded test files:\n" + "\n".join(f"- {f}" for f in res["test_files"]))
    else:
        if r["f2p_failed"]:
            parts.append("Failing acceptance tests for the requested change:\n" + "\n".join(f"- {t}" for t in r["f2p_failed"]))
        if r["p2p_failed"]:
            parts.append("Existing tests that must keep passing but now fail:\n" + "\n".join(f"- {t}" for t in r["p2p_failed"]))
    if level in ("L2", "L3"):
        if r["format"] == "bugfix" and not res.get("sections"):
            # no failing test named in the log (e.g. the package did not build): the end of the output
            tail = "\n".join(res.get("output", "").splitlines()[-LOG_TAIL_LINES[level] :]).strip()
            if tail:
                parts.append(f"End of the test output:\n```\n{_truncate(tail, FEEDBACK_CHARS[level])}\n```")
        else:
            chunks = []
            for t in failed:
                section = (res.get("sections") or {}).get(t)
                ex = _truncate(section.strip(), EXCERPT_CHARS[level]) if section else _excerpt(res.get("output", ""), t, EXCERPT_LINES[level])
                if ex:
                    chunks.append(f"### {t}\n```\n{ex}\n```")
            if chunks:
                parts.append(("Error messages:\n" if level == "L2" else "Failure output:\n") + _truncate("\n\n".join(chunks), FEEDBACK_CHARS[level]))
    return "\n\n".join(parts)


def cleanup_stale(prefix: str = "aidlc-uat-") -> None:
    """Remove UAT containers left behind by an interrupted run."""
    out = docker("ps", "-aq", "--filter", f"name={prefix}", check=False).stdout.decode().split()
    if out:
        docker("rm", "-f", *out, check=False)


if shutil.which("docker") is None:  # pragma: no cover - the harness needs docker on the host
    raise RuntimeError("docker CLI is not available on the host")
