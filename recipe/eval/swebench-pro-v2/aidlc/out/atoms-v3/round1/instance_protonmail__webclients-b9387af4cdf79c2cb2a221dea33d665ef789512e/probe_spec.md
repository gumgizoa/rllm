## Title: Add missing metric for download method performance tracking

## Description: The Drive web application lacks a dedicated metric to measure the completion rate of download operations segmented by the method used (for example, an in-RAM buffer versus a service worker). This limits observability and makes it harder to detect regressions tied to a specific method and to monitor trends in download reliability.

## Context: Downloads can be performed via different methods depending on file size and environment capabilities. Without a method-segmented metric, it is difficult to pinpoint which method underperforms during errors or performance drops.

## Acceptance Criteria: Introduce a metric that records download outcomes segmented by the chosen method, and update it whenever a download reaches a terminal state in the standard (stateful) download flow. The methods tracked reflect those used by the application (RAM buffer, service worker, and RAM-buffer fallback).

## Requirements
- A new function `selectMechanismForDownload(size)` must determine the download method from the file size.

- The new method-segmented metric must be updated whenever a download reaches a terminal state in the standard (stateful) download flow.

## New Interfaces
- Path: `applications/drive/src/app/store/_downloads/fileSaver/fileSaver.ts`
- Name: `selectMechanismForDownload`
- Type: function
- Input: `size` (number | undefined)
- Output: a string identifying the selected download method
- Description: Returns the download method to use for a file of the given size.
