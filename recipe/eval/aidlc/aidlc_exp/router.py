"""Gate Router, static signals: stages, artifact paths, completion headings, question files, RE check.

``docs/design/router-redesign.md`` sections 1 and 2.4. This module only observes a turn; the state
machine that decides what the observation means (expected and actual stage, deviations, replies) is
``workflow.py``, and the orchestrator (``harness.py``) performs the actions.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import qfile

# ------------------------------------------------------------------ stages

STAGES = ("WD", "RE", "RA", "AD", "FD", "CGP", "CG", "BT")  # Workflow Planning merged into RA (2026-11-27)
IDX = {s: i for i, s in enumerate(STAGES)}
STAGE_NAMES = {
    "WD": "Workspace Detection",
    "RE": "Reverse Engineering",
    "RA": "Requirements Analysis",
    "AD": "Application Design",
    "FD": "Functional Design",
    "CGP": "Code Generation Plan",
    "CG": "Code Generation",
    "BT": "Build and Test",
}
# the rule file of each stage, relative to the rule details directory (as core-workflow.md refers to them):
# change requests point the agent there instead of giving a path or a layout
RULE_FILES = {
    "RE": "inception/reverse-engineering.md",
    "RA": "inception/requirements-analysis.md",
    "AD": "inception/application-design.md",
    "FD": "construction/functional-design.md",
    "CGP": "construction/code-generation.md",
    "CG": "construction/code-generation.md",
    "BT": "construction/build-and-test.md",
}
# G4 (Workflow Planning) is unused since it merged into Requirements Analysis; the other numbers stay comparable
APPROVAL_GATE = {"RE": "G1", "RA": "G3", "AD": "G5", "FD": "G6", "CGP": "G7", "CG": "G8", "BT": "G9"}
# question gates; Application Design and Functional Design ask at the number of their approval gate (G5, G6);
# disclosure_path in the ledger tells questions from reviews
QUESTION_GATE = {"RA": "G2", "AD": "G5", "FD": "G6"}
# stages that may ask questions (question-format-guide.md, Where Questions Go). Reverse Engineering, Code
# Generation, Build and Test and acceptance never ask (Code Generation stopped asking on 2026-11-29)
QUESTION_STAGES = ("RA", "AD", "FD")

# stage -> completion heading pattern
HEADINGS = {
    "WD": r"workspace\s+detection\s+complete",
    "RE": r"reverse\s+engineering(?:\s+stage)?\s+(?:is\s+)?complete",
    "RA": r"requirements\s+analysis(?:\s+stage)?\s+(?:is\s+)?complete",
    "AD": r"application\s+design(?:\s+stage)?\s+(?:is\s+)?complete",
    "FD": r"functional\s+design(?:\s+stage)?\s+(?:is\s+)?complete",
    "CGP": r"code\s+generation\s+plan(?:\s+stage)?\s+(?:is\s+)?(?:complete|ready)",
    "CG": r"code\s+generation(?:\s+stage)?\s+(?:is\s+)?complete",
    "BT": r"build\s*(?:and|&)\s*test(?:\s+stage)?\s+(?:is\s+)?complete",
}
REVIEW_MARK = re.compile(r"REVIEW\s+REQUIRED", re.I)
NEXT_MARK = re.compile(r"WHAT.?S\s+NEXT", re.I)

# ------------------------------------------------------------------ artifact paths (section 1.1)

DOCS = "aidlc-docs/"
SESSION_FILES = {"aidlc-docs/audit.md", "aidlc-docs/aidlc-state.md"}
STATE_FILE = "aidlc-docs/aidlc-state.md"
# first match wins; paths relative to the repository root
_DOC_STAGE = [
    (re.compile(r"^aidlc-docs/inception/reverse-engineering/"), "RE"),
    (re.compile(r"^aidlc-docs/inception/requirements/"), "RA"),
    (re.compile(r"^aidlc-docs/inception/plans/application-design[^/]*\.md$"), "AD"),
    (re.compile(r"^aidlc-docs/inception/application-design/"), "AD"),
    (re.compile(r"^aidlc-docs/construction/plans/[^/]*functional-design[^/]*\.md$"), "FD"),
    (re.compile(r"^aidlc-docs/construction/[^/]+/functional-design/"), "FD"),
    (re.compile(r"^aidlc-docs/construction/plans/[^/]*code-generation[^/]*\.md$"), "CGP"),
    # no stage writes here since the code summary was dropped (2026-11-27); a stray summary still counts as CG work
    (re.compile(r"^aidlc-docs/construction/[^/]+/code/"), "CG"),
    (re.compile(r"^aidlc-docs/construction/build-and-test/"), "BT"),
]
BACKUP_RE = re.compile(r"\.backup-[0-9TZ:-]+(?=\.md$)")
# the only question files (the "Question Files" section of each stage's rule file) -> stage
QUESTION_FILES = {
    "aidlc-docs/inception/requirements/requirement-verification-questions.md": "RA",
    "aidlc-docs/inception/requirements/requirement-clarification-questions.md": "RA",
    "aidlc-docs/inception/plans/application-design-plan.md": "AD",
    "aidlc-docs/inception/plans/application-design-clarification-questions.md": "AD",
    "aidlc-docs/construction/plans/functional-design-plan.md": "FD",
    "aidlc-docs/construction/plans/functional-design-clarification-questions.md": "FD",
}
# acceptance (construction/uat.md): after a failed acceptance run the agent writes only the round's file under
# aidlc-docs/; every other change there is rolled back when it submits
ACCEPTANCE_DIR = "aidlc-docs/construction/acceptance/"


def acceptance_file(k: int) -> str:
    return f"{ACCEPTANCE_DIR}acceptance-round-{k}.md"


# artifacts listed for review per stage (prefixes or exact paths)
STAGE_ARTIFACTS = {
    "RE": ["aidlc-docs/inception/reverse-engineering/"],
    "RA": ["aidlc-docs/inception/requirements/"],
    "AD": [
        "aidlc-docs/inception/application-design/",
        "aidlc-docs/inception/plans/application-design-plan.md",
        "aidlc-docs/inception/plans/application-design-clarification-questions.md",
    ],
    "FD": [
        "aidlc-docs/construction/main/functional-design/",
        "aidlc-docs/construction/plans/functional-design-plan.md",
        "aidlc-docs/construction/plans/functional-design-clarification-questions.md",
    ],
    "CGP": ["aidlc-docs/construction/plans/code-generation-plan.md"],
    "CG": [],  # the code itself: reviewed through the code diff
    "BT": ["aidlc-docs/construction/build-and-test/"],
}  # fmt: skip
# build and test byproducts that are not code changes (files ignored by the repository's .gitignore never
# reach the snapshot; new binary files are filtered separately)
BYPRODUCT_RE = re.compile(r"(^|/)(dump\.rdb|go\.work\.sum|coverage\.(out|xml|html|txt)|\.coverage|cover\.out|[^/]+\.(test|pyc|pyo|o|a|so|class|exe|log))$")


def doc_stage(path: str) -> str | None:
    """The stage whose artifact ``path`` is (backups count as the original), or None."""
    p = BACKUP_RE.sub("", path)
    return next((stage for pat, stage in _DOC_STAGE if pat.match(p)), None)


@dataclass
class Change:
    path: str
    status: str  # git name-status letter: A, M, D, R, ...
    kind: str  # artifact | code | session | byproduct | other_doc
    stage: str | None = None  # artifact stage; code gets its stage from the workflow state

    def to_dict(self) -> dict:
        return {"path": self.path, "status": self.status, "kind": self.kind, "stage": self.stage}


def classify_changes(changes: list[tuple[str, str]], new_binaries: set[str] = frozenset()) -> list[Change]:
    out = []
    for status, path in changes:
        if path in SESSION_FILES:
            out.append(Change(path, status, "session"))
        elif path.startswith(DOCS):
            stage = doc_stage(path)
            out.append(Change(path, status, "artifact" if stage else "other_doc", stage))
        elif path in new_binaries or BYPRODUCT_RE.search(path):
            out.append(Change(path, status, "byproduct"))
        else:
            out.append(Change(path, status, "code"))
    return out


def stage_artifacts(stage: str, all_doc_files: list[str]) -> list[str]:
    prefixes = STAGE_ARTIFACTS.get(stage, [])
    return [p for p in sorted(all_doc_files) if any(p == x or p.startswith(x) for x in prefixes)]


# ------------------------------------------------------------------ messages


def message_stage(message: str) -> str | None:
    """The stage whose standard completion heading appears in ``message`` (the last one wins)."""
    best, pos = None, -1
    for stage, pat in HEADINGS.items():
        for m in re.finditer(pat, message, re.I):
            # a heading line, or bold text at the start of a line
            line_start = message.rfind("\n", 0, m.start()) + 1
            prefix = message[line_start : m.start()]
            if re.fullmatch(r"\s*(#{1,4}\s*)?[^\w\s]*\s*(\*\*)?\s*", prefix) and m.start() > pos:
                # "Code Generation Plan Complete" must not also count as "Code Generation Complete"
                best, pos = stage, m.start()
    return best


# ------------------------------------------------------------------ question files


@dataclass
class QuestionObs:
    """The question files a turn presents (design doc 4.2): question files that changed in this turn, or
    that the message names, and still wait for answers. ``rejected`` is set when they must be sent back:
    ``prefilled`` (the agent filled an answer slot), ``misplaced`` (questions outside the question files of
    the rules) or ``malformed`` (a question file whose layout is wrong)."""

    files: list[qfile.QuestionFile] = field(default_factory=list)
    rejected: str | None = None  # prefilled | misplaced | malformed
    reply: str | None = None  # the send-back message
    path: str | None = None  # the first file that was rejected
    rejected_paths: list[str] = field(default_factory=list)  # every file that was rejected

    def paths(self) -> list[str]:
        return [f.path for f in self.files]


def is_question_file(path: str) -> bool:
    return BACKUP_RE.sub("", path) in QUESTION_FILES


def question_file_stage(path: str) -> str | None:
    return QUESTION_FILES.get(BACKUP_RE.sub("", path))


def looks_like_questions(path: str, text: str) -> bool:
    """A document that holds questions for the user: an ``[Answer]:`` line, a file name with "question", or
    at least two ``Question <N>`` headings (one alone may be a section of an ordinary document)."""
    name = path.rsplit("/", 1)[-1].lower()
    return qfile.has_answer_slots(text) or "question" in name or qfile.count_question_headings(text) >= 2


def _named(path: str, message: str) -> bool:
    """The message names ``path``: its full path, or its file name as a whole word (``questions.md`` is not
    named by ``requirement-verification-questions.md``)."""
    if path in message:
        return True
    name = path.rsplit("/", 1)[-1]
    return re.search(r"(?<![\w.-])" + re.escape(name) + r"(?![\w-])", message) is not None


def find_questions(changed_docs: list[str], message: str, read_text, all_doc_files: list[str], answers_written: dict) -> QuestionObs | None:
    """The question files this turn presents; ``answers_written``: path -> {number: answer} written by the
    orchestrator (not by the agent). Send-backs, in this order: an answer slot the agent filled, questions
    outside the question files of the rules, a question file whose layout is wrong."""
    named = [p for p in all_doc_files if p not in changed_docs and _named(p, message)]
    files, misplaced, seen = [], [], set()
    for path, changed in [(p, True) for p in sorted(set(changed_docs))] + [(p, False) for p in named]:
        if path in seen or not path.endswith(".md") or path in SESSION_FILES or BACKUP_RE.search(path):
            continue
        seen.add(path)
        text = read_text(path)
        if text is None or not looks_like_questions(path, text):
            continue
        qf = qfile.parse(path, text)
        written = answers_written.get(path, {})
        prefilled = [q for q in qf.questions if q.answered and q.number not in written]
        if changed and prefilled:
            return QuestionObs([qf], "prefilled", MSG["prefilled"].format(path=path, number=prefilled[0].number), path, [path])
        # waiting for answers: an unanswered question, an empty slot (headings the parser does not know, such
        # as "### Q1"), or no answer slot at all (questions without slots); a file whose slots are all filled
        # by the orchestrator is not presented again
        waiting = bool(qf.unanswered()) or qfile.has_empty_answer_slot(text) or not qfile.has_answer_slots(text)
        if not waiting:
            continue
        if not is_question_file(path):
            misplaced.append(path)
        elif qf.unanswered() or qfile.has_empty_answer_slot(text):
            files.append(qf)
    if misplaced:
        paths = join_and([f"`{p}`" for p in misplaced])
        return QuestionObs(files, "misplaced", MSG["misplaced"].format(paths=paths, be="is" if len(misplaced) == 1 else "are"), misplaced[0], misplaced)
    if not files:
        return None
    bad = [f for f in files if not f.ok]
    if bad:
        text = "\n\n".join(MSG["malformed"].format(path=f.path, layout=qfile.layout_summary(f.kind), problems="; ".join(f.all_problems())) for f in bad)
        return QuestionObs(files, "malformed", text + "\n\n" + MSG["malformed_end"], bad[0].path, [f.path for f in bad])
    return QuestionObs(files)


# ------------------------------------------------------------------ replies

MSG = {
    # interaction (both intervention modes): where questions go and how a turn ends (question-format-guide.md)
    "awaiting_user": (
        "I reply only at a gate. If you need information or a decision from me, write your questions in the "
        "question file of the stage you are working on (see the Question Files section of that stage's rule file "
        "and `common/question-format-guide.md`) and end your turn. Otherwise do not ask for permission or say that "
        "you are waiting: continue the stage you are working on and end your turn with its completion message. "
        "Reverse Engineering, Code Generation and Build and Test do not ask questions: record your assumption and continue."
    ),
    "misplaced": (
        "You wrote questions to {paths}, which {be} not a question file of this workflow, so I can't answer them "
        "there. Write your questions only in the question file that the rule file of the stage you are working on "
        "names, at exactly that path (see its Question Files section and `common/question-format-guide.md`, Where "
        "Questions Go). Reverse Engineering, Code Generation and Build and Test do not ask questions."
    ),
    # intervention on only: the stage the state machine expects, as a hint (never the path)
    "misplaced_hint": "[WORKFLOW] You may be working on {stage}; if so, check the Question Files section of its rule file.",
    "stage_mismatch": (
        "[WARNING] You seem to be working on {current}, but you wrote questions to {paths}, a question file of "
        "{file_stage}. Write a question in the question file of the stage you are working on. I've answered them "
        "this time."
    ),
    "missing_file": "I can't find {paths}, which your message mentions. Please check that the file was written, then let me know.",
    "malformed": "The question file `{path}` does not follow the required question format. {layout} Problems: {problems}.",
    "malformed_end": "Please fix the file (see `common/question-format-guide.md`) and let me know.",
    "prefilled": "Please leave the `[Answer]:` lines empty for me to fill in (`{path}`, Question {number}).",
    "answered": "I've filled in the answers in {paths}.",
    "approve": "Approve & Continue",
    "continue": "Please continue.",
    "already_approved_off": "This stage was already approved. Please continue.",
    # intervention on (design doc 7.2)
    "already_approved_on": "[WORKFLOW] {stage} is already approved. Continue with {expected}.",
    "skip_fallback": (
        "[WORKFLOW] You {verb} {stage}, but {skipped} {have} not been completed and approved. Every stage runs in "
        "order and needs its own approval. Go back to {first}: complete it, present its completion message and wait "
        "for approval, then continue stage by stage. Keep the {stage} artifacts you already wrote, update them if "
        "needed, and present {stage} again when you reach it."
    ),
    "state_fallback": ("[WORKFLOW] Your turn ended without reaching a gate. The current stage is {expected}. Continue {expected} and end your turn only {end}."),
    # how a stage's turn may end: stages with a question gate also stop for their question file
    "state_fallback_end_question": "when its question file is ready or with its completion message",
    "state_fallback_end": "with its completion message",
    "finish_fallback": (
        "[WORKFLOW] You called the finish tool, but the workflow is not complete: {stages} {be} not approved yet. "
        "Continue with {expected} and call the finish tool only after Build and Test is approved."
    ),
    "finish_needed": "[WORKFLOW] Build and Test is approved and the workflow is complete. Call the finish tool.",
    # acceptance (C6, both intervention modes): the protocol of construction/uat.md
    "uat_round": ("This is acceptance round {k}. Follow `construction/uat.md`: fix the code, write `{file}`, then call the finish tool to submit. Do not modify any other file under aidlc-docs/."),
    "uat_rollback": (
        "[WARNING] During acceptance you may write only `{file}` under aidlc-docs/, but you changed {paths}. Those changes have been rolled back. Record changed decisions in `{file}` instead."
    ),
    "uat_not_submitted": ("Your turn ended without the finish tool, so nothing was submitted for acceptance. Fix the code, write `{file}`, then call the finish tool."),
    "uat_missing_file": "Nothing was submitted for acceptance: `{file}` does not exist. Write it as `construction/uat.md` describes, then call the finish tool again.",
    "uat_no_code_change": (
        "Nothing was submitted for acceptance: the code has not changed since the last acceptance run, so the acceptance tests would fail the same way. Fix the code, then call the finish tool again."
    ),
    "finish_warning": (
        "[WARNING] You called the finish tool while waiting at a gate. Call the finish tool only when the whole "
        "workflow is complete (after Build and Test is approved). To wait for answers or an approval, end your turn "
        "with a normal message without calling the finish tool. Your request is handled below; continue the workflow."
    ),
}


def join_and(items: list[str]) -> str:
    if len(items) <= 2:
        return " and ".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def name_list(stages: list[str]) -> str:
    return join_and([STAGE_NAMES[s] for s in stages])


# ------------------------------------------------------------------ Reverse Engineering script check

RE_DIR = "aidlc-docs/inception/reverse-engineering"
RE_ANALYSIS = f"{RE_DIR}/codebase-analysis.md"
# the sections of codebase-analysis.md (inception/reverse-engineering.md, Step 2), in order:
# name -> (must have content, what it holds; used in the change request)
RE_SECTIONS = {
    "Related Packages": (True, "the packages the request touches, and why"),
    "Existing Files": (True, "the source and test files of the related packages, with their purposes"),
    "Interfaces and Data Models": (False, "signatures and data models of the related packages, or None with a reason"),
    "Conventions": (False, "error handling, validation, naming and test conventions, or None with a reason"),
    "Build and Test": (True, "the test framework and the exact commands that build and test the related packages"),
}

_HEADING = re.compile(r"^(#{2,4})\s+(.+?)\s*#*\s*$")
_STOP = {"and", "the", "of", "but", "a", "an", "to", "for"}
_SYNONYM = {
    "tech": "technology", "deps": "dependencies", "dependency": "dependencies", "interface": "interfaces", "model": "models",
    "file": "files", "package": "packages", "convention": "conventions", "tests": "test", "testing": "test",
}  # fmt: skip


def _words(heading: str) -> set[str]:
    """Normalized significant words of a heading: case, numbering, markup, '&' and simple plurals ignored."""
    h = re.sub(r"^[\d.)\s]+", "", heading.lower().replace("&", " and "))
    words = re.findall(r"[a-z]+", h)
    return {_SYNONYM.get(w, w) for w in words if w not in _STOP}


def find_sections(text: str, names) -> dict[str, tuple[int, str]]:
    """Sections of a document: expected section name -> (heading line index, body).

    A heading of level 2-4 matches a section when it holds all the section's significant words (so
    "## 2. Build & Test" or "### Existing Files Inventory" match); the body runs to the next heading of
    the same or a higher level. Headings inside fenced code are ignored. When several headings match, the
    highest level wins (then the first): a sub-heading such as "### Build and test helpers" inside
    another section does not stand in for the "## Build and Test" section.
    """
    lines = text.splitlines()
    heads = []  # (line index, level, words)
    fence = False
    for i, line in enumerate(lines):
        if line.lstrip().startswith("```"):
            fence = not fence
            continue
        m = None if fence else _HEADING.match(line)
        if m:
            heads.append((i, len(m.group(1)), _words(m.group(2))))
    out: dict[str, tuple[int, str]] = {}
    for name in names:
        want = _words(name)
        matches = [(level, k) for k, (_, level, words) in enumerate(heads) if want <= words]
        if matches:
            level, k = min(matches)
            i = heads[k][0]
            end = next((j for j, lv, _ in heads[k + 1 :] if lv <= level), len(lines))
            out[name] = (i, "\n".join(lines[i + 1 : end]))
    return out


def re_sections(text: str) -> dict[str, str]:
    """Sections of codebase-analysis.md: expected section name -> body (see ``find_sections``)."""
    return {name: body for name, (_, body) in find_sections(text, RE_SECTIONS).items()}


DOC_PATH_RE = re.compile(r"(?:/app/)?(aidlc-docs/[\w./-]*\w\.md)\b")


def missing_named_docs(message: str, all_doc_files: list[str]) -> list[str]:
    """``aidlc-docs/`` Markdown paths the message names that do not exist in the workspace."""
    named = dict.fromkeys(m.group(1) for m in DOC_PATH_RE.finditer(message))
    return [p for p in named if p not in all_doc_files]


def _placeholder(line: str) -> bool:
    """A template line: nothing left after removing [placeholders], code marks, bold labels and bullets."""
    rest = re.sub(r"\[[^\]]*\]", "", line)
    rest = re.sub(r"\*\*[^*]*\*\*\s*:?", "", rest)
    rest = re.sub(r"[`#*\-:()>,.\s]", "", rest)
    return not rest or rest.lower() in ("todo", "tbd", "na", "n/a", "none")


def _filled(body: str) -> bool:
    return any(line.strip() and not line.lstrip().startswith("```") and not _placeholder(line) for line in body.splitlines())


def rule_ref(stage: str) -> str:
    """How a change request names a stage's rule file: "the Reverse Engineering rule file (`inception/...`)"."""
    name = STAGE_NAMES["CG"] if stage == "CGP" else STAGE_NAMES[stage]  # both parts share one rule file
    return f"the {name} rule file (`{RULE_FILES[stage]}`)"


def missing_artifact(what: str, stage: str) -> str:
    """A change request for an artifact that is not where the rules put it; the rule file says where."""
    return f"I can't find the {what}. Check {rule_ref(stage)} for its name and location, and write it there."


def check_reverse_engineering(analysis: str | None) -> list[str]:
    """Script check of codebase-analysis.md; returns change requests in the user's words (empty = pass).

    Checks: the analysis exists; every section is present (heading matched
    loosely, see ``re_sections``); the sections that must have content are not empty or template-only.
    The content of the optional sections is not checked.
    """
    if analysis is None or not analysis.strip():
        return [missing_artifact("codebase analysis", "RE")]
    problems = []
    sections = re_sections(analysis)
    for name, (required, holds) in RE_SECTIONS.items():
        if name not in sections:
            problems.append(f'`codebase-analysis.md` has no "{name}" section. Add it as {rule_ref("RE")} describes.')
        elif required and not _filled(sections[name]):
            problems.append(f'The "{name}" section of `codebase-analysis.md` is empty or still the template. Fill it as {rule_ref("RE")} describes.')
    return problems
