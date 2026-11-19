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
