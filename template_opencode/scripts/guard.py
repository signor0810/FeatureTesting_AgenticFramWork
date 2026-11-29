#!/usr/bin/env python3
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
