"""Question files: parse, format check (Gate Router, design doc section 7) and answer writing.

A question file is any markdown file under ``aidlc-docs/`` that holds ``[Answer]:`` lines: the
``*-questions.md`` files of Requirements Analysis and the plan files of Application Design and
Functional Design, which embed their questions (AI-DLC v1 ``application-design.md`` Step 5,
``functional-design.md`` Step 4).

Format (from AI-DLC ``common/question-format-guide.md``):
- each question starts with a ``## Question <N>`` heading (2 to 4 ``#`` are accepted); numbers unique
- at least 2 meaningful options lettered from ``A`` in order
- the LAST option contains "Other"; its letter is not fixed (``X) Other`` in the template, the next
  letter in the guide's own examples)
- exactly one ``[Answer]:`` line after the options
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass, field

QUESTION_RE = re.compile(r"^\s{0,3}#{2,4}\s*Question\s+(\d+)\b.*$", re.I)
OPTION_RE = re.compile(r"^\s*(?:[-*]\s+)?(?:\*\*)?([A-Z])(?:\*\*)?\s*[\)\.:](?:\*\*)?\s+(.*\S)")
ANSWER_RE = re.compile(r"^(\s*(?:[-*]\s+)?(?:\*\*)?\[Answer\]:(?:\*\*)?)(.*)$")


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

    @property
    def answered(self) -> bool:
        return bool(self.answer_text.strip())


@dataclass
class QuestionFile:
    path: str
    sha256: str
    questions: list[Question]
    problems: list[str]

    @property
    def ok(self) -> bool:
        return not self.problems and all(not q.problems for q in self.questions)

    def first_problem(self) -> str:
        if self.problems:
            return self.problems[0]
        for q in self.questions:
            if q.problems:
                return f"Question {q.number}: {q.problems[0]}"
        return ""

    def unanswered(self) -> list[int]:
        return [q.number for q in self.questions if not q.answered]

    def get(self, number: int) -> Question | None:
        return next((q for q in self.questions if q.number == number), None)

    def to_dict(self) -> dict:
        return {"path": self.path, "sha256": self.sha256, "problems": self.problems, "questions": [asdict(q) for q in self.questions]}


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def has_answer_slots(text: str) -> bool:
    return any(ANSWER_RE.match(line) for line in text.splitlines())


def has_empty_answer_slot(text: str) -> bool:
    return any((m := ANSWER_RE.match(line)) and not m.group(2).strip() for line in text.splitlines())


def parse(path: str, text: str) -> QuestionFile:
    lines = text.splitlines()
    heads = [(i, int(m.group(1))) for i, line in enumerate(lines) if (m := QUESTION_RE.match(line))]
    problems: list[str] = []
    answer_lines_total = [i for i, line in enumerate(lines) if ANSWER_RE.match(line)]
    if not heads:
        problems.append("no '## Question <N>' headings found; number each question with a heading such as '## Question 1', '## Question 2'")
        return QuestionFile(path, sha256(text), [], problems)
    first_head = heads[0][0]
    stray = [i for i in answer_lines_total if i < first_head]
    if stray:
        problems.append("an [Answer]: line appears before the first '## Question <N>' heading")
    numbers = [n for _, n in heads]
    if len(set(numbers)) != len(numbers):
        problems.append("question numbers are not unique")
    questions: list[Question] = []
    for k, (start, number) in enumerate(heads):
        end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        block = lines[start:end]
        q = Question(number=number, start_line=start, text="\n".join(block).strip())
        answer_idx = [start + j for j, line in enumerate(block) if ANSWER_RE.match(line)]
        option_rows = []
        for j, line in enumerate(block[1:], start=1):
            if answer_idx and start + j >= answer_idx[0]:
                break
            m = OPTION_RE.match(line)
            if m:
                option_rows.append((m.group(1), m.group(2)))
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
    return QuestionFile(path, sha256(text), questions, problems)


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
