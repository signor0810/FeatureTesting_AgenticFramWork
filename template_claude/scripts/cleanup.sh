#!/usr/bin/env bash
# Move the items of a signed cleanup manifest to quarantine. Never deletes. Draft: move step is a TODO.
# Usage: scripts/cleanup.sh <cleanup_id>
set -euo pipefail
id="${1:?cleanup_id}"; cd "$(dirname "$0")/.."
appr="approvals/D-${id}.yaml"; manifest="cleanup/${id}.md"
[ -f "$appr" ] || { echo "拒絕：缺少 ${appr}（Gate D 未簽）" >&2; exit 2; }
signed=$(sed -n 's/^commit: //p' "$appr")
git diff --quiet "$signed" -- "$manifest" || { echo "拒絕：${manifest} 在簽核後被修改，需重簽 Gate D" >&2; exit 2; }
# TODO: re-check each item is still unreferenced, move it to the quarantine path in PROJECT_BRIEF.md,
#       and append a line per item to events/cleanup.jsonl. Purging after the quarantine period is separate.
echo "Gate D 檢查通過：${id}（隔離步驟待實作）"
