#!/usr/bin/env python3
"""Record that an agent stopped or needs the human, so nothing waits unseen. Draft, not yet tested.

Appends one line to events/human_inbox.jsonl. TODO: also push to the phone or desktop
(for example an Orca message, a Windows toast, or a chat webhook) once that channel is chosen.
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tool", required=True)
    ap.add_argument("--event", required=True)
    args = ap.parse_args()
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    raw = sys.stdin.read()
    try:
        data = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        data = {"raw": raw[:500]}
    line = {"ts": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"), "tool": args.tool,
            "event": args.event, "message": data.get("message") or data.get("last_assistant_message", "")[:500]}
    path = ROOT / "events" / "human_inbox.jsonl"
    path.parent.mkdir(exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")
    if args.tool == "cursor":
        print("{}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
