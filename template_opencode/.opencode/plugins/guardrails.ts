// 草稿：未實測。工具執行前把呼叫交給 scripts/guard.py 判斷，拒絕就擲出錯誤以擋下該次呼叫。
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
