#!/usr/bin/env bash
# Human-only: sign a gate. Run this in YOUR terminal, never from an agent (agents are blocked from it).
# Usage: scripts/approve.sh <A|B|C|D> <id> "<note>"
#   B <round_id>  approves rounds/round_<id>/ as it is in the current commit
#   C <doc_stem>  approves reports/drafts/<doc_stem>.md for reports/final/
#   D <cleanup_id> approves cleanup/<cleanup_id>.md
# The approval records the current git commit; submit_job.sh / cleanup.sh refuse if the signed
# files changed after that commit. This replaces a hand-computed sha256. Draft, not yet tested.
set -euo pipefail
gate="${1:?gate A|B|C|D}"; id="${2:?id}"; note="${3:-}"
cd "$(dirname "$0")/.."
git diff --quiet && git diff --cached --quiet || { echo "請先 commit 目前的變更，再簽核"; exit 1; }
out="approvals/${gate}-${id}.yaml"
[ -e "$out" ] && { echo "$out 已存在；內容有改就先刪除舊簽核再重簽"; exit 1; }
cat > "$out" <<EOF
gate: ${gate}
id: ${id}
commit: $(git rev-parse HEAD)
approved_by: $(git config user.name)
approved_at: $(date -Iseconds)
note: "${note}"
EOF
git add "$out" && git commit -q -m "approve: Gate ${gate} ${id}"
echo "已簽核 ${out}"
