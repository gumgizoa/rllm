You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: Manual backups are not supported natively by Navidrome


### Description
There is no built-in mechanism to create backups of the Navidrome SQLite database or to restore from a backup. Users must rely on external tools or scripts to handle database backup and restoration, which increases the risk of data loss and limits the ability to recover from errors or corruption.

## Requirements
- Allow users to configure backup behavior through a backup path option and a backup count option.

- Backup files must be saved in the configured backup path with filenames encoding the backup timestamp.

- A package-scope helper in `package db` must return the full backup file path for a supplied time, rooted under the configured backup path.

## New Interfaces
- Path: `db/backup.go`
- Name: `backup.go`
- Type: file
- Input: N/A
- Output: N/A
- Description: New file in `package db` containing the SQLite backup, restore, and pruning implementation.
</change_description>

<questions>
[D1] What are the exact Go configuration field paths and types for the backup path option and the backup count option in the server configuration?

[D3] What is the exact name and Go signature of the package-scope helper in package db that returns the full backup file path for a supplied time?

[D4] What is the exact name, parameter list and return type of the package-scope function in package db that deletes old backup files?

[D5] Which method creates a backup of the current database? Give its exact name, its receiver, the file it lives in, its parameters and return values, where it writes the backup, and what it returns on success.

[D6] Which method restores the current database from a backup file? Give its exact name, its receiver, the file it lives in, its parameters and return type, and what it does with its arguments.

[D7] Which existing unexported functions and constants in package db must stay unchanged by this work, and what are their names and signatures?

[F2] What rule decides which backup files the cleanup function deletes? How does the backup count setting drive it, and what attribute of each backup file must be used to order the backups?

[F3] How must the cleanup of old backups behave when the backup count setting is zero? Which files in the backup path are affected, and what must the function return?

[F4] How does creating a backup relate to removing old backups? Which component is responsible for triggering the cleanup?

[F5] What exactly must the backup creation method produce? What must the output file be, what source must it be taken from, and what conditions must hold when the file is opened with the package's SQL driver and checked for schema?

[F6] Which database path configurations must backup creation support? Which implementation approaches for producing the backup are not acceptable?

[F7] How must restore apply the backup with respect to the currently open database connection, and when must the restored schema become visible through the package's write-connection accessor?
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

Give one entry for every question id: D1, D3, D4, D5, D6, D7, F2, F3, F4, F5, F6, F7.
