"""Generate template_claude/, template_cursor/, template_opencode/ and PM_agenticFramework.html.

Usage: python -I _generate.py [artifact_copy_path]
Edit _framework_data.py, not the generated files.
"""
import html
import json
import re

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _framework_data as D  # noqa: E402

TIER = {"opus": "Opus", "sonnet": "Sonnet", "haiku": "Haiku"}
CLAUDE_MODEL = {"opus": "opus", "sonnet": "sonnet", "haiku": "haiku"}
CURSOR_MODEL = {"opus": "claude-opus-5-5", "sonnet": "claude-sonnet-5-5", "haiku": "claude-haiku-5-5"}
OPENCODE_MODEL = {"opus": "anthropic/claude-opus-5-5", "sonnet": "anthropic/claude-sonnet-5-5", "haiku": "anthropic/claude-haiku-5-5"}
ROLES = [a for a in D.AGENTS if a["key"] != "pm"]
PM = next(a for a in D.AGENTS if a["key"] == "pm")
HELPERS_BY_PARENT = {}
for h in D.HELPERS:
    HELPERS_BY_PARENT.setdefault(h["parent"], []).append(h)
DRAFT = "> 草稿：框架草稿，尚未試點；指令細節待試點後補齊。"


WRITTEN = set()


def write(path, text):
    WRITTEN.add(Path(path).resolve())
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip("\n") + "\n", encoding="utf-8", newline="\n")


def q(s):
    return json.dumps(s, ensure_ascii=False)


# ------------------------------------------------------------------ agent bodies (markdown)
def need_lines(needs):
    out = []
    for i, (name, text, refs) in enumerate(needs, 1):
        line = f"{i}. **{name}**：{text}"
        if refs:
            line += "\n   開源參考：" + "、".join(f"[{D.OSS[r][0]}]({D.OSS[r][1]})" for r in refs)
        out.append(line)
    return "\n".join(out)


def numbered(items):
    return "\n".join(f"{i}. {x}" for i, x in enumerate(items, 1))


def agent_body(a, tool):
    p = [a["role"], ""]
    if a["key"] == "pm":
        p += ["## 專案流程（你擁有並執行）", numbered(D.FLOW_STEPS), "",
              "## 你怎麼和子 agent 互動",
              numbered(["每次派工寫 `briefs/<brief_id>.md`，內容可獨立閱讀；子 agent 不依賴你的對話。",
                        "以子 agent 名稱委派，把 Brief 路徑交給它（" + {"claude": "Agent 工具", "cursor": "Task 工具或 `/name`", "opencode": "subagent 工具或 `@name`"}[tool] + "）。",
                        "子 agent 交回 `deliverables/<brief_id>.md`；你驗收，接受就 commit，退回就寫明缺什麼。",
                        "彼此獨立的工作可以平行派出，一次最多 4 個。",
                        "子 agent 的疑問寫在交付物中（`blocked` 或 `needs_human_idea`）；你能答就重派並附答案，不能答就問人類。"]), ""]
    p += ["## 輸入（從哪裡來）", numbered([f"{w}：{f}" for w, f in a["inputs"]]), "",
          "## 輸出（產生什麼、寫到哪）", numbered([f"{w}：{f}" for w, f in a["outputs"]]), "",
          "## 完成條件", numbered(a["done"]), "",
          "## 護欄", numbered(a["guard"]), "",
          "## 交接", numbered([f"{c} → {t}" for c, t in a["hand"]]), "",
          "## 人類介入", numbered(a["hitl"]), "",
          "## 需要的 skill（尚未選定，選擇流程見 skills/README.md）",
          "所有 agent 共同的基礎需求見 `skills/README.md`。", "",
          "### 必要", need_lines(a["req"]), "", "### 次要", need_lines(a["opt"])]
    if a.get("note"):
        p += ["", a["note"]]
    if tool == "cursor":
        p += ["", "Cursor 無法依 agent 限制 skill：選定後在這裡列出可用的 skill 名稱，其他一律不用。"]
    helpers = HELPERS_BY_PARENT.get(a["key"], [])
    if a["key"] == "pm":
        p += ["", "## 可委派的功能 agent", numbered([f"`{r['key']}`：{r['one']}" for r in ROLES])]
    if helpers:
        p += ["", "## 專用子 agent", numbered([f"`{h['key']}`：{h['body']}" for h in helpers])]
    if a["key"] != "pm":
        p += ["", "## 執行中寫新 skill",
              f"需要新能力或同樣步驟做了兩次時，在 `skill-lab/{a['key']}/<skill-id>/SKILL.md` 寫草稿並登記到 `skill-lab/REGISTRY.yaml`；本次執行中以路徑直接讀取使用，並在 `skill-lab/USAGE.jsonl` 記錄結果。不得修改正式 skill 資料夾。"]
    else:
        p += ["", "## skill-lab 審查",
              "定期看 `skill-lab/REGISTRY.yaml` 與 `USAGE.jsonl`：在不同 Brief 成功 ≥2 次且沒有失敗的草稿，向人類提議升為正式 skill；14 天未使用或失敗的封存。"]
    p += ["", DRAFT]
    return "\n".join(p)


def helper_body(h):
    return f"{h['body']}\n\n上層：`{h['parent']}`。依上層給的範圍工作，結果回報給上層，不直接找 PM 或人類。\n\n{DRAFT}"


# ------------------------------------------------------------------ per-tool agent files
def claude_files(T):
    tools_role = {"researcher": "Agent, Read, Grep, Glob, Edit, Write, Bash, WebSearch, WebFetch"}
    for a in D.AGENTS:
        tools = tools_role.get(a["key"], "Agent, Read, Grep, Glob, Edit, Write, Bash")
        fm = ["---", f"name: {a['key']}", f"description: {q(a['desc'])}", f"tools: {tools}",
              f"model: {CLAUDE_MODEL[a['tier']]}", "skills: []  # 選定 skill 後列出名稱，啟動時預載"]
        if a["key"] == "pm":
            fm.append("# 以 `claude --agent pm` 讓 PM 成為主 agent")
        fm.append("---")
        write(T / f".claude/agents/{a['key']}.md", "\n".join(fm) + "\n\n" + agent_body(a, "claude"))
    for h in D.HELPERS:
        fm = ["---", f"name: {h['key']}", f"description: {q(h['desc'])}", f"tools: {h['tools']}"]
        if h["readonly"]:
            fm.append("disallowedTools: Write, Edit")
        fm += [f"model: {CLAUDE_MODEL[h['tier']]}", "skills: []", "---"]
        write(T / f".claude/agents/{h['key']}.md", "\n".join(fm) + "\n\n" + helper_body(h))


def cursor_files(T):
    write(T / ".cursor/rules/pm-orchestrator.mdc",
          "---\ndescription: Project Orchestrator (PM) flow and dispatch rules for the main agent\nalwaysApply: true\n---\n\n" + agent_body(PM, "cursor"))
    for a in ROLES:
        fm = ["---", f"name: {a['key']}", f"description: {q(a['desc'])}",
              f"model: {CURSOR_MODEL[a['tier']]}  # 草稿：以 `agent --list-models` 確認實際 ID", "---"]
        write(T / f".cursor/agents/{a['key']}.md", "\n".join(fm) + "\n\n" + agent_body(a, "cursor"))
    for h in D.HELPERS:
        fm = ["---", f"name: {h['key']}", f"description: {q(h['desc'])}", f"model: {CURSOR_MODEL[h['tier']]}"]
        if h["readonly"]:
            fm.append("readonly: true")
        fm.append("---")
        write(T / f".cursor/agents/{h['key']}.md", "\n".join(fm) + "\n\n" + helper_body(h))


def opencode_perms(subs, readonly):
    lines = ["permissions:", "  # 最後符合的規則生效。選定 skill 後，在 deny 之後逐一加入 allow。",
             '  - {action: skill, resource: "*", effect: deny}',
             '  - {action: subagent, resource: "*", effect: deny}']
    lines += [f'  - {{action: subagent, resource: "{s}", effect: allow}}' for s in subs]
    if readonly:
        lines.append('  - {action: edit, resource: "*", effect: deny}')
    return lines


def opencode_files(T):
    for a in D.AGENTS:
        subs = [r["key"] for r in ROLES] + ["pm-deliverable-reviewer"] if a["key"] == "pm" else [h["key"] for h in HELPERS_BY_PARENT.get(a["key"], [])]
        fm = ["---", f"description: {q(a['desc'])}", f"mode: {'primary' if a['key'] == 'pm' else 'subagent'}",
              f"model: {OPENCODE_MODEL[a['tier']]}"] + opencode_perms(subs, False) + ["---"]
        write(T / f".opencode/agents/{a['key']}.md", "\n".join(fm) + "\n\n" + agent_body(a, "opencode"))
    for h in D.HELPERS:
        fm = ["---", f"description: {q(h['desc'])}", "mode: subagent", f"model: {OPENCODE_MODEL[h['tier']]}", "hidden: true"] + opencode_perms([], h["readonly"]) + ["---"]
        write(T / f".opencode/agents/{h['key']}.md", "\n".join(fm) + "\n\n" + helper_body(h))


# ------------------------------------------------------------------ shared files
GUARD_PY = r'''#!/usr/bin/env python3
"""Shared pre-tool guardrail for Claude Code, Cursor CLI and OpenCode hooks.

Reads the tool call as JSON on stdin, checks it against guardrails.json, and prints the
decision in the calling tool's format. Draft: written from the tools' docs, not yet tested.

  Claude Code : PreToolUse hook        -> prints hookSpecificOutput.permissionDecision
  Cursor CLI  : preToolUse / beforeShellExecution -> prints {"permission": ...}
  OpenCode    : guardrails.ts plugin   -> prints {"decision": ..., "reason": ...}
"""
import argparse
import fnmatch
import json
import re
import shlex
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "guardrails.json").read_text(encoding="utf-8"))
PATH_KEYS = ("file_path", "path", "filePath", "target_file", "notebook_path")
WRITE_TOOLS = {"write", "edit", "multiedit", "notebookedit", "patch"}
SHELL_TOOLS = {"bash", "shell"}
WRITE_TO_APPROVALS = re.compile(r"(>|\btee\b|\bcp\b|\bmv\b|\brm\b|\bsed\s+-i|\btouch\b).*approvals/|approvals/.*(>|\btee\b)")


def rel(p):
    try:
        return (ROOT / p).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return None


def hit(path, patterns):
    return any(fnmatch.fnmatch(path, pat) for pat in patterns)


def approved(gate, ident):
    return bool(ident) and (ROOT / "approvals" / f"{gate}-{ident}.yaml").is_file()


def check_write(role, path):
    r = rel(path)
    if r is None:
        return "deny", f"不可寫入專案以外的位置：{path}"
    if hit(r, CFG["human_only"]):
        return "deny", f"{r} 只有人類能寫（用 scripts/approve.sh）"
    for pat, gate in CFG["gated_paths"].items():
        if fnmatch.fnmatch(r, pat) and not approved(gate, Path(r).stem):
            return "deny", f"{r} 需要 Gate {gate} 簽核（approvals/{gate}-{Path(r).stem}.yaml）"
    scope = CFG["role_write_scope"].get(role)
    if scope is not None and not hit(r, scope):
        return "deny", f"{role} 不可寫 {r}；允許範圍：{', '.join(scope)}"
    return "allow", ""


def check_shell(cmd):
    for bad in CFG["denied_commands"]:
        if bad in cmd:
            return "deny", f"不允許 agent 執行：{bad}"
    if WRITE_TO_APPROVALS.search(cmd):
        return "deny", "approvals/ 只有人類能寫"
    for script, gate in CFG["gated_commands"].items():
        if script in cmd:
            try:
                tokens = shlex.split(cmd)
            except ValueError:
                return "deny", "無法解析指令"
            args = [t for i, t in enumerate(tokens) if i > 0 and tokens[i - 1].endswith(script)]
            ident = args[0] if args else ""
            if not approved(gate, ident):
                return "deny", f"{script} 需要 Gate {gate} 簽核（approvals/{gate}-{ident or '<id>'}.yaml）"
    return "allow", ""


def decide(role, tool, tool_input, command=None):
    name = (tool or "").lower()
    if command is not None or name in SHELL_TOOLS:
        return check_shell(command if command is not None else str(tool_input.get("command", "")))
    if name in WRITE_TOOLS:
        path = next((tool_input[k] for k in PATH_KEYS if tool_input.get(k)), None)
        return check_write(role, path) if path else ("allow", "")
    return "allow", ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tool", required=True, choices=["claude", "cursor", "opencode"])
    ap.add_argument("--event", default="pre-tool", choices=["pre-tool", "shell"])
    args = ap.parse_args()
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")  # Chinese reasons must not crash the hook on Windows consoles
    data = json.loads(sys.stdin.read() or "{}")
    if args.tool == "claude":
        role = CFG["agent_role"].get(data.get("agent_type") or "pm")
        verdict, reason = decide(role, data.get("tool_name"), data.get("tool_input") or {})
        if verdict == "deny":
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                     "permissionDecisionReason": reason}}, ensure_ascii=False))
    elif args.tool == "cursor":
        # Cursor's hook input is not documented to name the subagent, so only global rules apply here.
        if args.event == "shell":
            verdict, reason = decide(None, None, {}, command=data.get("command", ""))
        else:
            verdict, reason = decide(None, data.get("tool_name"), data.get("tool_input") or {})
        out = {"permission": verdict}
        if verdict == "deny":
            out.update(user_message=reason, agent_message=reason)
        print(json.dumps(out, ensure_ascii=False))
    else:
        role = CFG["agent_role"].get(data.get("agent") or "pm")
        verdict, reason = decide(role, data.get("tool"), data.get("args") or {})
        print(json.dumps({"decision": verdict, "reason": reason}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''

NOTIFY_PY = r'''#!/usr/bin/env python3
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
'''

APPROVE_SH = r'''#!/usr/bin/env bash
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
'''

SUBMIT_SH = r'''#!/usr/bin/env bash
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
'''

CLEANUP_SH = r'''#!/usr/bin/env bash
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
'''

SKILLS_README = """# 正式 skill 資料夾

目前是空的：這個框架只定義「需要什麼功能的 skill」，實際 skill 經過選擇流程後才放進來。

## 所有 agent 共同的基礎需求
{base}

## 選擇流程
{sel}

## 放進來之後
{after}
"""

SKILL_LAB_README = """# skill-lab：執行中新寫的 skill（與正式 skill 隔離）

1. 位置：`skill-lab/<agent>/<skill-id>/SKILL.md`。不在任何工具的 skill 搜尋路徑內，所以不會被自動載入。
2. 使用：寫的 agent 在同一次執行中以路徑讀取使用；其他 agent 只能在 PM 於 Brief 的 `lab_skills_allowed` 允許時試用。
3. 紀錄：每次使用追加一行到 `USAGE.jsonl`（skill、agent、brief_id、結果、備註）。
4. 狀態：draft → trial（PM 允許他人試用）→ proposed → 人類同意後搬到正式 skill 資料夾，下一個 session 起生效；14 天未用或失敗 → archived。
5. 正式 skill 要改版時，在這裡另寫 `<skill-id>-v2` 草稿，不直接改正式版。
"""


def md_list(items):
    return "\n".join(f"{i}. {x}" for i, x in enumerate(items, 1))


def common_files(T, tool):
    agent_role = {a["key"]: a["key"] for a in D.AGENTS}
    agent_role.update({h["key"]: h["parent"] for h in D.HELPERS})
    g = dict(D.GUARDRAILS, agent_role=agent_role)
    write(T / "guardrails.json", json.dumps(g, ensure_ascii=False, indent=2))
    for folder, purpose, owner in D.FOLDERS_COMMON:
        write(T / folder / "README.md", f"# {folder}\n\n**用途**：{purpose}\n\n**誰寫**：{owner}\n")
    write(T / "skill-lab/README.md", SKILL_LAB_README)
    write(T / "skill-lab/REGISTRY.yaml", "# 每個 skill-lab 草稿一筆\nskills: []\n#  - id: anl-drift-first-check\n#    owner: analyzer\n#    purpose: 先檢查資料漂移再看參數效果\n#    created: 2026-11-29\n#    status: draft        # draft | trial | proposed | promoted | archived\n#    uses: {success: 0, fail: 0}\n")
    write(T / "skill-lab/USAGE.jsonl", "")
    write(T / "scripts/guard.py", GUARD_PY)
    write(T / "scripts/notify_human.py", NOTIFY_PY)
    write(T / "scripts/approve.sh", APPROVE_SH)
    write(T / "scripts/submit_job.sh", SUBMIT_SH)
    write(T / "scripts/cleanup.sh", CLEANUP_SH)
    write(T / "PROJECT_BRIEF.md", "# PROJECT_BRIEF（≤1 頁，PM 每次開工必讀）\n\n1. 目標：\n2. KPI（Gate A 後填）：\n3. 目前階段：\n4. 紅線：\n5. 資料位置（原始輸出、基準線、模擬沙盒、隔離區；不放在專案資料夾內）：\n6. 節點與排程器：\n7. 保留規則（Data Cleaner 用）：\n8. 流程差異（經人類確認）：\n")
    write(T / "STATE.md", "# STATE（只有 PM 寫）\n\n- stage: S0\n- round: R000\n- waiting_on: []\n- active_briefs: []\n- next_action: 派 researcher 做 S0 調研\n- last_updated:\n")
    write(T / "LAB_NOTEBOOK.md", "# LAB_NOTEBOOK（只有 PM 寫）\n\n每輪一節：決策、理由、你的原話、來源交付物。\n")
    write(T / "OPEN_QUESTIONS.md", "# OPEN_QUESTIONS（只有 PM 寫）\n\n| question_id | 對象 | 問題 | 阻擋 | 狀態 |\n|---|---|---|---|---|\n")
    shared ="""# 所有 agent 共同遵守

1. 你的工作只來自 PM 寫的 Brief（`briefs/<brief_id>.md`）；不依賴其他對話。
2. 只寫 Brief 與 `guardrails.json` 允許的位置；超出範圍會被 hook 擋下，被擋就回報 PM，不要繞路。
3. 完成時寫 `deliverables/<brief_id>.md`：≤10 行摘要、產物路徑、每條完成條件的證據、facts 與 hypotheses 分開。
4. 不修改 `STATE.md`、`LAB_NOTEBOOK.md`、`OPEN_QUESTIONS.md`；要改就在交付物中提出建議。
5. `approvals/` 只有人類能寫；不得執行 `scripts/approve.sh`。
6. 有疑問或卡住：寫清楚問題並交回 PM，然後結束，不空等。
7. 新 skill 一律寫在 `skill-lab/`，不得修改正式 skill 資料夾。
8. 不把金鑰、密碼、客戶資料寫進任何檔案或搜尋字串。
"""
    write(T / ("CLAUDE.md" if tool == "claude" else "AGENTS.md"), shared)
    base = "\n".join(f"{i}. **{n}**：{t}" + (("（開源參考：" + "、".join(D.OSS[r][0] for r in refs) + "）") if refs else "")
                     for i, (n, t, refs) in enumerate(D.BASE_NEEDS, 1))
    after = {"claude": "在 agent 的 `skills:` 欄列出名稱即可預載；Claude Code 會監看 skill 資料夾，新增後不必重啟（必要時 `/reload-skills`）。",
             "cursor": "在各 agent 檔的提示詞中列出可用的 skill 名稱（Cursor 不能依 agent 限制 skill）；不想被自動載入的設 `disable-model-invocation: true`。",
             "opencode": "在各 agent 的 `permissions` 中，於 `skill` 的 deny 規則之後加入 allow，例如 `{action: skill, resource: \"anl-*\", effect: allow}`。"}[tool]
    skills_dir = {"claude": ".claude/skills", "cursor": ".cursor/skills", "opencode": ".opencode/skills"}[tool]
    write(T / skills_dir / "README.md", SKILLS_README.format(base=base, sel=md_list(D.SKILL_SELECTION), after=after))


def tool_config(T, tool):
    if tool == "claude":
        settings = {
            "permissions": {
                "deny": ["Edit(approvals/**)", "Bash(scripts/approve.sh *)", "Bash(rm -rf *)", "Read(./.env)", "Read(./secrets/**)"],
                "ask": ["Bash(git push *)"],
                "allow": ["Bash(git status *)", "Bash(git diff *)", "Bash(git log *)", "Bash(git add *)", "Bash(git commit *)"],
            },
            "hooks": {
                "PreToolUse": [
                    {"matcher": "Edit|Write|MultiEdit|NotebookEdit|Bash",
                     "hooks": [{"type": "command", "command": "python3 \"${CLAUDE_PROJECT_DIR}/scripts/guard.py\" --tool claude"}]}],
                "Notification": [{"hooks": [{"type": "command", "command": "python3 \"${CLAUDE_PROJECT_DIR}/scripts/notify_human.py\" --tool claude --event notification"}]}],
                "Stop": [{"hooks": [{"type": "command", "command": "python3 \"${CLAUDE_PROJECT_DIR}/scripts/notify_human.py\" --tool claude --event stop"}]}],
            },
        }
        write(T / ".claude/settings.json", json.dumps(settings, ensure_ascii=False, indent=2))
    elif tool == "cursor":
        hooks = {"version": 1, "hooks": {
            "preToolUse": [{"command": "python3 scripts/guard.py --tool cursor", "matcher": "Write", "failClosed": True}],
            "beforeShellExecution": [{"command": "python3 scripts/guard.py --tool cursor --event shell", "failClosed": True}],
            "stop": [{"command": "python3 scripts/notify_human.py --tool cursor --event stop"}]}}
        write(T / ".cursor/hooks.json", json.dumps(hooks, ensure_ascii=False, indent=2))
        write(T / ".cursor/cli.json", json.dumps({"permissions": {
            "allow": ["Shell(git)", "Shell(python3)"],
            "deny": ["Write(approvals/**)", "Shell(rm)", "Read(.env*)", "Read(secrets/**)"]}}, indent=2))
    else:
        write(T / "opencode.jsonc", """{
  // 草稿：OpenCode 專案設定。agents 在 .opencode/agents/，plugin 在 .opencode/plugins/（自動載入）。
  "$schema": "https://opencode.ai/config.json",
  "instructions": ["AGENTS.md"],
  // 最後符合的規則生效。無頭模式（opencode run）下 ask 會被拒絕還是等待，待試點確認。
  "permissions": [
    { "action": "shell", "resource": "*", "effect": "allow" },
    { "action": "shell", "resource": "git push *", "effect": "ask" },
    { "action": "shell", "resource": "rm -rf *", "effect": "deny" },
    { "action": "shell", "resource": "scripts/approve.sh *", "effect": "deny" },
    { "action": "edit", "resource": "approvals/**", "effect": "deny" }
  ]
}
""")
        write(T / ".opencode/plugins/guardrails.ts", """// 草稿：未實測。工具執行前把呼叫交給 scripts/guard.py 判斷，拒絕就擲出錯誤以擋下該次呼叫。
import { spawnSync } from "node:child_process"

export const Guardrails = async ({ directory }: { directory: string }) => ({
  "tool.execute.before": async (input: any, output: any) => {
    const payload = JSON.stringify({ tool: input.tool, args: output.args, agent: input.agent ?? null })
    const r = spawnSync("python3", [`${directory}/scripts/guard.py`, "--tool", "opencode"], { input: payload, encoding: "utf-8" })
    let verdict = { decision: "deny", reason: "guard.py 無法執行" }
    try { verdict = JSON.parse(r.stdout || "{}") } catch {}
    if (verdict.decision !== "allow") throw new Error(`Guardrail: ${verdict.reason}`)
  },
})
""")


LAUNCH = {
    "claude": ("Claude Code", "claude --agent pm", "claude -p --agent pm \"讀 STATE.md 並執行下一步\" --output-format json"),
    "cursor": ("Cursor CLI", "agent", "agent -p \"讀 STATE.md 並執行下一步\" --output-format json"),
    "opencode": ("OpenCode", "opencode --agent pm", "opencode run --agent pm \"讀 STATE.md 並執行下一步\" --format json"),
}


def readme(T, tool):
    name, interactive, headless = LAUNCH[tool]
    rows = "\n".join(f"| `{f}` | {p} |" for f, p in D.FOLDERS_TOOL[tool])
    common = "\n".join(f"| `{f}` | {p} |" for f, p, _ in D.FOLDERS_COMMON)
    roots = "\n".join(f"| `{f}` | {p} |" for f, p in D.ROOT_FILES)
    write(T / "README.md", f"""# PM Agentic Framework・{name} 範本（草稿）

把整個資料夾的內容複製到專案根目錄，設成 git repo 後使用。

## 啟動
1. 互動：`{interactive}`
2. 無頭：`{headless}`
3. 簽核（只能由你在自己的終端機執行）：`scripts/approve.sh B R007 "同意，限 8 小時"`

## {name} 專屬
| 位置 | 用途 |
|---|---|
{rows}

## 共同資料夾
| 位置 | 用途 |
|---|---|
{common}

## 根目錄檔案
| 檔案 | 用途 |
|---|---|
{roots}

## 狀態
草稿，尚未試點。hook 與腳本依文件撰寫，未實測；需要 `python3` 與 `git`。
""")


def build_templates():
    for tool in ("claude", "cursor", "opencode"):
        T = HERE / f"template_{tool}"
        {"claude": claude_files, "cursor": cursor_files, "opencode": opencode_files}[tool](T)
        common_files(T, tool)
        tool_config(T, tool)
        readme(T, tool)
        for f in T.rglob("*"):  # drop stale generated files; folders may be watched by a running CLI
            if f.is_file() and f.resolve() not in WRITTEN:
                f.unlink()
        for sh in (T / "scripts").glob("*.sh"):
            sh.chmod(0o755)


# ------------------------------------------------------------------ HTML
E = html.escape


def inline(s):
    s = E(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)


def ol(items):
    return '<ol class="num">' + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ol>"


def needs_html(needs):
    li = []
    for name, text, refs in needs:
        r = ""
        if refs:
            r = '<span class="oss">開源參考：' + "、".join(f'<a href="{E(D.OSS[x][1])}">{E(D.OSS[x][0])}</a>' for x in refs) + "</span>"
        li.append(f"<li><strong>{E(name)}</strong>：{inline(text)}{r}</li>")
    return '<ol class="num">' + "".join(li) + "</ol>"


def flow_svg():
    steps = [
        ("S0 Researcher", "調研：背景摘要＋風險", "", [("h", "你確認共識"), ("g", "codebase 唯讀")], "共識後"),
        ("S1 Test Plan Builder", "立項：KPI＋邊界＋停止條件", "", [("h", "Gate A 簽 Test Plan"), ("g", "只寫 test_plans/")], "Test Plan（已簽）"),
        ("S2 Recipe Tuner", "配方：版本化＋模擬", "", [("m", "模擬達標"), ("g", "只在 sim/ 執行")], "recipe vN"),
        ("S3 Runner・準備", "不可變輪次＋diff", "", [("h", "Gate B 簽這一輪"), ("g", "只改允許的參數")], "Gate B 已簽"),
        ("S3 Runner・送件", "送完就結束 → Job Meta", "", [("g", "submit_job.sh 驗簽核"), ("g", "hook 擋寫 approvals/")], "Job Meta"),
        ("等待 Job", "節點監控寫事件", "sys", [("g", "不輪詢、不空等"), ("g", "log 不進 PM")], "完成事件"),
        ("S4 Analyzer", "診斷日誌＋趨勢圖", "", [("m", "sanity check"), ("h", "S4 請教（需要時）")], "診斷日誌"),
        ("S5 決策（PM＋你）", "結論＋2–3 個選項", "pm", [("h", "你拍板下一步"), ("g", "矛盾不自行裁定")], "里程碑／排程"),
        ("S6 Report-Writer", "日報・週報・RD・客戶・定版", "", [("g", "只引用已驗收數字"), ("h", "Gate C 對外文件")], "Gate C 已簽"),
        ("reports/final／送出", "由你或 PM 送出", "end", [("g", "final/ 需 Gate C"), ("g", "不自行寄送")], None),
    ]
    out = []
    top = 16
    out.append(f'<rect class="fd-box pm" x="104" y="{top}" width="170" height="44" rx="8"/>')
    out.append(f'<text class="fd-t" x="116" y="{top + 19}">PM（主 agent）</text>')
    out.append(f'<text class="fd-s" x="116" y="{top + 35}">每一步：Brief → 驗收 → commit</text>')
    out.append(f'<rect class="chip-g" x="284" y="{top + 13}" width="120" height="18" rx="2"/><text class="chip-t" x="293" y="{top + 26}">只有 PM 寫 STATE.md</text>')
    y0 = 92
    out.append(f'<line class="fd-line" x1="189" y1="{top + 44}" x2="189" y2="{y0 - 2}" marker-end="url(#ah)"/>')
    out.append(f'<text class="fd-lbl" x="195" y="{top + 63}">Brief</text>')
    ys = []
    for i, (t, s, cls, chips, lbl) in enumerate(steps):
        y = y0 + 76 * i
        ys.append(y)
        out.append(f'<rect class="fd-box {cls}" x="104" y="{y}" width="170" height="46" rx="8"/>')
        out.append(f'<text class="fd-t" x="116" y="{y + 19}">{E(t)}</text>')
        out.append(f'<text class="fd-s" x="116" y="{y + 36}">{E(s)}</text>')
        for j, (k, txt) in enumerate(chips):
            cy = y + 3 + 22 * j
            rx = 9 if k == "h" else 2
            out.append(f'<rect class="chip-{k}" x="284" y="{cy}" width="120" height="18" rx="{rx}"/><text class="chip-t" x="293" y="{cy + 13}">{E(txt)}</text>')
        if lbl:
            out.append(f'<line class="fd-line" x1="189" y1="{y + 46}" x2="189" y2="{y + 74}" marker-end="url(#ah)"/>')
            out.append(f'<text class="fd-lbl" x="195" y="{y + 65}">{E(lbl)}</text>')
    s5 = ys[7]
    for off, target, x, label in ((6, 3, 44, "只換參數"), (23, 2, 30, "新配方"), (40, 1, 16, "改方向")):
        ty = ys[target] + 23
        out.append(f'<polyline class="fd-loop" points="104,{s5 + off} {x},{s5 + off} {x},{ty} 102,{ty}" marker-end="url(#ahl)"/>')
        out.append(f'<text class="fd-loop-lbl" x="{x + 6}" y="{s5 + off - 4}">{label}</text>')
    # S4 consult self-loop on the right of the Analyzer box is shown by its HITL chip; draw the side lane.
    sep = ys[-1] + 66
    out.append(f'<line class="fd-sep" x1="8" y1="{sep}" x2="404" y2="{sep}"/>')
    out.append(f'<text class="fd-lbl" x="8" y="{sep + 16}">主線之外（每週或磁碟不足）</text>')
    cy = sep + 28
    out.append(f'<rect class="fd-box" x="104" y="{cy}" width="170" height="46" rx="8"/>')
    out.append(f'<text class="fd-t" x="116" y="{cy + 19}">Data Cleaner</text>')
    out.append(f'<text class="fd-s" x="116" y="{cy + 36}">只清已取得 insight 的資料</text>')
    out.append(f'<rect class="chip-h" x="284" y="{cy + 3}" width="120" height="18" rx="9"/><text class="chip-t" x="293" y="{cy + 16}">Gate D 簽清單</text>')
    out.append(f'<rect class="chip-g" x="284" y="{cy + 25}" width="120" height="18" rx="2"/><text class="chip-t" x="293" y="{cy + 38}">cleanup.sh 先隔離</text>')
    h = cy + 60
    return h, "\n            ".join(out)


def agent_card(a):
    helpers = HELPERS_BY_PARENT.get(a["key"], [])
    sub = []
    if a["key"] == "pm":
        sub.append("委派 7 個功能 agent：" + "、".join(f"`{r['key']}`" for r in ROLES))
    sub += [f"`{h['key']}`（{TIER[h['tier']]}{'・唯讀' if h['readonly'] else ''}）：{h['body']}" for h in helpers]
    files = (f"Claude：`.claude/agents/{a['key']}.md`",
             "Cursor：`.cursor/rules/pm-orchestrator.mdc`" if a["key"] == "pm" else f"Cursor：`.cursor/agents/{a['key']}.md`",
             f"OpenCode：`.opencode/agents/{a['key']}.md`")
    note = f'<p class="note">{inline(a["note"])}</p>' if a.get("note") else ""
    return f"""
      <details class="role" style="--c: var(--accent-{a['color']});">
        <summary>
          <span class="role-no">{E(a['stage'])}</span>
          <span class="role-name">{E(a['title'])}<small>{E(a['zh'])}・{TIER[a['tier']]}</small></span>
          <span class="role-one">{E(a['one'])}</span>
          <span class="chev">▶</span>
        </summary>
        <div class="role-body">
          <div class="facet in"><h5>輸入（從哪裡來）</h5>{ol([f"{w}：{f}" for w, f in a['inputs']])}</div>
          <div class="facet out"><h5>輸出（產生什麼、寫到哪）</h5>{ol([f"{w}：{f}" for w, f in a['outputs']])}</div>
          <div class="facet pass wide"><h5>完成條件</h5>{ol(a['done'])}</div>
          <div class="facet guard"><h5>護欄</h5>{ol(a['guard'])}</div>
          <div class="facet hand"><h5>交接</h5>{ol([f"{c} → {t}" for c, t in a['hand']])}</div>
          <div class="facet hitl wide"><h5>人類介入</h5>{ol(a['hitl'])}</div>
          <div class="facet skill"><h5>需要的 skill・必要</h5>{needs_html(a['req'])}</div>
          <div class="facet skill2"><h5>需要的 skill・次要</h5>{needs_html(a['opt'])}{note}</div>
          <div class="facet model wide"><h5>子 agent 與模型</h5>{ol(sub + [f"建議模型：{TIER[a['tier']]}"])}</div>
          <div class="file-ref">{'　'.join(inline(f) for f in files)}</div>
        </div>
      </details>"""


EXTRA_CSS = """
    .facet.hitl h5 { color: var(--accent-rose); }
    .facet.skill2 h5 { color: var(--accent-cyan); }
    .facet .oss { display: block; font-size: 0.76rem; margin-top: 2px; }
    .oss a, a.ext { color: var(--accent-blue); text-decoration: none; overflow-wrap: anywhere; }
    .oss a:hover, a.ext:hover { text-decoration: underline; }
    .note { font-size: 0.8rem; color: var(--muted); margin-top: 8px; }
    .fd-sep { stroke: var(--border); stroke-width: 1; stroke-dasharray: 4 4; }
    .tbl { overflow-x: auto; }
    table { border-collapse: collapse; width: 100%; min-width: 680px; font-size: 0.84rem; }
    th, td { text-align: left; vertical-align: top; padding: 9px 10px; border-bottom: 1px solid var(--border); color: var(--muted); }
    th { color: var(--text); font-weight: 600; font-size: 0.8rem; }
    td:first-child { color: var(--text); font-weight: 600; white-space: nowrap; }
    td.no { color: var(--accent-rose); }
    td.yes { color: var(--accent-emerald); }
    .layers { display: grid; gap: 8px; }
    .layer { display: grid; grid-template-columns: 2.4rem minmax(0, 1fr); gap: 12px; align-items: start; background: var(--bg); border: 1px solid var(--border); border-radius: 10px; padding: 10px 14px; }
    .layer b { font-variant-numeric: tabular-nums; color: var(--accent-amber); font-size: 1.05rem; }
    .layer p { font-size: 0.86rem; color: var(--muted); }
    .layer p strong { color: var(--text); }
    .folder-list { display: grid; gap: 6px; }
    .folder-list div { display: grid; grid-template-columns: minmax(0, 16rem) minmax(0, 1fr); gap: 12px; font-size: 0.85rem; color: var(--muted); padding: 6px 0; border-bottom: 1px solid var(--border); }
    .folder-list div:last-child { border-bottom: 0; }
    @media (max-width: 860px) { .folder-list div { grid-template-columns: 1fr; gap: 2px; } .layer { grid-template-columns: 1.8rem minmax(0, 1fr); } }
"""


def folder_rows(rows):
    return '<div class="folder-list">' + "".join(f"<div><code>{E(r[0])}</code><span>{inline(r[1])}" + (f"（{E(r[2])}）" if len(r) > 2 else "") + "</span></div>" for r in rows) + "</div>"


def build_html(artifact_copy=None):
    orca = (HERE.parent / "orca_lab_architecture.html").read_text(encoding="utf-8")
    css = orca[orca.index("<style>") + 7: orca.index("</style>")]
    css = css.replace("padding: 32px 20px 64px;", "padding-block: 32px 64px; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px));")
    css = css.replace("/* Layout: single centered column; flow diagram first, then role specs as expandable numbered lists. Dark-only by choice. */",
                      "/* Layout: single column; flow chart first, then agent specs, guardrails, templates and folder purposes. Dark-only, matching the Orca lab page. */")
    h, svg = flow_svg()
    cards = "".join(agent_card(a) for a in D.AGENTS)
    base_needs = needs_html(D.BASE_NEEDS)
    sel = ol(D.SKILL_SELECTION)
    page = f"""<title>PM Agentic Framework</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>{css}{EXTRA_CSS}</style>
  <div class="container">
    <header>
      <h1>PM Agentic Framework</h1>
      <p>一個專案、一個 PM。流程寫在 PM 裡；7 個功能 agent 各有輸入、輸出、完成條件與需要的 skill；人類把關由權限、hook 與腳本強制。三個範本：Claude Code、Cursor CLI、OpenCode。</p>
      <nav class="toc" aria-label="目錄">
        <a href="#flow">流程圖</a><a href="#agents">Agent 規格</a><a href="#base-skills">共同 skill 需求</a><a href="#selection">skill 選擇流程</a>
        <a href="#guardrails">人類介入的護欄</a><a href="#cli">各 CLI 支援</a><a href="#templates">三個範本</a><a href="#folders">資料夾用途</a><a href="#verify">待驗證</a>
      </nav>
    </header>

    <div class="section-title" id="flow"><span>流程圖：PM 帶領，人類把關、機器檢查與系統護欄的位置</span><span class="badge">S0–S6＋主線外</span></div>
    <div class="card figure-card">
      <div class="legend">
        <span><i class="sw h"></i>人類介入（HITL）</span><span><i class="sw m"></i>機器檢查</span><span><i class="sw g"></i>系統護欄（強制）</span><span><i class="sw l"></i>S5 決策後的回圈</span>
      </div>
      <figure>
        <div class="fig-scroll">
          <svg viewBox="0 0 412 {h}" role="img" aria-label="PM 在最上方帶領流程。S0 Researcher 到 S6 Report-Writer 依序進行，人類介入在 S0 共識、Gate A、Gate B、S4 請教、S5 決策、Gate C；主線之外由 Data Cleaner 經 Gate D 清理。S5 可回到 S3、S2 或 S1。">
            <defs>
              <marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path class="fd-head" d="M0,0 L10,5 L0,10 z"/></marker>
              <marker id="ahl" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path class="fd-head-loop" d="M0,0 L10,5 L0,10 z"/></marker>
            </defs>
            {svg}
          </svg>
        </div>
        <figcaption>
          <ol class="num">
            <li>中間是主流程，右側是每一步的把關點：粉紅圓角是<strong>人類介入</strong>，綠色是<strong>機器檢查</strong>，黃色虛線是<strong>系統強制的護欄</strong>。</li>
            <li>每一個箭頭都經過 PM：PM 寫 Brief、驗收交付物、更新 <code>STATE.md</code> 並 commit。功能 agent 之間不直接派工。</li>
            <li>S1 簽核後若既有配方可用，跳過 S2 直接到 S3。</li>
            <li>S4 請教：Analyzer 第一次看新資料或卡住時停下，經 PM 把請教單交給你，你回覆後重派。</li>
          </ol>
        </figcaption>
      </figure>
    </div>
    <div class="card" style="margin-top:16px;">
      <div class="card-header"><div class="card-title">流程描述（寫在 PM 的 agent 定義裡）</div><span class="tag tag-indigo">PM 依此運轉</span></div>
      {ol(D.FLOW_STEPS)}
    </div>

    <div class="section-title" id="agents"><span>Agent 規格</span><span class="badge">點擊展開</span></div>
    <p class="lead">每個 agent 列出輸入（從哪裡來）、輸出（產生什麼、寫到哪）、完成條件、護欄、交接、人類介入，以及需要的 skill（必要／次要，附開源參考）。skill 尚未選定，內部可能有更合適的版本。</p>
    <div class="role-list">{cards}
    </div>

    <div class="section-title" id="base-skills"><span>所有 agent 共同的 skill 需求</span><span class="badge">每個 agent 都要有</span></div>
    <div class="card">{base_needs}</div>

    <div class="section-title" id="selection"><span>skill 怎麼選</span><span class="badge">需求 → 候選 → 試用 → 選定</span></div>
    <div class="grid-2">
      <div class="card"><div class="card-title" style="margin-bottom:6px;">選擇流程</div>{sel}</div>
      <div class="card"><div class="card-title" style="margin-bottom:6px;">執行中寫新 skill（skill-lab）</div>{ol([
        "**寫**：同樣步驟做了兩次或缺少能力時，寫到 `skill-lab/<agent>/<skill-id>/SKILL.md` 並登記到 `REGISTRY.yaml`。",
        "**隔離**：`skill-lab/` 不在任何工具的 skill 搜尋路徑內，不會被自動載入。",
        "**當次就用**：以路徑直接讀取使用，不依賴工具是否支援熱載入。",
        "**記錄**：每次使用追加一行到 `USAGE.jsonl`。",
        "**升級**：不同 Brief 成功 ≥2 次且沒有失敗 → PM 提議 → 你核准後放進正式 skill 資料夾。",
        "**封存**：14 天未用或失敗就封存；正式 skill 要改版就另寫 `-v2` 草稿。"])}</div>
    </div>

    <div class="section-title" id="guardrails"><span>人類介入的護欄怎麼建立</span><span class="badge">靠機制，不靠 agent 自律</span></div>
    <div class="card">
      <div class="card-title" style="margin-bottom:10px;">五層，越下層越難繞過</div>
      <div class="layers">
        <div class="layer"><b>1</b><p><strong>流程停點（PM 提示詞）</strong>：PM 在 Gate、S4 請教、S5 前寫好 <code>STATE.md</code> 後停下等你。最容易建立，但只是自律。</p></div>
        <div class="layer"><b>2</b><p><strong>工具權限（allow／ask／deny）</strong>：在設定檔禁止寫 <code>approvals/</code>、禁止執行 <code>scripts/approve.sh</code> 與 <code>rm -rf</code>，<code>git push</code> 要問。由 CLI 本身執行。</p></div>
        <div class="layer"><b>3</b><p><strong>Hook（工具執行前檢查）</strong>：三種 CLI 都在寫檔或執行指令前呼叫同一支 <code>scripts/guard.py</code>，依 <code>guardrails.json</code> 檢查寫入範圍、只有你能寫的位置、需要簽核的指令與路徑；不合就拒絕。</p></div>
        <div class="layer"><b>4</b><p><strong>強制腳本</strong>：<code>submit_job.sh</code>（Gate B）與 <code>cleanup.sh</code>（Gate D）自己再查一次簽核，並用 git 確認被簽的內容在簽核後沒有改過。就算 hook 失效也擋得住。</p></div>
        <div class="layer"><b>5</b><p><strong>作業系統權限</strong>：基準資料設成唯讀掛載；agent 的帳號沒有寫入權。這是最後一道防線。</p></div>
      </div>
    </div>
    <div class="grid-2" style="margin-top:16px;">
      <div class="card">
        <div class="card-title" style="margin-bottom:6px;">你怎麼簽核</div>
        {ol(["在**你自己的終端機**執行 `scripts/approve.sh B R007 \"同意，限 8 小時\"`。",
             "腳本要求工作區乾淨，寫入 `approvals/B-R007.yaml`（記下目前的 git commit、你的名字、時間、備註）並 commit。",
             "之後 `submit_job.sh R007` 會比對：`rounds/round_R007/` 從那個 commit 之後有沒有被改過，改過就拒絕、要求重簽。",
             "git commit 本身就是內容雜湊，所以不必另外算 sha256。",
             "agent 被三層擋住，不能代簽：權限禁止、hook 拒絕、規則寫明。"])}
      </div>
      <div class="card">
        <div class="card-title" style="margin-bottom:6px;">每個介入點靠什麼強制</div>
        {ol(["**S0 共識、S5 決策、S4 請教**：第 1 層（PM 停下）；交付物的 `status` 讓 PM 不能略過。",
             "**Gate A**：第 1 層；PM 派 Recipe Tuner 或 Runner 前要找到 `approvals/A-*.yaml`。",
             "**Gate B**：第 2–4 層：hook 擋未簽的 `submit_job.sh`，腳本再驗 commit。",
             "**Gate C**：第 3 層：hook 擋未簽就寫 `reports/final/`。",
             "**Gate D**：第 2–4 層：同 Gate B，由 `cleanup.sh` 再驗，且只會隔離不會刪除。",
             "**通知你**：Stop／Notification hook 呼叫 `notify_human.py`，寫入 `events/human_inbox.jsonl`；推送到手機的管道待選。"])}
      </div>
    </div>
    <div class="card" style="margin-top:16px;">
      <div class="card-title" style="margin-bottom:6px;">關鍵：無頭模式下「ask」等於拒絕</div>
      {ol(["用 `-p`／`run` 跑的 agent 沒有人能回答提示：Cursor 會拒絕需要核准的動作；Claude Code 與 OpenCode 的行為待試點確認。",
           "所以人類核准一律做成**檔案**（approvals/），不依賴對話中的「可以嗎」。",
           "需要你決定時，agent 把問題寫進交付物並結束；PM 把它整理給你，你回覆後再重派。"])}
    </div>

    <div class="section-title" id="cli"><span>各 CLI 支援哪些護欄功能（依官方文件，尚未實測）</span><span class="badge">Claude Code・Cursor CLI・OpenCode</span></div>
    <div class="card tbl">
      <table>
        <thead><tr><th>功能</th><th>Claude Code</th><th>Cursor CLI（agent）</th><th>OpenCode</th></tr></thead>
        <tbody>
          <tr><td>Hook 設定位置</td><td><code>.claude/settings.json</code>（也可寫在 agent 或 skill 的 frontmatter）</td><td><code>.cursor/hooks.json</code>＋<code>.cursor/hooks/</code></td><td><code>.opencode/plugins/*.ts</code>（JS／TS plugin）</td></tr>
          <tr><td>工具執行前</td><td><code>PreToolUse</code></td><td><code>preToolUse</code>、<code>beforeShellExecution</code>、<code>beforeMCPExecution</code></td><td><code>tool.execute.before</code></td></tr>
          <tr><td>擋下方式</td><td>exit 2，或輸出 <code>permissionDecision: deny</code></td><td>exit 2，或輸出 <code>permission: deny</code>；<code>failClosed</code> 讓 hook 壞掉時也擋</td><td>在 plugin 中擲出錯誤</td></tr>
          <tr><td>改成問人</td><td class="yes">可（<code>ask</code>）</td><td class="no">preToolUse 的 ask 目前不生效；shell 類可 ask</td><td class="yes">可（權限 <code>effect: ask</code>）</td></tr>
          <tr><td>知道是哪個子 agent</td><td class="yes">輸入含 <code>agent_type</code>，可依角色限制寫入</td><td class="no">文件未提，只能套用共同規則</td><td>待確認（plugin 輸入）</td></tr>
          <tr><td>子 agent 啟動／結束</td><td><code>SubagentStart</code>、<code>SubagentStop</code></td><td><code>subagentStart</code>（可擋）、<code>subagentStop</code>（可追加指示）</td><td>—</td></tr>
          <tr><td>結束與通知</td><td><code>Stop</code>、<code>Notification</code></td><td><code>stop</code></td><td>事件 hook（待確認）</td></tr>
          <tr><td>無頭模式會執行 hook</td><td class="yes">會（<code>claude -p</code>）</td><td class="no">文件未明確寫本機 <code>agent -p</code></td><td class="yes">會（plugin 在伺服器端）</td></tr>
          <tr><td>權限規則</td><td><code>permissions.allow／ask／deny</code>，如 <code>Edit(approvals/**)</code>、<code>Bash(git push *)</code></td><td><code>.cursor/cli.json</code> 只有 allow／deny，如 <code>Write(approvals/**)</code>、<code>Shell(rm)</code></td><td><code>permissions</code> 清單，<code>{{action, resource, effect}}</code>，最後符合者生效</td></tr>
          <tr><td>依 agent 限制 skill</td><td class="yes">agent 的 <code>skills:</code> 預載</td><td class="no">不支援，改用提示詞</td><td class="yes">permissions 的 <code>action: skill</code></td></tr>
          <tr><td>子 agent 巢狀</td><td class="yes">最多主對話下 3 層，需在 tools 加 <code>Agent</code></td><td>主 agent 加兩層</td><td>依 <code>subagent</code> 權限</td></tr>
        </tbody>
      </table>
    </div>

    <div class="section-title" id="templates"><span>三個範本</span><span class="badge">同一份資料產生，內容一致</span></div>
    <div class="grid-3">
      <div class="card"><div class="card-header"><div class="card-title">template_claude</div><span class="tag tag-indigo">Claude Code</span></div>{ol([
        "PM：`.claude/agents/pm.md`，用 `claude --agent pm` 成為主 agent。",
        "功能 agent 的 tools 含 `Agent`，所以可再派自己的子 agent。",
        "護欄：`.claude/settings.json` 的權限與 PreToolUse、Stop、Notification hook。",
        "共同規則：`CLAUDE.md`。"])}</div>
      <div class="card"><div class="card-header"><div class="card-title">template_cursor</div><span class="tag tag-blue">Cursor CLI</span></div>{ol([
        "PM：主 agent＋`.cursor/rules/pm-orchestrator.mdc`（alwaysApply）。",
        "功能 agent 與子 agent：`.cursor/agents/`；唯讀者 `readonly: true`。",
        "護欄：`.cursor/hooks.json`（failClosed）與 `.cursor/cli.json`。",
        "共同規則：`AGENTS.md`。"])}</div>
      <div class="card"><div class="card-header"><div class="card-title">template_opencode</div><span class="tag tag-emerald">OpenCode</span></div>{ol([
        "PM：`.opencode/agents/pm.md`，`mode: primary`。",
        "子 agent 以 permissions 限定可派的對象；助手設 `hidden: true`。",
        "護欄：`opencode.jsonc` 權限＋`.opencode/plugins/guardrails.ts`。",
        "共同規則：`AGENTS.md`。"])}</div>
    </div>

    <div class="section-title" id="folders"><span>每個資料夾的用途</span><span class="badge">幫助理解</span></div>
    <div class="grid-2">
      <div class="card"><div class="card-title" style="margin-bottom:8px;">0_ProjectAgent（最上層）</div>{folder_rows(D.TOP_FOLDERS)}</div>
      <div class="card"><div class="card-title" style="margin-bottom:8px;">範本根目錄的檔案</div>{folder_rows(D.ROOT_FILES)}</div>
    </div>
    <div class="card" style="margin-top:16px;"><div class="card-title" style="margin-bottom:8px;">三個範本共同的資料夾（括號內是誰寫）</div>{folder_rows(D.FOLDERS_COMMON)}</div>
    <div class="grid-3" style="margin-top:16px;">
      <div class="card"><div class="card-title" style="margin-bottom:8px;">template_claude 專屬</div>{folder_rows(D.FOLDERS_TOOL['claude'])}</div>
      <div class="card"><div class="card-title" style="margin-bottom:8px;">template_cursor 專屬</div>{folder_rows(D.FOLDERS_TOOL['cursor'])}</div>
      <div class="card"><div class="card-title" style="margin-bottom:8px;">template_opencode 專屬</div>{folder_rows(D.FOLDERS_TOOL['opencode'])}</div>
    </div>

    <div class="section-title" id="verify"><span>試點前要驗證的事</span><span class="badge">全部尚未實測</span></div>
    <div class="card">{ol([
        "三種工具都能讓功能 agent 再派自己的子 agent（例如 researcher → researcher-code-scout）。",
        "`guard.py` 在三種工具的 hook 中收到的輸入欄位與文件一致，拒絕時 agent 真的被擋下。",
        "Cursor 本機 `agent -p` 會不會執行 `hooks.json`；不會的話 Cursor 只能靠權限與腳本。",
        "Claude Code 與 OpenCode 在無頭模式下遇到 `ask` 是拒絕還是等待。",
        "`approve.sh` → `submit_job.sh` 的 git commit 比對流程在真實輪次上可行。",
        "Cursor 的模型 ID 以 `agent --list-models` 確認；OpenCode 權限中 `resource` 的路徑語意。",
        "三種工具在這台電腦都還沒安裝；hook 指令假設執行環境有 `python3` 與 `git`（DGX 端）。"])}</div>

    <footer>來源：PM_agenticFramework/prd.md、_framework_data.py（由 _generate.py 產生）；角色職責沿用 agent_role_specs/01–09；CLI 功能依 code.claude.com、cursor.com/docs、opencode.ai/docs 與 Cursor 本機內建說明，開源 skill 均已確認 GitHub 上存在。</footer>
  </div>
"""
    head = '<!doctype html>\n<html lang="zh-Hant">\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
    (HERE / "PM_agenticFramework.html").write_text(head + page, encoding="utf-8", newline="\n")
    if artifact_copy:
        Path(artifact_copy).write_text(page, encoding="utf-8", newline="\n")
    return page


if __name__ == "__main__":
    build_templates()
    page = build_html(sys.argv[1] if len(sys.argv) > 1 else None)
    print("ok", len(page))
