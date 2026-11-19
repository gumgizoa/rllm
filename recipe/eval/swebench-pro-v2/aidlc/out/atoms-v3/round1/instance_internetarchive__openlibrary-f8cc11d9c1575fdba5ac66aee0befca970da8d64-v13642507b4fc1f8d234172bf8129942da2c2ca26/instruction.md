You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: Open Textbook Library records must convert to Open Library import records

## Description
Open Library currently lacks a defined way to turn Open Textbook Library textbook records into the import record shape used when adding works to the catalog. Textbook entries from that source cannot be represented consistently without this conversion.

A single conversion routine must accept one Open Textbook Library record (a dictionary) and return the corresponding Open Library import record (a dictionary). Each record needs a stable external identifier and a source reference. When the source provides them, the import record also includes the book's heading, its linguistic code, its summary blurb, subject names, publisher names, publication year (from copyright year), ISBN-10, ISBN-13, and Library of Congress call numbers taken from subject call numbers when present.

People linked to a textbook must be classified correctly: people credited with writing the work or flagged as its main creator are listed as the work's writers, with display names built from whatever name parts exist; everyone else is listed as a named credit, not as a writer.
</change_description>

<questions>
[D1] What is the exact name of the conversion function, which file should it live in, what is its parameter called, and what is its return type annotation?

[F1] What exact output key holds the stable external identifier, and what exact structure and value (including the key name inside it and how the source record's identifier is formatted) should it contain?

[F2] What exact output key holds the source reference, and what exact structure and string format should its value have?

[F3] Which input field supplies the book's heading, and under which output key and in what form should it appear in the import record?

[F4] Which input keys hold the ISBN-10 and ISBN-13 values, which output keys should they map to, and what value type should those output fields have?

[F5] Which input field supplies the summary blurb, and under which output key and in what form should it be placed?

[F6] Which output key should the copyright year be mapped to, what is the input key name, and what value type should the output have?

[F7] Which input field holds the linguistic code, which output key should it map to, and what exact shape should that output value take?

[F8] How should the conversion handle output fields whose source data is missing, None, or has no entries — which fields are affected and what should appear in the returned record in those cases?

[F9] Which input key holds the list of people linked to a textbook, which exact fields and values on each person determine whether they are a writer, which output keys receive writers versus other credits, and what exact shape does each entry in those two outputs take?

[F10] How exactly is a person's display name built — which input name-part fields are used, in what order, how are they joined, and how are missing parts handled?

[F11] What should be produced for a person classified as a writer when all of their name parts are None?

[F12] Under which output key and in what form should subject names be extracted from the source's subject objects, and which field of each subject object is used?

[F13] Under which output key should Library of Congress call numbers be emitted, which field are they read from, from which source objects, and in what form?

[F14] Under which output key should publisher names be emitted, and what exactly should each entry contain relative to the source's publisher objects?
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

{
  "answers": [
    {
      "question_id": "<id of the question>",
      "answer": "<your concrete answer>",
      "basis": "existing_code | visible_spec | convention | language_default | guess | recall",
      "evidence": "<files, lines or reasoning that support the answer>",
      "confidence": <number from 0 to 1>
    }
  ]
}

Give one entry for every question id: D1, F1, F2, F3, F4, F5, F6, F7, F8, F9, F10, F11, F12, F13, F14.
