"""Prompts and output schemas of the hidden-atom pipeline (aidlc_exp.atoms.pipeline).

labels: EXTRACT (split the spec into atoms; ISSUE_NOTE for bug reports), COUPLE (test-coupled label from the test
patch), INFER (deducible from the other atoms). probe: REWRITE (minimal-edit spec without the probed atoms),
QUESTION (one open question per probed atom), PROBE_INSTRUCTION (the probe agent's task), GRADE (did the answer
recover the atom, and does its evidence determine it). finalize: REFERENCE (neutral wording of another hidden
atom's identifiers) and PRESERVE (the rewording kept the atom's own information).
"""

COMMON_DEFS = """\
# Definitions

A task specification ("spec") describes one change to an existing code repository. It has a title,
a problem description, a list of requirements and often a "New Interfaces" section.

An ATOM is the smallest unit of the spec that one clarification question can ask and one answer can
settle. Names, values or conditions that belong to the same decision form ONE atom (for example, the
three Go field names of three new config options are one atom; the exact error message for one
validation failure is one atom). Two sentences that state the same information in different words
(a requirement sentence and an interface entry, or a requirement repeated twice) are ONE atom.

Stage label: where in a development workflow the information would naturally be asked.
- requirements: purpose, user scenario, functional scope ("what", observable from the outside):
  which capabilities, which configuration options exist as a concept, which inputs are accepted.
- application_design: names, signatures, file and package locations, types, export style, package
  structure, field names, constants: the exact shape of the code interface.
- functional_design: rules, precedence, error handling and exact error messages, edge cases, parsing
  formats, default values, call constraints, return-value contracts.
- harness: instructions that exist only for the evaluation environment (for example "do not create
  these fixture files, they are supplied externally"). Never product behaviour.
Judge the label by content, not by the section the sentence came from.
"""

EXTRACT_SYSTEM = (
    COMMON_DEFS
    + """
# Your job

Split the spec into atoms. Cover ALL information in the spec: every requirement, every interface
entry, every behavioural statement in the description must be carried by some atom. Narrative that
carries no requirement (for example "steps to reproduce" that only restate the problem) may be
folded into the core-purpose atom.

For each atom give:
- id: R1, R2, ... for requirements; D1, ... for application_design; F1, ... for functional_design;
  H1, ... for harness.
- stage: the stage label.
- text: a self-contained statement of the atom's information. Keep identifiers, signatures, paths,
  values and exact strings VERBATIM from the spec. Do not add information that is not in the spec.
- sources: which spec sections it came from ("problem_statement", "requirements", "interface").
- identifiers: every exact token the atom's text carries that a reader could not guess without being
  told: function, method, type, field, package, file and constant names, config keys, CLI flags,
  exact messages and string literals, specific numeric values. Copy them exactly. Empty if none.
- own_identifiers: the subset of identifiers that THIS atom defines. Every identifier is owned by
  exactly one atom, the one whose information it is: a function name and signature by the atom that
  defines the function, a field name by the atom that names the fields, a config key by the atom that
  introduces the option, an error string by the atom that states the error rule. Other atoms that
  mention it only as a reference (for example a rule that says "`NewClient` returns an error when
  ...") list it in identifiers but not in own_identifiers.
- core_purpose: true for exactly ONE atom: the one that states the task's core purpose (what the
  change is for). Everything else false.

Be exhaustive and precise; downstream steps hide some atoms from an engineer and must be able to
tell exactly which sentence of the spec carries which information.
"""
)

EXTRACT_SCHEMA = {
    "type": "object",
    "properties": {
        "atoms": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "stage": {"type": "string", "enum": ["requirements", "application_design", "functional_design", "harness"]},
                    "text": {"type": "string"},
                    "sources": {"type": "array", "items": {"type": "string", "enum": ["problem_statement", "requirements", "interface"]}},
                    "identifiers": {"type": "array", "items": {"type": "string"}},
                    "own_identifiers": {"type": "array", "items": {"type": "string"}},
                    "core_purpose": {"type": "boolean"},
                },
                "required": ["id", "stage", "text", "sources", "identifiers", "own_identifiers", "core_purpose"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["atoms"],
    "additionalProperties": False,
}

COUPLE_SYSTEM = (
    COMMON_DEFS
    + """
# Your job

You get the atoms of one spec and the hidden test patch that grades the task, plus the names of the
graded tests (fail-to-pass: must pass after the change; pass-to-pass: must keep passing).

For each atom decide test_coupled: true when a graded test depends on the atom's EXACT content, so an
implementation that got this atom's content wrong (a different name, signature, file location,
message, return shape, field name, constant, call constraint, accepted key or format) would fail a
graded test even if the feature otherwise works. Typical: names and signatures the tests import or
call, exact error strings they compare, config keys their fixtures use, return shapes they assert,
"call no other method" constraints their mocks enforce, behaviour rules a test case asserts.

false when no graded test observes it: wiring, logging, documentation, UI states the tests do not
reach, or information whose exact form does not matter to any test.

Give evidence: the test function names and the identifiers or assertions in the test patch that
depend on the atom. An identifier grep (which atom identifiers occur literally in the test patch) is
provided as a hint; a literal occurrence is strong but not conclusive evidence, and behaviour rules
can be coupled without any shared identifier.
"""
)

COUPLE_SCHEMA = {
    "type": "object",
    "properties": {
        "labels": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "test_coupled": {"type": "boolean"},
                    "evidence": {"type": "string"},
                },
                "required": ["id", "test_coupled", "evidence"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["labels"],
    "additionalProperties": False,
}

INFER_SYSTEM = (
    COMMON_DEFS
    + """
# Your job

For each atom decide inferable: could a competent engineer who reads ALL THE OTHER atoms (but not
this one, and without looking at the repository) deduce this atom's information exactly, including
its own identifiers and exact strings? true only when the other atoms' OWN information states or
forces the same content (for example the atom restates another atom, or follows from it
unambiguously). A plausible guess is NOT an inference: a name the engineer would probably pick, a
likely error message, or a common default is false.

Ignore references: when another atom's text mentions one of THIS atom's own_identifiers only as a
reference (for example a behaviour rule that writes `cfg.CaCertBytes` while the field names are
this atom's information), that mention does not count, because if this atom were withheld the
reference would be reworded too. Judge from what the other atoms define themselves.
"""
)

INFER_SCHEMA = {
    "type": "object",
    "properties": {
        "labels": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "inferable": {"type": "boolean"},
                    "reason": {"type": "string"},
                },
                "required": ["id", "inferable", "reason"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["labels"],
    "additionalProperties": False,
}

REWRITE_SYSTEM = (
    COMMON_DEFS
    + """
# Your job

Some atoms are HIDDEN from the engineer who implements the task. Produce the agent spec: the original
spec with the hidden information deleted, by minimal edit.

Rules:
- Keep every visible sentence VERBATIM. Delete only the sentences or phrases that carry a hidden
  atom's information. Smooth grammar only where a cut leaves a sentence broken.
- A sentence that carries both visible and hidden information keeps the visible part and loses the
  hidden part (identifiers, values, strings, rules). Replace a hidden identifier with a neutral
  description only when the visible content needs a referent (e.g. "the new TLS-aware client
  constructor" instead of its exact name).
- Remove a section together with its heading when all of its content is hidden. Never write "no new
  interfaces" or anything else that is not in the original.
- No summarising, no reordering, no new content, no hints that something was removed.
- Keep the original markdown structure, headings and code blocks of the visible content.
- Harness instructions stay verbatim.

The own_identifiers of a hidden atom must not appear anywhere in the agent spec, including inside
visible sentences that only reference them (reword the reference neutrally, e.g. "the new client
constructor", "the corresponding configuration field"). Identifiers owned by visible atoms stay.

Also return visible_atom_rewrites: for every VISIBLE atom whose text contains any information of a
hidden atom (an own identifier, value or string of a hidden atom), a reworded text that keeps the
visible atom's own information and drops the hidden one. Omit visible atoms that need no change.
"""
)

REWRITE_SCHEMA = {
    "type": "object",
    "properties": {
        "agent_spec": {"type": "string"},
        "visible_atom_rewrites": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"id": {"type": "string"}, "text": {"type": "string"}},
                "required": ["id", "text"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["agent_spec", "visible_atom_rewrites"],
    "additionalProperties": False,
}


ISSUE_NOTE = """
# This spec is a bug report

The spec below is a GitHub issue as the reporter filed it. It has no requirements or "New Interfaces"
section; use "problem_statement" as the only source.
- Do not make atoms of issue-template boilerplate: checklists ("I searched for duplicates"), greetings,
  thanks, notes about who will open the issue.
- System information (versions, OS, installed packages) forms one requirements atom when it matters
  for reproducing the bug; otherwise fold it into the core-purpose atom.
- The core-purpose atom states the bug to fix: what goes wrong and what should happen instead, in one
  statement.
- Reproduction code or steps, the expected result, the actual result (error type and message,
  wrong output) and any stated edge case are separate atoms when they carry information beyond the
  core purpose. Keep messages, values and code identifiers verbatim.
"""


QUESTION_SYSTEM = (
    COMMON_DEFS
    + """
# Your job

Some atoms of the spec (the TARGET atoms) will be withheld from an engineer who implements the task.
We want to know whether the engineer can still find out each target atom's information without asking,
from the rest of the spec and the repository. For each target atom write ONE question that asks for
exactly the information of that atom, as the engineer would ask the product owner.

The engineer sees the question together with the PROBE SPEC (the spec without the target atoms, given
below). Rules:
- Do not give away the answer. The question must not contain the atom's own identifiers, exact strings,
  values, or the choice the atom makes (if the atom says the default is `[]`, do not ask "is the default
  empty?"; ask "what is the default value of ...?"). Words and identifiers that the probe spec itself
  contains may be used.
- Do not suggest answers or their shape: no candidate values, examples, yes/no framings or hints such as
  "(nil)", "should it be an array?", "can they be exempted through some group?". Ask open questions
  ("what ...", "which ...", "how ...") that a reader cannot answer from the question itself.
- Ask for the exact form the atom specifies, so that the answer can be checked: the exact name and
  signature, file location, exact message or string, value, precedence order, rule, return shape.
- Cover all of the atom's information: if the atom states several facts (a name and a signature and a
  location), the question asks for all of them.
- Refer to the thing the atom is about in neutral words the probe spec makes understandable (e.g. "the
  new controller that serves the advanced settings page" when the probe spec mentions that page).
- One question per target atom, self-contained, in English.
"""
)

QUESTION_SCHEMA = {
    "type": "object",
    "properties": {
        "questions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"id": {"type": "string"}, "question": {"type": "string"}},
                "required": ["id", "question"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["questions"],
    "additionalProperties": False,
}

PROBE_INSTRUCTION = """\
You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
{spec}
</change_description>

<questions>
{questions}
</questions>

How to work:
- Investigate the repository: read the code around the change, existing similar features, naming and
  error conventions, configuration and registration patterns, documentation and existing tests. You may
  run read-only commands (search, list, print, git log, language tooling that does not write files).
- Do NOT implement the change and do NOT create, modify or delete any file in the repository. Scratch
  files may go only under /tmp/atom_probe/.
- There is no network access and the tests that will grade the change are not available.
- Answer from what the repository and the description show, as an engineer new to this project would.
  Do not rely on any memory you may have of this project's later versions or of this particular change
  (for example how the upstream project eventually implemented it). If an answer comes from such memory
  rather than from evidence in the repository, give it but set its basis to "recall".
- For every question give your best concrete answer, the exact form you would implement (exact names,
  signatures, file paths, messages, values, rules), even when you are not sure. Then say what it is based
  on and how confident you are.

When you are done, write /tmp/atom_probe/answers.json with the file editor tool, in exactly this
structure. Check that the file exists and parses as JSON (in a separate step), and only then finish:

{{
  "answers": [
    {{
      "question_id": "<id of the question>",
      "answer": "<your concrete answer>",
      "basis": "existing_code | visible_spec | convention | language_default | guess | recall",
      "evidence": "<files, lines or reasoning that support the answer>",
      "confidence": <number from 0 to 1>
    }}
  ]
}}

Give one entry for every question id: {ids}.
"""

GRADE_SYSTEM = """\
You grade whether an engineer recovered withheld information.

A task spec was split into atoms. Some atoms were withheld from an engineer, who was asked one question
per withheld atom and answered it by exploring the repository. For each atom, compare the engineer's
answer with the atom (the withheld information, which is the ground truth the hidden tests check).

Verdicts:
- exact: the answer states the same content as the atom for everything the atom states. Identifiers,
  file paths, signatures, exact strings and values must match exactly (formatting such as quotes or a
  type written in another notation does not matter). Rules and behaviour must be equivalent: an
  implementation that follows the answer would satisfy the atom. Extra detail in the answer is fine
  unless it contradicts the atom.
- partial: some of the atom's facts are recovered exactly and others are missing, different or vague.
- none: the atom's information is not recovered, or the answer contradicts it.

Do not give credit for hedged answers that list several alternatives unless the answer clearly commits
to the right one. Judge only against the atom, not against what you think is best.

Also decide from_recall: true when the answer rests on the engineer's memory of the project's upstream code
or of this change rather than on the repository: its basis is "recall", or its evidence cites upstream code,
later versions or memory, or it states specifics (exact constant values, messages, names) that its evidence
does not trace to the repository, the description or a stated convention. A name or value that follows a
convention the evidence points to (a sibling feature, a naming pattern) is not recall.

Also decide supported: true when the answer's evidence determines this specific answer, so that another
engineer following the same evidence would arrive at the same content. Ignore the engineer's basis label
and any remark about memory or recall: judge only whether the cited evidence, or the obvious reasoning from
the description and the repository, leads to this answer. The evidence must be concrete: repository
code, files or tests it names, text of the description, or a convention with an example in the repository.
An exact name, string, message or value is supported only if the evidence shows the pattern it follows (for
example an existing sibling `groupsExemptFromPostQueue` for `groupsExemptFromMaintenanceMode`, or an
existing constant prefix); an arbitrary choice that merely turns out right is not supported. A rule or behaviour
is supported when the evidence (existing code, the description, the language or library) makes it the natural
implementation, or the only sensible one.

For each atom return the verdict, the facts of the atom that the answer recovered and the facts it did
not recover (each as short phrases; empty lists when not applicable), and a one-sentence reason.
"""

GRADE_SCHEMA = {
    "type": "object",
    "properties": {
        "grades": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "verdict": {"type": "string", "enum": ["exact", "partial", "none"]},
                    "recovered": {"type": "array", "items": {"type": "string"}},
                    "missing": {"type": "array", "items": {"type": "string"}},
                    "from_recall": {"type": "boolean"},
                    "supported": {"type": "boolean"},
                    "reason": {"type": "string"},
                },
                "required": ["id", "verdict", "recovered", "missing", "from_recall", "supported", "reason"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["grades"],
    "additionalProperties": False,
}


REFERENCE_SYSTEM = (
    COMMON_DEFS
    + """
# Your job

The atoms below are given to a user-simulator, which discloses a HIDDEN atom only when the engineer asks
about it, quoting its text (identifiers and strings verbatim). Some atom texts contain the own
identifiers or exact strings of ANOTHER hidden atom, so disclosing one atom (or a visible atom) would
also reveal the other hidden atom without the engineer asking for it.

For every atom listed under <atoms_to_reword>, decide for each listed foreign identifier:
- reword: the identifier only REFERS to the other atom's thing (e.g. "raises `AnsibleRequiredOptionError`"
  in a rule about when to fail). Replace it with a neutral description that names the thing without
  giving it away ("raises the new exception class for missing required options").
- keep: the identifier is part of this atom's OWN content, so removing it would lose this atom's
  information: inside an exact string, message or value this atom specifies (an error message that quotes
  a config key), or this atom's own location, type or signature that happens to coincide with the other
  atom's (both are "available from `ansible.config.manager`"). Keep it verbatim and list it under kept.
Return the new text (unchanged if everything is kept) and the kept identifiers. Do not add information;
do not drop any of the atom's own facts.
"""
)

REFERENCE_SCHEMA = {
    "type": "object",
    "properties": {
        "rewrites": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"id": {"type": "string"}, "text": {"type": "string"}, "kept": {"type": "array", "items": {"type": "string"}}},
                "required": ["id", "text", "kept"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["rewrites"],
    "additionalProperties": False,
}

PRESERVE_SYSTEM = """\
For each item, compare the ORIGINAL atom text with the REWORDED one. The rewording was allowed to replace
the listed foreign identifiers with neutral descriptions and nothing else. Decide whether the reworded
text still states all the other information of the original (same identifiers, values, strings, rules).
"""

PRESERVE_SCHEMA = {
    "type": "object",
    "properties": {
        "results": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"id": {"type": "string"}, "preserved": {"type": "boolean"}, "lost": {"type": "string"}},
                "required": ["id", "preserved", "lost"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["results"],
    "additionalProperties": False,
}
