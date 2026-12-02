# Runs of the workflow rules up to 2026-11-17

The iteration runs (iter1 - iter10c), the final run of 2026-11-16 (`final`) and the overflow re-run
(`overflow-rerun`), made with the AI-DLC SWE rules, Gate Router and analysis scripts as of commit
`67d6924a` (six reverse-engineering documents, the previous Workflow Planning, four application-design
documents; hidden atoms atoms-v2 in `out/atoms/`). Results and interpretation: `docs/results.md`,
`docs/iterations.md`.

The scripts of later commits expect the current artifacts; to re-aggregate these runs, check out
`67d6924a` and point the scripts at this directory (they read `out/runs/<run>/`, so link or copy a run
back there in that checkout). Raw rollouts (`runs/<run>/<label>/`) are on disk only, as in `out/runs/`.
