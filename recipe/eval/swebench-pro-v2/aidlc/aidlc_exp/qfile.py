"""Question files: parse, format check (Gate Router, design doc section 7) and answer writing.

A question file is any markdown file under ``aidlc-docs/`` that holds ``[Answer]:`` lines. Its kind follows
from its file name (``file_kind``), and each kind has one fixed layout (``common/question-format-guide.md``): a
question heading sits one level below the heading that contains it.

- ``questions``: any other file, a stand-alone question file such as Requirements Analysis'
  ``requirement-verification-questions.md``. Questions are ``## Question <N>``.
- ``plan``: a stage plan ``*-plan.md`` that embeds its questions (Application Design, Functional
  Design). Questions are ``### Question <N>`` inside a ``## Questions`` section (any level-2 heading with
  the word "Questions", e.g. ``## Design Questions``).
- ``clarification``: a ``*-clarification-questions.md`` file with the follow-ups to earlier answers.
  Each ``## Contradiction <N>: ...`` or ``## Ambiguity <N>: ...`` section explains the problem and
  holds one or more ``### Clarification Question <N>``. A clarification question's text includes its
  section, since the question alone ("Which should apply?") does not say what it is about.

One file holds one kind of question, so a question number is unique within its file. Every question:
- a whole number, unique in the file
- at least 2 meaningful options lettered from ``A`` in order
- the LAST option contains "Other"; its letter is not fixed (``X) Other`` in the template, the next
  letter in the guide's own examples)
- exactly one ``[Answer]:`` line after the options

A question's block runs from its heading to the next heading of the same or a higher level, so
sub-headings inside a question stay with it. Lines inside fenced code blocks are ignored.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass, field

OPTION_RE = re.compile(r"^\s*(?:[-*]\s+)?(?:\*\*)?([A-Z])(?:\*\*)?\s*[\)\.:](?:\*\*)?\s+(.*\S)")
ANSWER_RE = re.compile(r"^(\s*(?:[-*]\s+)?(?:\*\*)?\[Answer\]:(?:\*\*)?)(.*)$")
HEADING_RE = re.compile(r"^ {0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
# "Question 3", "Question 3: title", "Design Question 3 - title", "Question 2b", "Question A"
QHEAD_RE = re.compile(r"^(?:(?P<label>[A-Za-z][\w-]*)\s+)?Question\s+(?P<num>[^\s:.)]+)(?:[\s:.)].*)?$", re.I)
# the plan's question section: "## Questions" in the rules; "## Design Questions" and the like are accepted
QUESTIONS_SECTION_RE = re.compile(r"\bQuestions\b", re.I)
ISSUE_RE = re.compile(r"^(Contradiction|Ambiguity)\s+\d+\b", re.I)

KINDS = ("questions", "plan", "clarification")
# kind -> (question heading level, label before "Question", the section that must contain the question)
LAYOUT = {
    "questions": (2, "", None),
    "plan": (3, "", "a '## Questions' section"),
    "clarification": (3, "Clarification", "a '## Contradiction <N>: ...' or '## Ambiguity <N>: ...' section"),
}


def file_kind(path: str) -> str:
    name = path.rsplit("/", 1)[-1].lower()
    if name.endswith("clarification-questions.md"):
        return "clarification"
    if name.endswith("-plan.md"):
        return "plan"
    return "questions"


def expected_heading(kind: str, number: int | str = 1) -> str:
    level, label, _ = LAYOUT[kind]
    return f"{'#' * level} {label + ' ' if label else ''}Question {number}"


@dataclass
class Question:
    number: int
    start_line: int
    text: str
    option_letters: list[str] = field(default_factory=list)
    other_letter: str | None = None
    answer_line: int | None = None
    answer_text: str = ""
    problems: list[str] = field(default_factory=list)
    kind: str = "questions"
    heading: str = ""

    @property
    def answered(self) -> bool:
        return bool(self.answer_text.strip())

    @property
    def label(self) -> str:
        """How the question is referred to: "Question 3", "Clarification Question 3", or its heading."""
        if self.number < 0:  # not a whole number ("Question 2b"): the heading as written
            return self.heading
        prefix = LAYOUT[self.kind][1]
        return f"{prefix + ' ' if prefix else ''}Question {self.number}"


@dataclass
class QuestionFile:
    path: str
    sha256: str
    questions: list[Question]
    problems: list[str]
    kind: str = "questions"

    @property
    def ok(self) -> bool:
        return not self.problems and all(not q.problems for q in self.questions)

    def first_problem(self) -> str:
        if self.problems:
            return self.problems[0]
        for q in self.questions:
            if q.problems:
                # heading problems quote the heading themselves
                return q.problems[0] if q.problems[0].startswith("heading '") else f"{q.label}: {q.problems[0]}"
        return ""

    def all_problems(self, limit: int = 5) -> list[str]:
        """Every problem of the file (at most ``limit``), each naming its question."""
        out = list(self.problems)
        for q in self.questions:
            out += [p if p.startswith("heading '") else f"{q.label}: {p}" for p in q.problems]
        return out[:limit] + ([f"and {len(out) - limit} more"] if len(out) > limit else [])

    def unanswered(self) -> list[int]:
        return [q.number for q in self.questions if not q.answered]

    def get(self, number: int) -> Question | None:
        return next((q for q in self.questions if q.number == number), None)

    def to_dict(self) -> dict:
        return {"path": self.path, "kind": self.kind, "sha256": self.sha256, "problems": self.problems, "questions": [asdict(q) for q in self.questions]}


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _unfenced(lines: list[str]) -> list[bool]:
    """For each line: True when it is outside fenced code (the fence lines themselves count as fenced)."""
    out, fence = [], None
    for line in lines:
        if fence is None:
            m = FENCE_RE.match(line)
            if m:
                fence = m.group(1)
            out.append(not m)
        else:
            s = line.strip()
            if s.startswith(fence) and not s.strip(fence[0]):
                fence = None
            out.append(False)
    return out


def _answer_lines(lines: list[str], free: list[bool]) -> list[int]:
    return [i for i, line in enumerate(lines) if free[i] and ANSWER_RE.match(line)]


def has_answer_slots(text: str) -> bool:
    lines = text.splitlines()
    return bool(_answer_lines(lines, _unfenced(lines)))


def has_empty_answer_slot(text: str) -> bool:
    lines = text.splitlines()
    return any(not ANSWER_RE.match(lines[i]).group(2).strip() for i in _answer_lines(lines, _unfenced(lines)))


LAYOUT_SUMMARY = {
    "questions": "In a question file each question is a '## Question <N>' heading under the file title",
    "plan": "In a plan the questions go in a '## Questions' section, each as a '### Question <N>' heading",
    "clarification": ("In a clarification file each '### Clarification Question <N>' sits in a '## Contradiction <N>: ...' or '## Ambiguity <N>: ...' section that explains the problem"),
}


def layout_summary(kind: str) -> str:
    """The layout a question file of ``kind`` must have, in one sentence (for a send-back message)."""
    return LAYOUT_SUMMARY[kind] + ", with options A), B), ... ending with an 'Other' option and one empty '[Answer]:' line after the options."


def count_question_headings(text: str) -> int:
    """Headings (outside fenced code) whose text is a question heading such as 'Question 3' or 'Clarification Question 1'."""
    lines = text.splitlines()
    free = _unfenced(lines)
    n = 0
    for i, line in enumerate(lines):
        m = HEADING_RE.match(line) if free[i] else None
        if m and QHEAD_RE.match(_heading_text(m.group(2))):
            n += 1
    return n


def _heading_text(raw: str) -> str:
    return raw.replace("**", "").replace("__", "").strip()


def _no_questions_problem(kind: str) -> str:
    if kind == "plan":
        return "no questions found; put them in a '## Questions' section as '### Question 1', '### Question 2', ..."
    if kind == "clarification":
        return "no '### Clarification Question <N>' headings found; put each one in a '## Contradiction <N>: ...' or '## Ambiguity <N>: ...' section that explains the problem"
    return "no '## Question <N>' headings found; number each question with a heading such as '## Question 1', '## Question 2'"


def parse(path: str, text: str) -> QuestionFile:
    kind = file_kind(path)
    want_level, want_label, container = LAYOUT[kind]
    lines = text.splitlines()
    free = _unfenced(lines)
    headings = []  # (line, level, text), outside fenced code
    for i, line in enumerate(lines):
        m = HEADING_RE.match(line) if free[i] else None
        if m:
            headings.append((i, len(m.group(1)), _heading_text(m.group(2))))
    answer_lines = _answer_lines(lines, free)
    qheads = [(k, m) for k, (_, _, t) in enumerate(headings) if (m := QHEAD_RE.match(t))]
    if not qheads:
        return QuestionFile(path, sha256(text), [], [_no_questions_problem(kind)], kind)

    def block_end(k: int) -> int:
        level = headings[k][1]
        return next((i for i, lv, _ in headings[k + 1 :] if lv <= level), len(lines))

    def parent(k: int) -> int | None:
        """Index of the nearest heading above ``k`` with a higher level."""
        level = headings[k][1]
        return next((j for j in range(k - 1, -1, -1) if headings[j][1] < level), None)

    # numbers of the questions of this file's kind (a misplaced kind is reported on its own heading)
    whole = [int(m.group("num")) for _, m in qheads if m.group("num").isdigit() and (m.group("label") or "").lower() == want_label.lower()]
    questions: list[Question] = []
    covered: set[int] = set()
    for k, m in qheads:
        start, level, head = headings[k]
        end = block_end(k)
        covered.update(range(start, end))
        num, label = m.group("num"), (m.group("label") or "")
        # a heading with a number that is not whole ("Question 2b") still gets a distinct number for the report
        number = int(num) if num.isdigit() else -(len(questions) + 1)
        q = Question(number=number, start_line=start, text="\n".join(lines[start:end]).strip(), kind=kind, heading=head)
        # heading: label, number, level, containing section (the first problem found is reported)
        if label.lower() != want_label.lower():
            if label.lower() == "clarification":
                q.problems.append(f"heading '{head}': clarification questions go in a separate file whose name ends with '-clarification-questions.md', next to this one")
            else:
                q.problems.append(f"heading '{head}': write it as '{expected_heading(kind, num if num.isdigit() else '<N>')}'")
        elif not num.isdigit():
            q.problems.append(f"heading '{head}': question numbers must be whole numbers; give a follow-on question its own number ('{expected_heading(kind, max(whole or [0]) + 1)}')")
        elif level != want_level:
            inside = f" inside {container}" if container else ""
            q.problems.append(f"heading '{head}': use '{expected_heading(kind, num)}' (heading level {want_level}){inside}")
        elif container:
            p = parent(k)
            pattern = QUESTIONS_SECTION_RE if kind == "plan" else ISSUE_RE
            if p is None or headings[p][1] != 2 or not pattern.search(headings[p][2]):
                q.problems.append(f"'{expected_heading(kind, num)}' must be inside {container}")
            elif kind == "clarification":
                # the section says what the question resolves: part of the question's text
                q.text = "\n".join(lines[headings[p][0] : start]).strip() + "\n\n" + q.text
        # answer slot and options
        answer_idx = [i for i in answer_lines if start <= i < end]
        option_rows = []
        for j in range(start + 1, end):
            if answer_idx and j >= answer_idx[0]:
                break
            om = OPTION_RE.match(lines[j]) if free[j] else None
            if om:
                option_rows.append((om.group(1), om.group(2)))
        q.option_letters = [letter for letter, _ in option_rows]
        if len(answer_idx) != 1:
            q.problems.append(f"expected exactly one [Answer]: line, found {len(answer_idx)}")
        else:
            q.answer_line = answer_idx[0]
            q.answer_text = ANSWER_RE.match(lines[q.answer_line]).group(2).strip()
        letters = q.option_letters
        if len(letters) >= 2 and letters[-1] == "X" and "other" in option_rows[-1][1].lower():
            letters = letters[:-1]  # the template's literal "X) Other" is accepted
        else:
            letters = letters[:-1] if letters else letters
        expected = [chr(ord("A") + i) for i in range(len(letters))]
        if len(q.option_letters) < 3:
            q.problems.append("needs at least 2 meaningful options plus a final 'Other' option, lettered from A")
        elif letters != expected or (q.option_letters[-1] != "X" and q.option_letters[-1] != chr(ord("A") + len(letters))):
            q.problems.append(f"options must be lettered A, B, C, ... in order (found {', '.join(q.option_letters)})")
        if option_rows:
            last_letter, last_text = option_rows[-1]
            if "other" in last_text.lower():
                q.other_letter = last_letter
            else:
                q.problems.append("the last option must be 'Other (please describe after [Answer]: tag below)'")
        questions.append(q)

    problems: list[str] = []
    stray = [i for i in answer_lines if i not in covered]
    if stray:
        problems.append(f"an [Answer]: line (line {stray[0] + 1}) is outside every '{expected_heading(kind, '<N>')}' block")
    if len(set(whole)) != len(whole):
        problems.append("question numbers are not unique")
    if kind == "clarification":
        qlines = [headings[k][0] for k, _ in qheads]
        for k, (i, level, head) in enumerate(headings):
            if level == 2 and ISSUE_RE.match(head) and not any(i < x < block_end(k) for x in qlines):
                problems.append(f"section '{head}' has no '### Clarification Question <N>'")
    return QuestionFile(path, sha256(text), questions, problems, kind)


def write_answers(text: str, snapshot: QuestionFile, answers: dict[int, str]) -> str:
    """Fill the answer slots of ``snapshot`` (parsed from ``text``) with ``answers`` {number: answer}."""
    if sha256(text) != snapshot.sha256:
        raise ValueError(f"{snapshot.path} changed since it was parsed")
    lines = text.splitlines()
    for number, answer in answers.items():
        q = snapshot.get(number)
        if q is None or q.answer_line is None:
            raise ValueError(f"{snapshot.path}: no answer slot for question {number}")
        prefix = ANSWER_RE.match(lines[q.answer_line]).group(1)
        lines[q.answer_line] = f"{prefix} {answer}"
    return "\n".join(lines) + ("\n" if text.endswith("\n") else "")


def format_answer(choice: str, text: str, other_letter: str | None) -> str:
    """``C`` for a plain choice, ``C - <text>`` for the Other option or an annotated choice."""
    text = (text or "").strip()
    if not text:
        return choice
    return f"{choice} - {text}"
