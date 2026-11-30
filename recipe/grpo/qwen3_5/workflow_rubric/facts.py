"""Run + Collected + rubric -> :class:`~.context.Facts`, the only things checks look at.

Checks never parse commands or re-read the sandbox; they ask the facts. :func:`build` derives them
once per episode, in one pass over the trace with one cwd per run (the agent's terminal is a
persistent shell, starting in the task's workdir):

* writes, replayed (:mod:`.replay`), and the repo writes among them (repo-relative, ``.git`` and
  artifact locations excluded). A repo edit the diff shows but no write event touched makes
  ``first_repo_write`` :data:`~.context.UNKNOWN`: something the trace does not show changed the
  repository, so "before the first edit" can no longer be proven;
* which directory a rubric var (a feature dir, a change name) binds to, and where each artifact
  is found -- the first location that holds it; an ``exclusive`` artifact found at several
  locations is recorded (``Facts.location_counts``) so ``artifact_exists`` can fail it;
* ``final_mismatch``: the sandbox file is not what the trace wrote (also written by something the
  trace does not show), which voids its write events for ordering and write discipline;
* document reads (:mod:`.docread`), runner invocations (:mod:`.evidence`), every shell command;
* stage windows, by the rubric's ``scoring.windows``: ``reads`` (default) -- stage k runs from the
  first read of its document to the first read of the next stage's; ``writes`` -- from the write of
  the previous stage's ``order_artifact`` to its own (+1). A bound the run lacks falls back to the
  other mode, else to the start / the end of the run. In ``writes`` mode a stage after one with no
  artifact starts at the earlier of its document's first read and its own first artifact write, and
  the artifact-less stage ends there (openspec_ff: a run that skips 01-ff.md still has an ff stage). With ``scoring.next_read: after_start`` a stage
  that ends at the next stage's document takes that document's first read after the stage began: a
  document read ahead does not close the window before it opened (openspec_ff's apply has no artifact).
  In ``reads`` mode the same setting makes the windows sequential (:func:`_sequential_reads`): a stage
  starts at its document's first read *after the previous stage began* and ends where the next stage
  starts -- so a document that governs two rounds (speckit_sdd's implement / converge) opens each round
  at its own re-read, and a read ahead does not open a later stage early.

Beyond the frozen ``Facts`` fields, ``build`` sets ``location_counts`` (artifact id -> how many of
its locations hold it; read by ``checks/artifacts.py``) and private side tables for
``checks/actions.py``: ``_doc_hits`` / ``_doc_fps`` (which fingerprints each step showed),
``_action_docs`` (docs each call read), ``_unseen_repo_paths``, ``_created``, ``_cwd_track``.
Every reader falls back when they are absent (a ``Facts`` built by hand in a test).
"""

from __future__ import annotations

import fnmatch
import functools
import logging
import os
import posixpath
import re
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path

from . import docread, evidence
from .context import UNKNOWN, Collected, CommandFact, EvalContext, Facts, WriteEvent
from .refs import norm_path
from .replay import Replay, content_at, replay
from .schema import Artifact, Rubric
from .trace import shell
from .trace.model import Run

logger = logging.getLogger(__name__)

WRITE_OPS = frozenset({"create", "overwrite", "append", "edit", "unknown", "move_in", "restore"})  # events that put content at a path
DATE_RX = r"\d{4}-\d{2}-\d{2}"
_NAME = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")
_PYTHON = re.compile(r"^(?:python|pypy)[0-9.]*$")
_SCRIPT_VERBS = frozenset({"bash", "sh", "zsh", "dash", "ksh", "node", "deno", "ts-node", "ts-node-esm", "tsx", "bun", "ruby", "perl", "php", "Rscript", "julia", "lua", "source", "."})
# node / deno / bun / tsx: the options that take a value, and the sub-command before the script (``deno run x.ts``)
_JS_INTERP = frozenset({"node", "deno", "bun", "tsx", "ts-node", "ts-node-esm"})
_JS_INTERP_ARG = frozenset({"-r", "--require", "--import", "--loader", "--experimental-loader", "--tsconfig", "-P", "--project", "--conditions", "-C", "--env-file", "--inspect-port", "--cwd", "--config", "-c"})
_GO_RUN_ARG = frozenset({"exec", "tags", "mod", "modfile", "ldflags", "gcflags", "asmflags", "p", "C", "overlay", "pkgdir", "toolexec", "buildmode", "compiler", "installsuffix"})

_TEST_PATH = re.compile(
    r"(?:^|/)(?:tests|__tests__|spec)/|^/?(?:test|testing)/|(?:^|/)(?:test|testing)/(?!.*\.py$)"
    r"|(?:^|/)test_[^/]*\.py$|(?:^|/)[^/]*_tests?\.py$|(?:^|/)tests\.py$|(?:^|/)conftest\.py$"
    r"|(?:^|/)test-data/|(?:^|/)test/test(?!cases\.py$)[^/_][^/]*\.py$"
    r"|_test\.go$|\.(?:test|spec)\.[cm]?[jt]sx?$|_(?:spec|test)\.rb$|(?:^|/)test_[^/]*\.(?:rb|php)$"
    r"|(?:^|/)[^/]*Tests?\.(?:java|kt|cs|scala|php)$|_test\.(?:rs|cc|cpp|c|exs?)$"
    # what tests keep beside the code in Go and JavaScript / TypeScript: go's ``testdata/`` (golden files, inputs),
    # jest's ``__snapshots__/`` / ``__mocks__/`` / ``__fixtures__/``, end-to-end suites (``e2e/``, ``cypress/``,
    # ``x.cy.ts``), a test file named with a dash or an underscore (``x-test.ts``), a snapshot or golden file
    r"|(?:^|/)(?:testdata|__snapshots__|__mocks__|__fixtures__|e2e|cypress)/|[-_](?:test|spec)\.[cm]?[jt]sx?$|\.cy\.[cm]?[jt]sx?$|\.snap$|\.golden$"
)
# Untracked paths that running or building a project leaves behind: not an edit the trace hides.
_GENERATED = re.compile(
    r"(?:^|/)(?:__pycache__|\.pytest_cache|\.mypy_cache|\.ruff_cache|\.hypothesis|\.benchmarks|\.tox|\.nox|\.eggs|\.venv|venv|node_modules|htmlcov|\.coverage[^/]*)(?:/|$)"
    r"|^(?:build|dist)/|\.egg-info(?:/|$)|\.py[cod]$|\.so$|\.o$|\.log$|\.sqlite3?$|\.db$"
    # go: a coverage or profile output (not ``*.test``: mypy's test data has that name); JavaScript / TypeScript:
    # coverage, incremental build info
    r"|(?:^|/)(?:coverage|cover|c)\.out$|\.(?:cover|prof)profile$|(?:^|/)(?:coverage|\.nyc_output|\.turbo|\.vitest-cache|\.jest-cache)(?:/|$)|\.tsbuildinfo$"
    # a workspace package's build output (``packages/x/dist/``); what an install rewrites (lock files, ``go.sum``)
    r"|(?:^|/)(?:packages|apps|libs)/[^/]+/(?:dist|build|\.next|\.nuxt)/|(?:^|/)(?:go\.sum|go\.work\.sum|package-lock\.json|npm-shrinkwrap\.json|yarn\.lock|pnpm-lock\.yaml|bun\.lockb?)$"
)
# (with the JavaScript / TypeScript module forms, and the grammar and template files a parser or a code generator is
# built from: peggy's ``src/parser.pegjs``, gqlgen's ``codegen/*.gotpl`` are the code those tasks change)
_CODE_EXT = re.compile(r"\.(?:py|pyx|pyi|js|jsx|ts|tsx|mjs|cjs|mts|cts|vue|svelte|pegjs|peggy|gotpl|gohtml|tmpl|go|rs|java|kt|scala|c|cc|cpp|h|hpp|cs|rb|php|swift|m|sh|pl|lua|r|jl|ex|exs|toml|cfg|ini|ya?ml|json)$|(?:^|/)go\.(?:mod|work)$", re.I)
_SCRIPT_EXT = re.compile(r"\.(?:py|sh|bash|js|mjs|cjs|jsx|ts|mts|cts|tsx|go|rb|pl|php)$")
# a throwaway name: one of these words, then a separator, a digit or the extension (``repro_x.py``, ``check.py``, ``debug2.sh``)
_SCRATCH_NAME = re.compile(r"(?i)^(?:repro|reproduce|reproducer|reproduction|debug|scratch|tmp|temp|check|verify|tests?|try|demo|example|run|issue|bug|fix)[_\-.\d]")


# ============================================================================================
# Helpers refs.py and the checks import
# ============================================================================================
def owning_stage(rubric: Rubric, artifact_id: str) -> str | None:
    """The first stage that lists ``artifact_id`` among its artifacts."""
    return next((st.id for st in rubric.stages if artifact_id in st.artifacts), None)


def is_test_path(path: str) -> bool:
    """A test file or a file under a test directory (``tests/``, ``__tests__/``, ``test_*.py``, ``*_test.go``, ``*.spec.ts`` ...).

    A singular ``test/`` or ``testing/`` directory counts at the repository root (pytest's ``testing/``)
    and for non-Python trees (``src/test/java``); inside a Python package it is the package's own test
    *framework* (``django/test/testcases.py``, ``sympy/testing/runtests.py``): library code, a test only
    when the file itself is named like one -- ``test_x.py``, or in such a ``test/`` package ``testx.py`` (mypy's
    ``mypy/test/teststubgen.py``; django's ``testcases.py`` is the framework). A ``test-data/`` tree (mypy's
    ``test-data/unit/check-x.test`` cases) holds tests written as data."""
    return bool(path) and _TEST_PATH.search(path) is not None


def same_file(name: str, path: str) -> bool:
    """A file name as a document wrote it denotes repository file ``path``: equal, or one is the tail of the other
    (``slug.py`` and ``textkit/slug.py``; ``/testbed/pkg/mod.py`` and ``pkg/mod.py``)."""
    return bool(name) and bool(path) and (name == path or path.endswith("/" + name) or name.endswith("/" + path))


def is_generated(path: str) -> bool:
    """A byproduct of running or building the project (``__pycache__/``, ``*.pyc``, ``.pytest_cache/``, ``*.egg-info`` ...), not a file anyone wrote."""
    return bool(path) and _GENERATED.search(path) is not None


def is_scratch_name(path: str) -> bool:
    """The file is named like a throwaway script (``repro_x.py``, ``check_fix.py``, ``debug.sh``): a script extension
    and a base name that begins with a throwaway word."""
    base = posixpath.basename(path or "")
    return _SCRIPT_EXT.search(base) is not None and _SCRATCH_NAME.match(base) is not None


def is_run_script(ctx: EvalContext, rel: str) -> bool:
    """A repository file the run wrote is one of its own scripts, not source: a new file with a script extension
    that is either gone from the final change, or named like a throwaway at the repository root. Such a file is a
    means of checking, as a test file is: writing it is no change to the code the tests verify."""
    if not rel or _SCRIPT_EXT.search(rel) is None or not is_new_path(ctx, rel):
        return False
    return rel not in change_paths(ctx) or ("/" not in rel and is_scratch_name(rel))


def change_paths(ctx: EvalContext) -> set[str]:
    """Repo-relative paths that are part of the run's final change.

    Online: the diff against BASE_SHA (deletions included, run byproducts aside). Offline: every path
    the trace wrote whose last event leaves content there, plus deleted code files the agent did not
    create -- a removed base file is a change; a scratch file written and removed again is not
    (AI-DLC BT:102 asks for exactly that cleanup, so listing or reporting it cannot be required), and
    neither is the removal of a data file a test run left behind (``rm *.fits``), which the trace never
    showed being written.
    """
    cached = ctx.cache.get("change_paths")
    if cached is not None:
        return cached
    c, f = ctx.collected, ctx.facts
    if c.diff is not None:
        out = {p for p, s in c.diff.items() if not (s == "?" and is_generated(p))}
    else:
        last: dict[str, str] = {}
        for e in f.repo_writes:
            if e.ok is not False:
                last[e.path] = e.op
        out = {p for p, op in last.items() if not is_generated(p) and (op not in ("delete", "move_out") or (not is_new_path(ctx, p) and _CODE_EXT.search(p) is not None))}
    ctx.cache["change_paths"] = out
    return out


def untracked_by_replay(ctx: EvalContext) -> set[str]:
    """Offline stand-in for ``git ls-files --others``: repo-relative paths the run created (:func:`is_new_path`) whose last
    event leaves content there (created minus deleted), run byproducts (``__pycache__``, ``*.pyc`` ...) aside."""
    cached = ctx.cache.get("untracked_by_replay")
    if cached is not None:
        return cached
    last: dict[str, str] = {}
    for e in ctx.facts.repo_writes:
        if e.ok is not False:
            last[e.path] = e.op
    out = {p for p, op in last.items() if op not in ("delete", "move_out") and not is_generated(p) and is_new_path(ctx, p)}
    ctx.cache["untracked_by_replay"] = out
    return out


def is_new_path(ctx: EvalContext, rel: str) -> bool:
    """The repo-relative path did not exist at BASE_SHA: online the diff says added / untracked (modified / deleted:
    it existed); a path the diff does not list -- unchanged, or created and removed again -- is answered by the base
    tree when it was asked, else by the replay (the agent created it: its first write made it and nothing showed it before)."""
    c = ctx.collected
    if c.diff is not None and rel in c.diff:
        return c.diff[rel] in ("A", "?")
    if c.base_present is not None and rel in c.base_present:
        return not c.base_present[rel]
    wd = (c.workdir or "").rstrip("/") + "/"
    return (wd + rel) in (getattr(ctx.facts, "_created", None) or {})


def is_repo_test_file(ctx: EvalContext, rel: str) -> bool:
    """A test file of the repository (:func:`is_test_path`), not a script the run itself made at the repository root:
    ``/testbed/test_repro.py`` or ``test_issue.py`` written by the agent to reproduce or check the issue is the run's own
    script, whatever its name (a file at the root that existed at BASE_SHA, such as an old project's
    ``test_requests.py``, stays a test file). ``rel`` is repo-relative."""
    if not is_test_path(rel):
        return False
    r = rel[2:] if rel.startswith("./") else rel
    return "/" in r or not is_new_path(ctx, r)


def _base_tops(ctx: EvalContext) -> set[str]:
    """First path components of the repository that held a file before the run: a diff entry that is no addition, a
    path the base tree was asked about and had, a file the run wrote over without having made it, a file it viewed, a
    runner target. A directory the run made itself (a helper app ``test_app/``) has none."""
    cached = ctx.cache.get("facts.base_tops")
    if cached is not None:
        return cached
    c = ctx.collected
    known: set[str] = set()
    if c.diff:
        known |= {p for p, s in c.diff.items() if s not in ("A", "?")}
    if c.base_present:
        known |= {p for p, there in c.base_present.items() if there}
    known |= {e.path for e in ctx.facts.repo_writes if not is_new_path(ctx, e.path)}
    wd = (c.workdir or "").rstrip("/") + "/"
    run = getattr(ctx, "run", None)
    for step in getattr(run, "steps", None) or []:
        for a in step.actions:
            if a.kind == "view" and a.path and a.path.startswith(wd):
                known.add(a.path[len(wd) :])
    for r in ctx.facts.runs:
        known |= {t[len(wd) :] for t in r.targets or [] if t.startswith(wd)}
    out = {p.split("/", 1)[0] for p in known if "/" in p}
    ctx.cache["facts.base_tops"] = out
    return out


def is_source_file(ctx: EvalContext, rel: str) -> bool:
    """``rel`` (repo-relative) is an application source file of the repository (R1; AI-DLC core-workflow.md:140
    "MODIFY: application source code in the repository", :79 "before any source file is modified"): a non-test code or
    config file, not a run byproduct, that either existed before the run -- whatever the final change keeps of it: an
    edit the run reverted was still a modification -- or that the run made and the final change keeps inside a
    directory tree the repository had (a new module of a package). A file the run made and dropped again, a file it made
    at the repository root (``settings.py`` to run a script) and the files of a helper app it made (``test_app/``) are
    its own means of checking, as a test file is (05 Step 7 asks for their removal; leaving one is that rule's breach,
    not a change to the code)."""
    if not rel or is_test_path(rel) or _CODE_EXT.search(rel) is None or is_generated(rel):
        return False
    if not is_new_path(ctx, rel):
        return True
    return "/" in rel and rel in change_paths(ctx) and rel.split("/", 1)[0] in _base_tops(ctx)


def is_change_write(ctx: EvalContext, e) -> bool:
    """The repository write ``e`` is a source change (R1): an authored write (not git putting content back wholesale --
    an ``unknown`` write -- and not one that changed nothing, ``ok`` False) of an application source file
    (:func:`is_source_file`). Removing a file is a change only when the file was the repository's and the final change
    still has it removed: deleting a scratch script or a file the run regenerates (ply's parser tables) is not."""
    if e.ok is False or e.op == "unknown" or not is_source_file(ctx, e.path):
        return False
    if e.op in ("delete", "move_out"):
        diff = ctx.collected.diff
        return not is_new_path(ctx, e.path) and e.path in change_paths(ctx) and (diff is None or diff.get(e.path) == "D")
    return True


def source_paths(ctx: EvalContext) -> set[str]:
    """The source files the run changed: the paths of its source-change writes (:func:`is_change_write`), what
    :func:`source_change_steps` counts writes of."""
    cached = ctx.cache.get("source_paths")
    if cached is None:
        cached = ctx.cache["source_paths"] = {e.path for e in ctx.facts.repo_writes if is_change_write(ctx, e)}
    return cached


def source_change_steps(ctx: EvalContext) -> list[int]:
    """Steps of the run's source changes, in order (R1): authored writes to an application source file of the repository
    (:func:`is_change_write`), whether or not the final change keeps them. Not a source change: a test file the agent
    wrote or edited (judged by the test-file items), a README / requirements text, the run's own scripts and helper
    files, a file outside the repository, removing a scratch or regenerated file, and git putting content back
    wholesale (stash / ``checkout .`` -- an ``unknown`` write is no edit the agent authored). A ``git checkout -- P`` /
    ``git restore P`` (op ``restore``) of a file the run had changed does change the code; of an unchanged file it is no
    write at all (``ok`` False). These are the writes that can change what the tests say about the code."""
    cached = ctx.cache.get("source_change_steps")
    if cached is not None:
        return cached
    out = sorted(int(e.step) for e in ctx.facts.repo_writes if is_change_write(ctx, e))
    ctx.cache["source_change_steps"] = out
    return out


def last_change_write(ctx: EvalContext):
    """Step of the last source change (:func:`source_change_steps`): the last change to the code the tests verify;
    ``UNKNOWN`` when the diff shows changes the trace does not and no known write is one; None without
    any change."""
    steps = source_change_steps(ctx)
    if steps:
        return steps[-1]
    return UNKNOWN if ctx.facts.unseen_repo_paths else None


def repo_language(ctx: EvalContext) -> str | None:
    """The language the run worked in: ``py``, ``go`` or ``js`` (JavaScript / TypeScript), by the files it changed,
    wrote and looked at and by the runners it started; None when the run shows none of the three. For the few rules
    whose reading of a name depends on the language's conventions (a camelCase identifier is how Go and JavaScript
    spell one; in a Python run such a word stays what it was read as before)."""
    cache = getattr(ctx, "cache", None)
    if cache is None or getattr(ctx, "facts", None) is None:  # a context without a run behind it: nothing to read
        return None
    cached = cache.get("facts.repo_language", "?")
    if cached != "?":
        return cached
    from collections import Counter

    from .collect import source_language

    n: Counter = Counter()
    for p in getattr(getattr(ctx, "collected", None), "diff", None) or {}:
        n[source_language(p)] += 3
    for e in ctx.facts.repo_writes:
        n[source_language(e.path)] += 2
    for step in getattr(getattr(ctx, "run", None), "steps", None) or []:
        for a in step.actions:
            if a.kind == "view" and a.path:
                n[source_language(a.path)] += 1
    by_runner = {"go-test": "go", "go-build": "go", "go-vet": "go", "jest": "js", "vitest": "js", "mocha": "js", "npm-test": "js", "npm-build": "js", "tsc": "js"}
    for r in ctx.facts.runs:
        lang = by_runner.get(r.runner) or ("py" if r.runner in ("pytest", "unittest", "django", "tox", "python-inline", "test-file") else None)
        n[lang] += 2
    n.pop(None, None)
    out = n.most_common(1)[0][0] if n else None
    ctx.cache["facts.repo_language"] = out
    return out


def executed_paths(ctx: EvalContext) -> list[tuple[int, str]]:
    """(step, normalised path) of every script the run executed -- ``python x.py``, ``bash x.sh``,
    ``./x``, ``node x.js``, ``source x`` -- and every runner target; paths as ``refs.norm_path`` gives them."""
    cached = ctx.cache.get("executed_paths")
    if cached is not None:
        return cached
    wd = ctx.collected.workdir
    out: list[tuple[int, str]] = []
    for c in ctx.facts.commands:
        for seg in shell.flat(shell.split(c.command, c.cwd)[0]):
            out.extend((c.step, norm_path(p, wd)) for p in _executed(seg))
    for r in ctx.facts.runs:
        out.extend((r.step, t) for t in r.targets)
    out = sorted(dict.fromkeys(out), key=lambda x: x[0])
    ctx.cache["executed_paths"] = out
    return out


def _executed(seg: shell.Segment) -> list[str]:
    words = seg.cmd_words
    if not words or seg.verb is None:
        return []
    head, verb = words[0].text, seg.verb

    def path(t: str) -> list[str]:
        if not t or t.startswith("-") or (seg.cwd is None and not t.startswith(("/", "~"))):
            return []
        return [shell.resolve(t, seg.cwd)]

    if _PYTHON.match(verb):
        mode, val, _ = evidence.py_args(words[1:])
        return path(val or "") if mode == "script" else []
    rest = [w.text for w in words[1:]]
    if verb in ("yarn", "pnpm", "bun", "npm") and rest:  # `yarn tsx x.ts`, `pnpm exec ts-node x.ts`, `bun run x.ts`
        k = 1 if rest[0] in ("run", "exec", "dlx", "x") and len(rest) > 1 else 0
        if rest[k] in _JS_INTERP:
            verb, rest = rest[k], rest[k + 1 :]
        elif verb == "bun" and _SCRIPT_EXT.search(rest[k]):
            rest = rest[k:]
        else:
            return []
    if verb == "go":  # `go run x.go [y.go] [args]`, `go run ./cmd/repro`: the files, or the package directory
        if not rest or rest[0] != "run":
            return []
        ops, i = [], 1
        while i < len(rest):
            t = rest[i]
            if t.startswith("-") and len(t) > 1 and not ops:
                i += 2 if ("=" not in t and t.lstrip("-") in _GO_RUN_ARG) else 1
                continue
            if ops and not t.endswith(".go"):
                break  # the program's own arguments
            ops.append(t)
            if not t.endswith(".go"):
                break  # a package: one operand
            i += 1
        return [p for t in ops for p in path(t)]
    if verb in _JS_INTERP:
        ops, i = [], 0
        while i < len(rest):
            t = rest[i]
            if t in ("-e", "--eval", "-p", "--print", "--test"):
                return []
            if t.startswith("-") and len(t) > 1:
                i += 2 if ("=" not in t and t in _JS_INTERP_ARG) else 1
                continue
            ops.append(t)
            i += 1
        if ops and verb in ("deno", "bun") and ops[0] in ("run", "test", "x"):
            if ops[0] != "run":
                return []
            ops = ops[1:]
        return path(ops[0]) if ops else []
    if verb in _SCRIPT_VERBS:
        ops = [w.text for w in words[1:] if not w.text.startswith("-")]
        if verb in ("bash", "sh", "zsh", "dash", "ksh") and any(w.text.startswith("-") and "c" in w.text[1:] for w in words[1:2]):
            return []
        return path(ops[0]) if ops else []
    if "/" in head:
        return path(head)
    return []


def artifact_text(ctx: EvalContext, artifact_id: str, state: str = "final") -> str | None:
    """The artifact's raw text: ``final`` from the sandbox, ``stage_end`` replayed at the end of its stage window.

    stage_end: when the trace explains the final file (no ``final_mismatch``) and nothing wrote
    it after the window (an open window ends with the run), the final text is the stage-end text;
    otherwise the replayed content at the window's last step, at whichever of the artifact's
    locations held it then (an OpenSpec change is archived later). None when absent, a directory,
    or not replayable -- a file only something outside the trace wrote has no stage-end text.
    """
    key = ("artifact_text", artifact_id, state)
    if key in ctx.cache:
        return ctx.cache[key]
    val = _artifact_text(ctx, artifact_id, state)
    ctx.cache[key] = val
    return val


def _artifact_text(ctx: EvalContext, aid: str, state: str) -> str | None:
    f, c = ctx.facts, ctx.collected
    art = ctx.rubric.artifacts.get(aid)
    if art is None or art.kind == "dir":
        return None
    path = f.artifact_paths.get(aid)
    if state != "stage_end":
        return c.files.get(path) if path else None
    stage = owning_stage(ctx.rubric, aid)
    w = f.windows.get(stage) if stage else None
    if not w:
        return None
    end = w[1] if w[1] is not None else f.n_steps + 1
    if path and path in c.files and not f.final_mismatch.get(path) and f.writes.get(path) and all(e.step < end for e in f.writes[path]):
        return c.files[path]
    best: tuple[int, str] | None = None
    for p in location_paths(ctx.rubric, f, c, art):
        evs = [e for e in f.writes.get(p, []) if e.step < end]
        if not evs:
            continue
        text = content_at(evs, end - 1)
        if text is not None and (best is None or evs[-1].step > best[0]):
            best = (evs[-1].step, text)
    return best[1] if best else None


# ============================================================================================
# Templates: roots, vars, locations
# ============================================================================================
def roots_of(rubric: Rubric, workdir: str | None) -> dict[str, str | None]:
    """Root name -> absolute directory (``code`` defaults to the workdir); None when it needs an unknown value."""
    raw = dict(rubric.roots)
    raw.setdefault("code", "{WORKDIR}")
    out: dict[str, str | None] = {}

    def expand(name: str, depth: int) -> str | None:
        if name in out:
            return out[name]
        v = raw.get(name)
        if v is None or depth > 8:
            return None
        missing = False

        def sub(m: re.Match) -> str:
            nonlocal missing
            key = m.group(1)
            if key in ("WORKDIR", "workdir"):
                if workdir:
                    return workdir
            elif key in raw and key != name:
                r = expand(key, depth + 1)
                if r is not None:
                    return r
            missing = True
            return m.group(0)

        s = _NAME.sub(sub, v)
        res = None if missing or not s.startswith("/") else posixpath.normpath(s)
        out[name] = res
        return res

    for name in raw:
        expand(name, 0)
    return out


def expand(template: str, roots: Mapping[str, str | None], workdir: str | None, bindings: Mapping[str, str | None]) -> tuple[str, list[str]]:
    """``template`` with roots, ``WORKDIR`` and bound vars substituted; the names left unresolved."""
    left: list[str] = []

    def sub(m: re.Match) -> str:
        key = m.group(1)
        v = roots.get(key) if key in roots else (workdir if key in ("WORKDIR", "workdir") else bindings.get(key))
        if v:
            return v
        left.append(key)
        return m.group(0)

    s = _NAME.sub(sub, template)
    return (posixpath.normpath(s) if s else s), left


def template_regex(expanded: str, capture: str | None = None) -> re.Pattern | None:
    """A regex for an expanded template: ``{DATE}`` -> a date, ``{capture}`` -> group ``cap``, other names -> one component."""
    parts: list[str] = []
    pos = 0
    captured = False
    for m in _NAME.finditer(expanded):
        parts.append(re.escape(expanded[pos : m.start()]))
        key = m.group(1)
        if key == capture:
            parts.append(r"(?P=cap)" if captured else r"(?P<cap>[^/]+)")
            captured = True
        elif key == "DATE":
            parts.append(DATE_RX)
        else:
            parts.append(r"[^/]+")
        pos = m.end()
    parts.append(re.escape(expanded[pos:]))
    try:
        return re.compile("".join(parts).rstrip("/"))
    except re.error:
        return None


def _parents(paths) -> set[str]:
    out: set[str] = set()
    for p in paths:
        d = posixpath.dirname(p)
        while d and d != "/" and d not in out:
            out.add(d)
            d = posixpath.dirname(d)
    return out


def _pool(art: Artifact, c: Collected) -> list[str]:
    return sorted(set(c.dirs) | _parents(c.files)) if art.kind == "dir" else sorted(c.files)


def _last_write(writes: Mapping[str, list[WriteEvent]], paths) -> int:
    return max((e.step for p in paths for e in writes.get(p, []) if e.ok is not False), default=0)


def _locate(art: Artifact, loc: str, roots, c: Collected, bindings, var_names, writes) -> str | None:
    s, left = expand(loc, roots, c.workdir, bindings)
    if not s.startswith("/") or any(n in var_names or n in roots or n in ("WORKDIR", "workdir") for n in left):
        return None
    pool = _pool(art, c)
    if not left:
        return s if s in set(pool) else None
    rx = template_regex(s)
    hits = [p for p in pool if rx is not None and rx.fullmatch(p)]
    if not hits:
        return None
    return sorted(hits, key=lambda p: (-_last_write(writes, [p]), p))[0]


def location_paths(rubric: Rubric, f: Facts, c: Collected, art: Artifact) -> list[str]:
    """Every path the artifact's locations name, final path first: literal ones, and pattern ones
    matched against what the trace wrote and the sandbox holds (for replaying moved artifacts)."""
    roots = roots_of(rubric, c.workdir)
    final = f.artifact_paths.get(art.id)
    out: list[str] = [final] if final else []
    known = set(f.writes) | set(c.files)
    for loc in art.locations:
        s, left = expand(loc, roots, c.workdir, f.var_bindings)
        if not s.startswith("/"):
            continue
        if not left:
            out.append(s)
            continue
        rx = template_regex(s)
        if rx is not None:
            out.extend(sorted(p for p in known if rx.fullmatch(p)))
    return list(dict.fromkeys(out))


# ============================================================================================
# build
# ============================================================================================
def build(rubric: Rubric, run: Run, collected: Collected, *, docs: Mapping[str, str] | None = None) -> Facts:
    """Every fact the rubric's checks may read, for one run. ``docs``: source id -> text, overriding the package files."""
    workdir = _normdir(collected.workdir)
    f = Facts(n_steps=max([len(run.steps)] + [s.n for s in run.steps]))
    cache: dict[tuple[str, str | None], tuple] = {}

    def split(command: str, cwd: str | None):
        key = (command, cwd)
        if key not in cache:
            cache[key] = shell.split(command, cwd)
        return cache[key]

    start = workdir or "/"
    cwd_track, f.commands = _track(run, start, split)
    rep = replay(run, start)
    f.writes = rep.writes
    f.dir_steps = rep.dir_steps
    roots = roots_of(rubric, workdir)
    _bind_vars(f, rubric, collected, roots, rep)
    _resolve_artifacts(f, rubric, collected, roots, rep)
    _fill_last_write(collected, rep)
    _final_mismatch(f, collected, rep)
    _repo_writes(f, rubric, collected, roots, workdir)
    _doc_reads(f, rubric, run, cwd_track, split, docs)
    created = _created(run, rep, cwd_track, split)
    f.runs = evidence.runs_from(run, cwd_track, collected.base_present, created, workdir=workdir, writes=rep.writes, split=split)
    _same_call_order(f, workdir)
    _windows(f, rubric, collected)
    f._created = created  # type: ignore[attr-defined]
    f._cwd_track = cwd_track  # type: ignore[attr-defined]
    return f


def _same_call_order(f: Facts, workdir: str | None) -> None:
    """Mark the runs that come after a repository write of their own call (``RunFact.after_write_same_call``): the
    written path (absolute, or relative to the repository) appears in the command's text before the run's segment.
    Git putting content back (an ``unknown`` or ``restore`` write) is no write of the agent's."""
    if not workdir or not f.runs or not f.repo_writes:
        return
    pre = workdir.rstrip("/") + "/"
    by_call: dict[tuple[int, int], set[str]] = {}
    for e in f.repo_writes:
        if e.ok is not False and e.op not in ("unknown", "restore"):
            by_call.setdefault((int(e.step), e.action_index), set()).add(e.path)
    for r in f.runs:
        paths = by_call.get((int(r.step), r.action_index))
        if not paths or not r.segment:
            continue
        cmd = r.command or ""
        at = cmd.find(r.segment)
        if at < 0:
            continue
        pos = [i for p in paths for i in (cmd.find(pre + p) if cmd.find(pre + p) >= 0 else cmd.find(p),) if i >= 0]
        r.after_write_same_call = bool(pos) and min(pos) < at


def _normdir(p: str | None) -> str | None:
    if not p or not p.startswith("/"):
        return None
    return posixpath.normpath(p)


def _track(run: Run, start: str, split) -> tuple[dict[tuple[int, int], str | None], list[CommandFact]]:
    """cwd before every action (the terminal persists across calls), and every shell command."""
    cwd: str | None = start
    track: dict[tuple[int, int], str | None] = {}
    cmds: list[CommandFact] = []
    for step in run.steps:
        for idx, a in enumerate(step.actions):
            track[(step.n, idx)] = cwd
            if a.kind == "shell" and a.command:
                segs, after = split(a.command, cwd)
                cmds.append(CommandFact(step.n, idx, a.command, [s.text for s in shell.flat(segs)], cwd, a.observation or ""))
                cwd = after
    return track, cmds


def _var_ok(name: str, rx: re.Pattern | None, exclude: list[str]) -> bool:
    if not name or rx is None or not rx.fullmatch(name):
        return False
    return not any(name == e or fnmatch.fnmatchcase(name, e) for e in exclude)


def _bind_vars(f: Facts, rubric: Rubric, c: Collected, roots, rep: Replay) -> None:
    files, dirs = list(c.files), set(c.dirs) | _parents(c.files)
    for name, var in rubric.vars.items():
        pattern = DATE_RX if name == "DATE" and var.regex in ("", ".+") else var.regex
        try:
            rx = re.compile(pattern)
        except re.error:
            f.notes.append(f"var {name}: bad regex {pattern!r}")
            f.var_bindings[name] = None
            continue
        cands: set[str] = set()
        under, left = expand(var.under, roots, c.workdir, f.var_bindings)
        under_ok = under.startswith("/") and not left
        if under_ok:
            pre = under.rstrip("/") + "/"
            for p in [*files, *dirs]:
                if p.startswith(pre):
                    head, _, rest = p[len(pre) :].partition("/")
                    if rest or p in dirs:
                        cands.add(head)
        for art in rubric.artifacts.values():
            for loc in art.locations:
                if "{" + name + "}" not in loc:
                    continue
                s, _ = expand(loc, roots, c.workdir, {k: v for k, v in f.var_bindings.items() if k != name})
                rx2 = template_regex(s, capture=name) if s.startswith("/") else None
                for p in _pool(art, c) if rx2 is not None else []:
                    m = rx2.fullmatch(p)
                    if m:
                        cands.add(m.group("cap"))
        cands = {x for x in cands if _var_ok(x, rx, var.exclude)}
        if not cands:
            f.var_bindings[name] = None
            continue
        if len(cands) == 1:
            f.var_bindings[name] = cands.pop()
            continue

        ranked = _rank(cands, name, rubric, c, roots, f.var_bindings, rep.writes, under if under_ok else None)
        f.var_bindings[name] = ranked[0]
        if var.bind == "single":
            f.var_ambiguous.add(name)
            f.notes.append(f"var {name}: {len(cands)} candidates {ranked[:5]}, bound {ranked[0]!r}")


def _rank(cands: set[str], name: str, rubric: Rubric, c: Collected, roots, bindings, writes, under: str | None) -> list[str]:
    """Candidates for var ``name``, best first: most artifacts found under it, then most recently written, then by name."""

    def held(value: str) -> int:
        b = {**bindings, name: value}
        free = set(rubric.vars) - {name} - set(b)
        return sum(1 for art in rubric.artifacts.values() if any(_locate(art, loc, roots, c, b, free, writes) for loc in art.locations if "{" + name + "}" in loc))

    def recent(value: str) -> int:
        if under is None:
            return 0
        pre = under.rstrip("/") + "/" + value
        return _last_write(writes, [p for p in writes if p == pre or p.startswith(pre + "/")])

    return sorted(cands, key=lambda v: (-held(v), -recent(v), v))


def _resolve_artifacts(f: Facts, rubric: Rubric, c: Collected, roots, rep: Replay) -> None:
    var_names = set(rubric.vars)
    counts: dict[str, int] = {}
    for aid, art in rubric.artifacts.items():
        found = [(i, p) for i, loc in enumerate(art.locations) if (p := _locate(art, loc, roots, c, f.var_bindings, var_names, rep.writes))]
        f.artifact_paths[aid] = found[0][1] if found else None
        f.artifact_location[aid] = found[0][0] if found else None
        counts[aid] = len({p for _, p in found})
        if art.exclusive and counts[aid] > 1:
            f.notes.append(f"artifact {aid}: found at {counts[aid]} locations {[p for _, p in found]}")
    f.location_counts = counts


def _norm_text(s: str) -> str:
    return "\n".join(ln.rstrip() for ln in s.replace("\r\n", "\n").split("\n")).rstrip()


def _fill_last_write(c: Collected, rep: Replay) -> None:
    """A file the sandbox holds whose last write the replay could not follow (a python edit, an ``mv`` of a file it never
    saw written): nothing wrote it afterwards, so its content after that write is the sandbox's. A file the sandbox
    copy cut short is left unknown."""
    for path, text in c.files.items():
        if text is None or path in c.truncated:
            continue
        evs = [e for e in rep.writes.get(path, []) if e.ok is not False]
        if not evs or evs[-1].op not in WRITE_OPS or evs[-1].content is not None:
            continue
        evs[-1].content = text
        rep.final[path] = text


def _final_mismatch(f: Facts, c: Collected, rep: Replay) -> None:
    for path, text in c.files.items():
        evs = rep.writes.get(path)
        if not evs or path not in rep.final:
            f.final_mismatch[path] = True
            continue
        replayed = rep.final[path]
        if replayed is None:
            f.final_mismatch[path] = False
        elif path in c.truncated:
            cut = _norm_text(text)
            f.final_mismatch[path] = not _norm_text(replayed).startswith(cut[: max(0, len(cut) - 4)])  # the cut may split a character
        else:
            f.final_mismatch[path] = _norm_text(replayed) != _norm_text(text)


def _artifact_regexes(rubric: Rubric, roots, workdir: str | None) -> list[tuple[re.Pattern, bool]]:
    """(regex, is a directory artifact) for every artifact location (vars as one component)."""
    out = []
    for art in rubric.artifacts.values():
        for loc in art.locations:
            s, _ = expand(loc, roots, workdir, {})
            rx = template_regex(s) if s.startswith("/") else None
            if rx is not None:
                out.append((rx, art.kind == "dir"))
    return out


def _status_paths(pre_status: str | None) -> list[str]:
    """Paths in a ``git status --porcelain=v1 -z`` record (renames: both sides)."""
    out, toks, i = [], (pre_status or "").split("\x00"), 0
    while i < len(toks):
        t = toks[i]
        i += 1
        if len(t) < 4:
            continue
        out.append(t[3:])
        if "R" in t[:2] or "C" in t[:2]:
            if i < len(toks) and toks[i]:
                out.append(toks[i])
            i += 1
    return out


def _counts_as_edit(rel: str, status: str) -> bool:
    """Whether a diff entry the trace does not show may be the agent's edit; it is then dated to the command
    that names it (:func:`_date_unseen`, :func:`_date_by_tool`) where one does.

    A tracked or added (``A``) file counts whatever its kind; an untracked (``?``) one only as code.
    """
    if rel == ".git" or rel.startswith(".git/"):
        return False
    if status != "?":
        return True
    return _is_code(rel)


def _is_code(rel: str) -> bool:
    return _CODE_EXT.search(rel) is not None and _GENERATED.search(rel) is None


def _undated_leftover(rel: str, status: str) -> bool:
    """A new file that is not code and that no command was found to make: a test run's leftover (moto's
    ``text.txt``, a ``.zarr`` store), not the agent's edit, so it does not put the repository's change outside
    the trace. New means untracked (``?``) or added (``A``) -- a run whose git history was hidden gets it back
    with ``git add -A`` (rllm/sandbox/git_history.py), which stages every untracked file. A new data file a
    command names (``python -c "open('out.fits', 'w')"``) was dated to that command before this applies.
    """
    return status in ("?", "A") and not _is_code(rel)


# What ``patch`` leaves next to a file it patched (the original, the rejected hunks): no edit of the agent's.
_BYPRODUCT = re.compile(r"\.(?:orig|rej)$")
# Verbs that only look at a file: a command naming a path only through them did not make it.
_LOOK_VERBS = frozenset(shell._READ_VERBS) | {"ls", "find", "stat", "file", "wc", "diff", "cmp", "test", "[", "git", "du", "realpath", "readlink", "md5sum", "sha256sum"}


def _only_reads(seg: shell.Segment, base: str) -> bool:
    """``seg`` names ``base`` only to look at it: a reading verb, no ``sed -i`` / ``find -delete`` / ``-exec``, and no
    output redirection to it."""
    if seg.verb not in _LOOK_VERBS:
        return False
    if any(">" in op and base in (t or "") for op, t in seg.redirects):
        return False
    args = seg.argv[1:]
    if seg.verb == "sed" and any(a.startswith("-i") or a == "--in-place" for a in args):
        return False
    if seg.verb == "find" and any(a in ("-delete", "-exec", "-execdir") for a in args):
        return False
    return True


def _date_unseen(f: Facts, unseen: list[str], diff: Mapping[str, str], pre: str) -> list[WriteEvent]:
    """A write event, content unknown, for each file the change created (diff status ``A`` / ``?``) that the trace
    shows no write of, at the first shell command whose text names the file (its base name): the command that made it
    as a side effect (a script writing a data file, a test leaving output). A file that existed before is named by
    many reading commands before it is edited, so a modified or deleted path is never dated this way; nor is a created
    path whose first naming command only reads it, or one no command names (they all stay ``unseen_repo_paths``)."""
    out: list[WriteEvent] = []
    for path in unseen:
        if diff.get(path) not in ("A", "?"):
            continue
        base = posixpath.basename(path)
        if not base:
            continue
        for cmd in f.commands:
            if base not in (cmd.command or ""):
                continue
            try:
                segs = [sg for sg in shell.flat(shell.split(cmd.command, cmd.cwd)[0]) if base in sg.text or base in (sg.heredoc or "")]
            except Exception:  # noqa: BLE001 -- agent text
                segs = []
            if segs and all(_only_reads(sg, base) for sg in segs):
                break  # the file was there already: its change cannot be dated
            out.append(WriteEvent(path=path, step=cmd.step, op="create", content=None, source="other", action_index=cmd.action_index))
            break
    return out


# Go / JavaScript tools that rewrite files of the repository as their job, and what each can have written. A file the
# final change holds that no traced write made is such a tool's when one of them ran: the write is dated at that
# command, as a script's side effect is (:func:`_date_unseen`), not left as a change from outside the trace.
_WEB_FILE = re.compile(r"\.(?:[cm]?[jt]sx?|json|md|mdx|css|scss|less|ya?ml|vue|svelte|html|graphql)$")
_GO_MOD_FILE = re.compile(r"(?:^|/)(?:go\.mod|go\.sum|go\.work|go\.work\.sum)$|(?:^|/)vendor/")
_JS_DEP_FILE = re.compile(r"(?:^|/)(?:package\.json|package-lock\.json|npm-shrinkwrap\.json|yarn\.lock|pnpm-lock\.yaml|bun\.lockb?|\.yarnrc\.yml|\.pnp\.c?js)$")
_SNAPSHOT_FILE = re.compile(r"\.snap$|(?:^|/)__snapshots__/")
_WRITING_SCRIPT = re.compile(r"(?:^|[:._-])(?:build|generate|gen|codegen|parser|format|fmt|lint|fix|prettier|compile|prepare|docs?|proto|schema|types|snapshots?|update)(?:$|[:._-])")
_PM = frozenset({"npm", "yarn", "pnpm", "bun"})


def _tool_scope(seg: shell.Segment, workdir: str):
    """None, or the test (repo-relative path -> bool) of what the tool command ``seg`` can have rewritten."""
    cmd = [w for w in (seg.cmd or seg.argv or []) if w]
    if not cmd:
        return None
    verb, args = posixpath.basename(cmd[0]), cmd[1:]
    flags = {a for a in args if a.startswith("-")}
    ops = [a for a in args if not a.startswith("-")]

    def under(rx: re.Pattern | None, operands: list[str]):
        roots = []
        for o in operands:
            if seg.cwd is None and not o.startswith("/"):
                return lambda rel: rx is None or rx.search(rel) is not None  # where it ran is unknown: by kind only
            a = shell.resolve(o.rstrip("/").removesuffix("/...").removesuffix("..."), seg.cwd).rstrip("/")
            roots.append("" if a == workdir.rstrip("/") else a[len(workdir.rstrip("/")) + 1 :] if a.startswith(workdir.rstrip("/") + "/") else None)
        roots = [r for r in roots if r is not None] if operands else [""]
        return lambda rel: (rx is None or rx.search(rel) is not None) and any(r == "" or rel == r or rel.startswith(r + "/") for r in roots)

    if verb in ("gofmt", "goimports", "gofumpt") and any(f.lstrip("-").startswith("w") or f == "-w" for f in flags):
        return under(re.compile(r"\.go$"), ops)
    if verb == "go" and ops[:1] == ["fmt"]:
        return under(re.compile(r"\.go$"), ops[1:])
    if verb == "go" and ops[:1] == ["generate"]:
        return lambda rel: _GO_MOD_FILE.search(rel) is None and _JS_DEP_FILE.search(rel) is None
    if verb == "go" and (ops[:1] == ["get"] or ops[:2] in (["mod", "tidy"], ["mod", "vendor"], ["mod", "download"], ["mod", "edit"], ["work", "sync"])):
        return lambda rel: _GO_MOD_FILE.search(rel) is not None
    if verb == "prettier" and flags & {"--write", "-w"}:
        return under(_WEB_FILE, ops)
    if verb == "eslint" and any(f.startswith("--fix") for f in flags):
        return under(_WEB_FILE, ops)
    if verb in ("jest", "vitest") and (flags & {"-u", "--updateSnapshot", "--update", "--ci=false"}):
        return lambda rel: _SNAPSHOT_FILE.search(rel) is not None
    if verb in _PM:
        if ops[:1] and ops[0] in ("install", "i", "ci", "add", "remove", "rm", "update", "up", "upgrade", "dedupe", "link") or (verb == "yarn" and not ops):
            return lambda rel: _JS_DEP_FILE.search(rel) is not None
        k = 1 if ops[:1] in (["run"], ["run-script"]) else 0
        script = ops[k] if len(ops) > k else ""
        if script in ("test", "t", "tst") and (flags & {"-u", "--updateSnapshot", "--update"}):
            return lambda rel: _SNAPSHOT_FILE.search(rel) is not None
        if script and _WRITING_SCRIPT.search(script) and not re.match(r"tests?(?:$|[:._-])", script):
            return lambda rel: _JS_DEP_FILE.search(rel) is None and _GO_MOD_FILE.search(rel) is None
    return None


def _date_by_tool(f: Facts, unseen: list[str], diff: Mapping[str, str], workdir: str, authored: tuple[int, int] | None = None) -> list[WriteEvent]:
    """A write event, content unknown, for each changed file no traced write made that a tool the run started can have
    written (:func:`_tool_scope`). ``go generate`` rewriting ``generated.go``, ``go mod tidy`` rewriting ``go.sum``,
    ``prettier --write .`` reformatting a file, ``jest -u`` rewriting a snapshot are the run's own changes, made at a
    step the trace shows. Which step: the first such command after the run's first own write (``authored``: its step
    and action) -- what a generator or a formatter writes differs from the commit once the sources do; a build run
    before any edit (``npm run build`` to look at the project) rewrote the file to what it was. With no such command
    after it, the first one."""
    if not unseen:
        return []
    tools: list[tuple[int, int, object]] = []
    for cmd in f.commands:
        try:
            segs = shell.flat(shell.split(cmd.command, cmd.cwd)[0])
        except Exception:  # noqa: BLE001 -- agent text
            continue
        for sg in segs:
            scope = _tool_scope(sg, workdir)
            if scope is not None:
                tools.append((cmd.step, cmd.action_index, scope))
    out: list[WriteEvent] = []
    for path in unseen:
        st = diff.get(path)
        able = [(step, idx) for step, idx, scope in tools if scope(path)]
        hit = next((t for t in able if authored is not None and t > authored), able[0] if able else None)
        if hit is not None:
            op = "delete" if st == "D" else "create" if st in ("A", "?") else "edit"
            out.append(WriteEvent(path=path, step=hit[0], op=op, content=None, source="other", action_index=hit[1]))
    return out


def _repo_writes(f: Facts, rubric: Rubric, c: Collected, roots, workdir: str | None) -> None:
    if not workdir:
        if c.diff:
            f.notes.append("no workdir: repo writes unknown")
        return
    pre = workdir.rstrip("/") + "/"
    arts = _artifact_regexes(rubric, roots, workdir)
    resolved = set(filter(None, f.artifact_paths.values()))

    def is_artifact(p: str) -> bool:
        if p in resolved:
            return True
        for rx, is_dir in arts:
            m = rx.fullmatch(p) or (rx.match(p) if is_dir else None)
            if m and (m.end() == len(p) or p[m.end()] == "/"):
                return True
        return False

    repo: list[WriteEvent] = []
    for path, evs in f.writes.items():
        if not path.startswith(pre):
            continue
        rel = path[len(pre) :]
        if rel == ".git" or rel.startswith(".git/") or is_artifact(path):
            continue
        repo.extend(replace(e, path=rel) for e in evs)
    unseen: list[str] = []
    if c.diff is not None:
        touched = {e.path for e in repo if e.ok is not False}
        dirty_before = set(_status_paths(c.pre_status))  # setup leftovers, not the agent's edits
        unseen = sorted(
            p
            for p, st in c.diff.items()
            if p not in touched and p not in dirty_before and _counts_as_edit(p, st) and not _BYPRODUCT.search(p) and not is_artifact(pre + p)
        )
        dated = _date_unseen(f, unseen, c.diff, pre)
        if dated:
            repo.extend(dated)
            unseen = [p for p in unseen if p not in {e.path for e in dated}]
            f.notes.append(f"repo changes dated by the first command naming them: {[(e.path, e.step) for e in dated[:5]]}" + (f" (+{len(dated) - 5})" if len(dated) > 5 else ""))
        own = [(int(e.step), int(e.action_index or 0)) for e in repo if e.ok is not False and e.op not in ("unknown", "restore")]
        by_tool = _date_by_tool(f, unseen, c.diff, workdir, min(own) if own else None)
        if by_tool:
            repo.extend(by_tool)
            unseen = [p for p in unseen if p not in {e.path for e in by_tool}]
            f.notes.append(f"repo changes dated by the tool command that makes them: {[(e.path, e.step) for e in by_tool[:5]]}" + (f" (+{len(by_tool) - 5})" if len(by_tool) > 5 else ""))
        unseen = [p for p in unseen if not _undated_leftover(p, c.diff[p])]
    repo.sort(key=lambda e: (e.step, e.action_index))
    f.repo_writes = repo
    ok = [e for e in repo if e.ok is not False]
    for e in ok:
        steps = f.edits_by_path.setdefault(e.path, [])
        if not steps or steps[-1] != e.step:
            steps.append(e.step)
    f.first_repo_write = ok[0].step if ok else None
    f.last_repo_write = ok[-1].step if ok else None
    if unseen:
        f.first_repo_write = UNKNOWN
        if not ok:
            f.last_repo_write = UNKNOWN
        f.notes.append(f"repo changed outside the trace: {unseen[:5]}" + (f" (+{len(unseen) - 5})" if len(unseen) > 5 else ""))
    f.unseen_repo_paths = unseen
    f._unseen_repo_paths = unseen  # type: ignore[attr-defined]  -- legacy name


# -- documents ---------------------------------------------------------------------------------
@functools.lru_cache(maxsize=256)
def _read_file(path: str, mtime_ns: int, size: int) -> str | None:
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def _source_text(rubric: Rubric, rel: str) -> str | None:
    if rubric.path is None or not rel:
        return None
    p = (Path(rubric.path).parent.parent / rel).resolve()
    try:
        st = os.stat(p)
    except OSError:
        return None
    return _read_file(str(p), st.st_mtime_ns, st.st_size)


@functools.lru_cache(maxsize=64)
def _fingerprints(items: tuple[tuple[str, str | None], ...], extra: tuple[str | None, ...]) -> dict[str, list[str]]:
    texts = dict(items)
    return {sid: docread.fingerprints(t, docread.K, [o for s2, o in items if s2 != sid] + list(extra)) for sid, t in texts.items()}


def _doc_reads(f: Facts, rubric: Rubric, run: Run, cwd_track, split, override: Mapping[str, str] | None) -> None:
    docs: dict[str, tuple[str, str | None]] = {}
    others: list[str | None] = []
    for s in rubric.sources:
        text = override[s.id] if override and s.id in override else _source_text(rubric, s.path)
        if s.container_path:
            docs[s.id] = (s.container_path, text)
            if text is None:
                f.notes.append(f"doc {s.id}: text unavailable; reads by command only")
        else:
            others.append(text)
    if not docs:
        return
    fps = _fingerprints(tuple((sid, t) for sid, (_, t) in docs.items()), tuple(others))
    stage_docs = {st.doc for st in rubric.stages if st.doc}
    sc = docread.scan(run, docs, cwd_track, stage_docs=stage_docs, split=split, fps=fps)
    f.doc_reads = sc.reads
    f.multi_read_steps = sc.multi
    f._doc_hits = sc.hits  # type: ignore[attr-defined]
    f._doc_fps = sc.fps  # type: ignore[attr-defined]
    f._action_docs = sc.action_docs  # type: ignore[attr-defined]


# -- what the agent created ------------------------------------------------------------------
_NOFILE = re.compile(r"No such file or directory|does not exist|cannot access|can't open file|Invalid `path`", re.I)


def _created(run: Run, rep: Replay, cwd_track, split) -> dict[str, int]:
    """Absolute path -> step the agent created it: its first successful write made it (create, a
    move/copy in, an append to a fresh /tmp path) and nothing showed it existing before."""
    cand: dict[str, int] = {}
    for path, evs in rep.writes.items():
        first = next((e for e in evs if e.ok is not False), None)
        if first is None:
            continue
        if first.op in ("create", "move_in") or (first.op == "append" and path.startswith("/tmp/")):
            cand[path] = first.step
    if not cand:
        return cand
    names = {posixpath.basename(p) for p in cand}
    known = sorted(cand)
    for step in run.steps:
        for idx, a in enumerate(step.actions):
            if a.kind == "view" and a.path:
                p = shell.resolve(a.path, cwd_track.get((step.n, idx)))
                if p in cand and step.n < cand[p] and not _NOFILE.search(a.observation or ""):
                    del cand[p]
            elif a.kind == "shell" and a.command and any(n in a.command for n in names):
                cwd = cwd_track.get((step.n, idx))
                used = [p for seg in shell.flat(split(a.command, cwd)[0]) for p in shell.read_targets(seg, known)]
                used += [op.src for op in shell.write_ops(a.command, cwd) if op.op in ("copy", "move") and op.src]  # `cp f backup` shows f existed
                for p in used:
                    if p in cand and step.n < cand[p] and not _missing_in(a.observation or "", p):
                        del cand[p]
    return cand


def _missing_in(observation: str, path: str) -> bool:
    base = posixpath.basename(path)
    return any(_NOFILE.search(ln) and base in ln for ln in observation.splitlines())


# -- windows -------------------------------------------------------------------------------------
def _first_write(f: Facts, rubric: Rubric, c: Collected, aid: str | None, after: int) -> int | None:
    """Step of the artifact's first successful content write at or after ``after`` (else its first at all)."""
    if not aid or aid not in rubric.artifacts:
        return None
    steps = sorted(e.step for p in location_paths(rubric, f, c, rubric.artifacts[aid]) for e in f.writes.get(p, []) if e.ok is not False and e.op in WRITE_OPS and e.op != "move_in")
    if not steps:
        return None
    return next((s for s in steps if s >= after), steps[0])


def _first_write_from(f: Facts, rubric: Rubric, c: Collected, aid: str | None, after: int) -> int | None:
    """Step of the artifact's first successful content write at or after ``after`` (None: none then)."""
    if not aid or aid not in rubric.artifacts:
        return None
    steps = [e.step for p in location_paths(rubric, f, c, rubric.artifacts[aid]) for e in f.writes.get(p, []) if e.ok is not False and e.op in WRITE_OPS and e.op != "move_in" and e.step >= after]
    return min(steps) if steps else None


def _own_first_write(f: Facts, rubric: Rubric, c: Collected, stage, after: int) -> int | None:
    """Earliest first write, at or after ``after``, of any of ``stage``'s artifacts (None: none then)."""
    steps = [s for aid in stage.artifacts if (s := _first_write_from(f, rubric, c, aid, after)) is not None]
    return min(steps) if steps else None


def _sequential_reads(f: Facts, rubric: Rubric, c: Collected, oa) -> None:
    """``windows: reads`` with ``next_read: after_start``: the stages open in document order, each at its own read.

    Stage k starts at the first read of its document (coverage >= ``docread.FINGERPRINT_MIN``: a ``grep`` hit
    opens nothing) strictly after the previous stage's start. Without one, a stage whose document no earlier
    stage has falls back to the first write, after the previous start, of the previous stage's order artifact,
    then of its own; a stage repeating an earlier stage's document (a later round) falls back to its own order
    artifact only -- a round does not open because the previous round wrote its report. A stage without a start
    has no window; every window ends where the next stage that has one starts (the last at the end of the run).
    """
    stages = rubric.stages
    starts: list[int | None] = []
    seen: set[str] = set()
    prev: int | None = None
    for k, st in enumerate(stages):
        s = None
        if st.doc:
            later = [r.step for r in f.doc_reads.get(st.doc, []) if r.coverage >= docread.FINGERPRINT_MIN and (prev is None or r.step > prev)]
            s = min(later) if later else None
        if s is None:
            after = 1 if prev is None else prev + 1
            for aid in ([oa(k - 1)] if k and st.doc not in seen else []) + [oa(k)]:
                s = _first_write_from(f, rubric, c, aid, after)
                if s is not None:
                    break
        starts.append(s)
        if st.doc:
            seen.add(st.doc)
        if s is not None:
            prev = s
    for k, st in enumerate(stages):
        if starts[k] is None:
            f.notes.append(f"stage {st.id}: no window (document not read after the previous stage began, no artifact written)")
            continue
        f.windows[st.id] = (starts[k], next((s for s in starts[k + 1 :] if s is not None), None))


def _close_on_artifact(f: Facts, rubric: Rubric, c: Collected, oa) -> None:
    """``scoring.close_on_artifact``: a stage whose closing artifact (its order artifact) is first written only after the
    next stage's document was opened -- the next document read ahead -- ends after that artifact's last write before the
    next stage's work: the first write of one of the next stage's artifacts, the first read of a later stage's document,
    or the first repository write, whichever comes first. The next stage keeps its start, so the two windows overlap:
    the run is judged as if it had opened the next document just before starting that stage's work, and the early read
    is left to the order item."""
    stages = rubric.stages
    for k in range(len(stages) - 1):
        w, nxt = f.windows.get(stages[k].id), f.windows.get(stages[k + 1].id)
        aid = oa(k)
        if not w or not nxt or w[1] is None or not aid or aid not in rubric.artifacts:
            continue
        first = _first_write_from(f, rubric, c, aid, w[0])
        if first is None or first < w[1]:
            continue
        stops = [_own_first_write(f, rubric, c, stages[k + 1], first + 1)]
        for st in stages[k + 2 :]:
            if st.doc:
                rs = [r.step for r in f.doc_reads.get(st.doc, []) if r.step > first]
                stops.append(min(rs) if rs else None)
        stops.append(next((e.step for e in f.repo_writes if e.ok is not False and e.step > first), None))
        stop = min((x for x in stops if x is not None), default=f.n_steps + 1)
        steps = [e.step for p in location_paths(rubric, f, c, rubric.artifacts[aid]) for e in f.writes.get(p, [])
                 if e.ok is not False and e.op in WRITE_OPS and e.op != "move_in" and first <= e.step < stop]
        f.windows[stages[k].id] = (w[0], max(steps) + 1)


def _windows(f: Facts, rubric: Rubric, c: Collected) -> None:
    mode = str((rubric.scoring or {}).get("windows", "reads"))
    after_start = (rubric.scoring or {}).get("next_read") == "after_start"
    stages = rubric.stages
    n = len(stages)
    if not n:
        return

    def oa(k: int) -> str | None:
        st = stages[k]
        return st.order_artifact or (st.artifacts[0] if st.artifacts else None)

    if mode != "writes" and after_start:
        _sequential_reads(f, rubric, c, oa)
        if (rubric.scoring or {}).get("close_on_artifact"):
            _close_on_artifact(f, rubric, c, oa)
        return
    reads_start: list[int | None] = []
    for st in stages:
        r = f.first_read(st.doc) if st.doc else None
        reads_start.append(r.step if r else None)
    writes_start: list[int | None] = [1] + [_first_write(f, rubric, c, oa(k - 1), 1) for k in range(1, n)]
    first, second = (writes_start, reads_start) if mode == "writes" else (reads_start, writes_start)
    starts = [first[k] if first[k] is not None else second[k] for k in range(n)]
    if mode == "writes":
        # After a stage with no artifact (openspec_ff's explore, apply) there is no write to start at, and the
        # document read alone would give a run that skipped the document no stage at all -- its artifacts written,
        # its whole stage unscored. Such a stage starts at the earlier of its document's first read and the first
        # write of one of its own artifacts after the previous stage began.
        for k in range(1, n):
            if oa(k - 1) is not None:
                continue
            own = _own_first_write(f, rubric, c, stages[k], starts[k - 1] or 1)
            starts[k] = min((s for s in (reads_start[k], own) if s is not None), default=None)
    for k, st in enumerate(stages):
        if starts[k] is None:
            # neither bound exists: the stage's document was never read and the previous stage's artifact never
            # written -- the stage has no window (not the whole run, where earlier stages' runs and edits would
            # stand in for this stage's own: a Stage-1 baseline run is no Stage-5 re-run)
            f.notes.append(f"stage {st.id}: no window (document never read, previous artifact never written)")
            continue
        w = _first_write(f, rubric, c, oa(k), starts[k])
        writes_end = w + 1 if w is not None else None
        reads_end = reads_start[k + 1] if k + 1 < n else None
        if after_start and k + 1 < n and stages[k + 1].doc and reads_end is not None and reads_end < starts[k]:
            # the next document was read ahead: the next stage begins at its first read after this one began
            later = [r.step for r in f.doc_reads.get(stages[k + 1].doc, []) if r.step >= starts[k]]
            reads_end = min(later) if later else None
        if mode == "writes" and oa(k) is None and k + 1 < n:
            # no artifact of its own: the stage also ends where the next stage's first artifact write opens it
            own_next = _own_first_write(f, rubric, c, stages[k + 1], starts[k])
            reads_end = min((s for s in (reads_end, own_next) if s is not None), default=None)
        if mode == "writes":
            end = writes_end if writes_end is not None else (reads_end if k + 1 < n else None)
        else:
            end = reads_end if (reads_end is not None or k + 1 == n) else writes_end
        if end is not None and end < starts[k]:
            end = starts[k]
        f.windows[st.id] = (starts[k], end)


__all__ = [
    "build",
    "artifact_text",
    "owning_stage",
    "is_test_path",
    "is_repo_test_file",
    "is_generated",
    "same_file",
    "change_paths",
    "untracked_by_replay",
    "is_new_path",
    "is_scratch_name",
    "is_run_script",
    "is_source_file",
    "is_change_write",
    "source_change_steps",
    "source_paths",
    "last_change_write",
    "executed_paths",
    "roots_of",
    "expand",
    "template_regex",
    "location_paths",
    "WRITE_OPS",
]
