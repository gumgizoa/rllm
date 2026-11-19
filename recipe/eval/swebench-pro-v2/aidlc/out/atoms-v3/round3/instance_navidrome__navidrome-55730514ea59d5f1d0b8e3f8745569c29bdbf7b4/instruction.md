You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: Manual backups are not supported natively by Navidrome


### Description
There is no built-in mechanism to create backups of the Navidrome SQLite database or to restore from a backup. Users must rely on external tools or scripts to handle database backup and restoration, which increases the risk of data loss and limits the ability to recover from errors or corruption.

## Requirements
- Allow users to configure backup behavior through `conf.Server.Backup.Path` and `conf.Server.Backup.Count`.

- Backup files must be saved in `conf.Server.Backup.Path` with filenames encoding the backup timestamp, and must be pruned by descending timestamp.

- The backup file path generated for a supplied time `t` must be the full backup file path, rooted under `conf.Server.Backup.Path`.

- A package-scope function `prune(ctx context.Context)` must be implemented in `package db` and must return `(int, error)`. It must delete backup files according to `conf.Server.Backup.Count`.

- When `conf.Server.Backup.Count` is `0`, calling the package-scope `prune(ctx)` must remove every Navidrome backup file in `conf.Server.Backup.Path` and must return the number of files actually deleted.

- The backup operation must only create the backup file and never prune; pruning is invoked separately (scheduler/CLI).

- The backup operation must write a standalone SQLite database file taken from the live, open database connection and return its path; the file must open with `sql.Open(Driver, path)` and `isSchemaEmpty` must report false on it. It must also work when the configured `conf.Server.DbPath` is an in-memory shared-cache DSN such as `file::memory:?cache=shared&_foreign_keys=on`; copying or renaming the DbPath file is not acceptable.

- The restore operation must load the backup into the currently open connection in place (backup API from the file into the live connection) so that `Db().WriteDB()` reflects the restored schema immediately without reopening or replacing the connection.

- `prune` must order backups by the timestamp parsed from each filename (the format used when generating backup file paths), never by file modification time or size.

- `conf.Server.Backup.Count` must be of type `int` and `conf.Server.Backup.Path` of type `string`.

- Keep the existing unexported `isSchemaEmpty(*sql.DB)` function and `Driver` constant in `package db` unchanged.

## New Interfaces
- Path: `db/backup.go`
- Name: `backup.go`
- Type: file
- Input: N/A
- Output: N/A
- Description: New file in `package db` containing the SQLite backup, restore, and pruning implementation.
</change_description>

<questions>
[D3] What is the exact name and Go signature of the package-scope helper in package db that returns the full backup file path for a supplied time?

[D5] Which method creates a backup of the current database? Give its exact name, its receiver, the file it lives in, its parameters and return values, where it writes the backup, and what it returns on success.

[D6] Which method restores the current database from a backup file? Give its exact name, its receiver, the file it lives in, its parameters and return type, and what it does with its arguments.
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

Give one entry for every question id: D3, D5, D6.
