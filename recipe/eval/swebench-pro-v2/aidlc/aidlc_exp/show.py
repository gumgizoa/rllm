"""Print the event log of AI-DLC rollouts in a readable form.

python -m aidlc_exp.show <rollout dir or run dir> [--full]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def show(events: Path, full: bool) -> None:
    print(f"== {events.parent}")
    for line in events.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        msg = r.pop("message", None)
        r.pop("ts", None)
        changes = r.pop("changes", None)
        kind = r.pop("kind", "?")
        head = " ".join(f"{k}={v}" for k, v in r.items() if v not in (None, "", [], {}))
        print(f"[{kind}] {head[:600]}")
        if changes and full:
            print("   changes:", ", ".join(f"{s}:{p}" for s, p in changes[:30]))
        if msg:
            text = str(msg) if full else str(msg)[:700]
            print("   > " + text.replace("\n", "\n   > "))
    summary = events.parent / "summary.json"
    if summary.is_file():
        print("summary:", summary.read_text(encoding="utf-8")[:2000])


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("path")
    p.add_argument("--full", action="store_true")
    a = p.parse_args()
    for ev in sorted(Path(a.path).rglob("events.jsonl")):
        show(ev, a.full)


if __name__ == "__main__":
    main()
