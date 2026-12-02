You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
## Title: Add missing metric for download approach performance tracking

## Description: The Drive web application lacks a dedicated metric to measure the outcome rate of download operations segmented by the approach used (for example, an in-RAM buffer versus a service worker). This limits observability and makes it harder to detect regressions tied to a specific approach and to monitor trends in download reliability.

## Context: Downloads can be performed via different approaches depending on file size and environment capabilities. Without an approach-segmented metric, it is difficult to pinpoint which approach underperforms during errors or performance drops.

## Acceptance Criteria: Introduce a metric that records download outcomes segmented by the chosen approach, register it in the existing metrics infrastructure, and update it whenever a download reaches a terminal state in the standard (stateful) download flow. The approaches tracked reflect those used by the application (in-RAM buffer, service worker, and in-RAM buffer fallback). The approach for a given download is derived from the file size that the standard download flow exposes via `meta.size`.

## Requirements
- A new function `selectMechanismForDownload(size)` must determine the download approach from the file size, applying the size constraint first: when a `size` is provided and it is strictly below the configured in-RAM download threshold (`MEMORY_DOWNLOAD_LIMIT`), the function returns the in-RAM buffer value, independent of service-worker availability.

- The `useDownloadMetrics` hook must record the approach-segmented download outcome by incrementing the new counter metric whenever a download reaches a terminal state in the standard (stateful) download flow. The emitted labels must be: the outcome label set to its positive value when the terminal state is the completed/done state and to its negative value otherwise, the repeat-attempt label set to its affirmative or negative value reflecting whether the observed download was processed as a repeated attempt (derived from the download's repeat-attempt information, where a truthy repeat-attempt count means affirmative), and the approach label computed by passing the download's `meta.size` to `selectMechanismForDownload`.

- The standard (stateful) download flow must thread the download's `meta.size` through `useDownloadMetrics` so the approach can be computed, and a given download instance must only be processed (and therefore counted) once. The existing terminal-state metric emission must continue to work without regressions when `meta.size` is supplied.

## New Interfaces
- Path: `applications/drive/src/app/store/_downloads/fileSaver/fileSaver.ts`
- Name: `selectMechanismForDownload`
- Type: function
- Input: `size` (number | undefined)
- Output: string identifying the download approach
- Description: Returns the download approach, choosing the in-RAM buffer value when a size below the in-RAM threshold is provided.
</change_description>

<questions>
[D1] What exact name should the new method-segmented download counter have on the shared metrics client, and under what exact registered metric name and version should it be added to the metrics infrastructure?

[D2] What is the exact label schema for the new download-method metric: which schema identifier must it comply with, what are the label keys, what are the allowed values for each label, and what is the value type?

[F2] When the size does not decide the result in selectMechanismForDownload (for example, the size is missing or too large), what other condition is checked, and what exact strings are returned for each outcome of that check?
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

Give one entry for every question id: D1, D2, F2.
