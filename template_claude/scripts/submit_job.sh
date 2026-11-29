#!/usr/bin/env bash
# Submit one round's job(s) only if Gate B is signed and the round did not change since signing.
# Usage: scripts/submit_job.sh <round_id>       Draft: scheduler call is a TODO.
set -euo pipefail
round="${1:?round_id}"; cd "$(dirname "$0")/.."
appr="approvals/B-${round}.yaml"; dir="rounds/round_${round}"
[ -f "$appr" ] || { echo "拒絕：缺少 ${appr}（Gate B 未簽）" >&2; exit 2; }
signed=$(sed -n 's/^commit: //p' "$appr")
git diff --quiet "$signed" -- "$dir" || { echo "拒絕：${dir} 在簽核後被修改，需重簽 Gate B" >&2; exit 2; }
git diff --quiet -- "$dir" || { echo "拒絕：${dir} 有未 commit 的修改" >&2; exit 2; }
# TODO: submit via the scheduler named in PROJECT_BRIEF.md (nohup / systemd-run / Slurm / SSH alias),
#       write rounds/round_<id>/jobs/<job_id>.json and append a SUBMITTED line to events/jobs.jsonl.
echo "Gate B 檢查通過：${round}（送件步驟待實作）"
