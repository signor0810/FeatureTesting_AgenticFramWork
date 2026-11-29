# PRD：PM 帶領的專案級 Agentic Framework（草稿 v0.2）

> 日期：2026-11-29｜狀態：草稿，尚未試點
> 範圍：**單一專案內**的 agent 協作。跨專案演化（Chief-of-Staff、角色記憶跨專案累積）留到下一階段。
> 角色職責沿用 `agent_role_specs/01–09`。視覺總覽見 `PM_agenticFramework.html`。
> 唯一資料來源是 `_framework_data.py`；三個範本與 HTML 都由 `_generate.py` 產生。要改內容就改資料再重跑，不要直接改產出的檔案。

## v0.2 變更
1. 刪除 63 個假 skill。改為在每個 agent 下列出「需要什麼功能的 skill」（必要／次要），附例子與已確認存在的開源參考；實際 skill 經選擇流程後才放進正式資料夾。
2. 一個範本拆成三個：`template_claude/`、`template_cursor/`、`template_opencode/`。
3. 新增人類介入的護欄：權限規則、hook、強制腳本，三種工具共用 `scripts/guard.py` 與 `guardrails.json`。
4. 簽核改用 git commit 確認內容未變，取代手算 sha256。
5. 每個資料夾都有用途說明（資料夾內的 README.md 與 HTML「資料夾用途」一節）。

## 1. 目標
1. **PM 帶領、流程在 PM 裡**：每個專案一個 PM agent，擁有並執行 S0–S6、Gate A–D、S4 請教。
2. **每個功能 agent 規格完整**：輸入（從哪裡來）、輸出（產生什麼、寫到哪）、完成條件、護欄、交接、人類介入、需要的 skill。
3. **每個功能 agent 有自己的子 agent**：1–2 個專用助手，多為唯讀。
4. **執行中可長出新 skill**：寫在與正式 skill 隔離的 `skill-lab/`，當次就能用，累積成功紀錄後由人類核准升級。
5. **人類介入由機制強制**：不靠 agent 自律。

## 2. 不做的事（本階段）
1. 跨專案巡檢與角色記憶累積。
2. 確定性流程引擎。
3. 選定實際 skill（只定義需求與選擇流程）。

## 3. 架構
1. **三層**：PM（主 agent）→ 7 個功能 agent → 10 個專用子 agent。
   - Claude Code：主對話下最多 3 層，功能 agent 的 tools 要含 `Agent`。
   - Cursor CLI：主 agent 加兩層。
   - OpenCode：依父 agent 的 `subagent` 權限。
2. **流程只寫在 PM 一處**：Claude `.claude/agents/pm.md`（`claude --agent pm`）、Cursor `.cursor/rules/pm-orchestrator.mdc`、OpenCode `.opencode/agents/pm.md`（primary）。
3. **互動**：PM 寫 `briefs/` → 功能 agent 寫 `deliverables/` → PM 驗收並 commit。功能 agent 之間不直接派工。

## 4. 流程
1. S0 調研 → 你確認共識。
2. S1 立項 → **Gate A**。
3. S2 配方（需要時）→ 模擬達標。
4. S3 準備 → **Gate B** → S3 送件（`scripts/submit_job.sh`）→ 結束。
5. 等待 Job：不派 agent、不輪詢。
6. S4 分析 → 需要時 **S4 請教**。
7. S5 決策：你拍板 → S3／S2／S1 或 S6。
8. S6 彙報 → 對外文件 **Gate C**。
9. 主線外：Data Cleaner → **Gate D** → `scripts/cleanup.sh`（只隔離）。
10. 每次交接：驗收 → `STATE.md` → commit → 下一份 Brief。

## 5. Agent 規格
每個 agent 的完整內容見 HTML「Agent 規格」或範本中的 agent 檔。

| Agent | 階段 | 建議模型 | 專用子 agent | 人類介入 |
|---|---|---|---|---|
| pm | 全程 | Opus | pm-deliverable-reviewer | 轉交所有介入點 |
| researcher | S0 | Opus | researcher-code-scout、researcher-web-scout | S0 共識 |
| test-plan-builder | S1 | Opus | tpb-kpi-critic | Gate A |
| recipe-tuner | S2 | Sonnet | tuner-sim-operator | 連續失敗時升級 |
| runner | S3 | Haiku | runner-node-inspector | Gate B |
| analyzer | S4 | Sonnet | analyzer-plotter、analyzer-stat-checker | S4 請教 |
| report-writer | S6 | Sonnet | report-fact-checker | Gate C |
| data-cleaner | 主線外 | Haiku | cleaner-lineage-auditor | Gate D |

## 6. Skill 需求與選擇
1. **需求寫在 agent 定義裡**：每個 agent 的「需要的 skill」分必要與次要，每項是一個功能的抽象描述加例子。例：Analyzer 需要「人看得懂、看得出趨勢的圖：多輪 KPI 趨勢折線加基準線與門檻線、前後對比圖、異常點標記；每張圖有單位，標題直接寫結論」。
2. **開源參考**：26 個，皆已以 GitHub API 確認資料夾與 SKILL.md 存在，主要來自 `anthropics/skills`、`obra/superpowers`、`K-Dense-AI/scientific-agent-skills`、`Orchestra-Research/AI-Research-SKILLs`、`oaustegard/claude-skills`。
3. **選擇流程**：列需求 → 找候選（內部 → 開源 → 自寫）→ 安全審查 → 在 skill-lab 試用 → 評估 → 選定並在 agent 中配戴。
4. **配戴方式**：Claude 用 agent 的 `skills:` 欄；OpenCode 用 permissions 的 `action: skill`；Cursor 不支援依 agent 限制，改在提示詞列清單。

## 7. 執行中的 skill 演化
1. 寫到 `skill-lab/<agent>/<skill-id>/SKILL.md` 並登記；不在任何工具的搜尋路徑內，不會被自動載入。
2. 當次以路徑直接讀取使用；每次使用記到 `USAGE.jsonl`。
3. 他人只有在 PM 於 Brief 允許時才可試用。
4. 不同 Brief 成功 ≥2 次且沒有失敗 → PM 提議 → 你核准後升為正式 skill。
5. 正式 skill 不在執行中修改；14 天未用或失敗的草稿封存。

## 8. 人類介入的護欄
1. **五層**：流程停點（PM 提示詞）→ 工具權限 → hook → 強制腳本 → 作業系統權限。越下層越難繞過。
2. **共用的檢查**：三種工具的 hook 都呼叫 `scripts/guard.py`，依 `guardrails.json` 檢查：
   - 各 agent 的寫入範圍（Claude 與 OpenCode 可依子 agent 判斷；Cursor 文件未提供子 agent 身分，只套用共同規則）。
   - `approvals/` 只有人類能寫。
   - `scripts/submit_job.sh` 需 Gate B、`scripts/cleanup.sh` 需 Gate D、寫 `reports/final/` 需 Gate C。
   - 禁止 `scripts/approve.sh`、`rm -rf`、`git push --force`。
3. **簽核方式**：你在自己的終端機執行 `scripts/approve.sh <Gate> <id> "<備註>"`，產生 `approvals/<Gate>-<id>.yaml`（記錄 git commit）並 commit。`submit_job.sh`／`cleanup.sh` 用 git 確認被簽的內容在簽核後沒有改過。
4. **無頭模式下 ask 等於拒絕**（Cursor 確定；Claude Code、OpenCode 待確認），所以核准一律做成檔案。
5. **通知**：Stop／Notification hook 呼叫 `scripts/notify_human.py`，寫入 `events/human_inbox.jsonl`；推送到手機的管道待選。
6. **已做的檢查**：`guard.py` 以 10 組模擬輸入測過（三種工具格式、允許與拒絕都正確）；過程中發現並修正 Windows 主控台編碼會讓 hook 當掉的問題。尚未在真實 CLI 中測試。

## 9. 各 CLI 支援（依官方文件）

| 功能 | Claude Code | Cursor CLI | OpenCode |
|---|---|---|---|
| Hook 位置 | `.claude/settings.json` | `.cursor/hooks.json` | `.opencode/plugins/*.ts` |
| 工具執行前 | `PreToolUse` | `preToolUse`、`beforeShellExecution` | `tool.execute.before` |
| 擋下 | exit 2 或 `permissionDecision: deny` | exit 2 或 `permission: deny`；`failClosed` | 擲出錯誤 |
| 問人 | 可 | preToolUse 的 ask 目前不生效 | 可（權限 ask） |
| 無頭模式執行 hook | 會 | 文件未明確寫本機 `agent -p` | 會 |
| 權限規則 | allow／ask／deny | `.cursor/cli.json` allow／deny | permissions 清單 |
| 依 agent 限制 skill | `skills:` | 不支援 | `action: skill` |

來源：code.claude.com/docs（sub-agents、skills、hooks、permissions、cli-reference）、cursor.com/docs（subagents、skills、hooks、cli）、opencode.ai/docs（agents、skills、permissions、plugins、cli），以及 Cursor 本機內建的 create-subagent、create-skill、create-hook 說明。

## 10. 檔案結構
每個範本複製到專案根目錄使用：
1. **共同**：`briefs/`、`deliverables/`、`approvals/`、`test_plans/`、`recipes/`、`sim/`、`rounds/`、`events/`、`reports/{analysis,daily,drafts,final}/`、`cleanup/`、`skill-lab/`、`scripts/`，以及 `PROJECT_BRIEF.md`、`STATE.md`、`LAB_NOTEBOOK.md`、`OPEN_QUESTIONS.md`、`guardrails.json`、`README.md`。
2. **Claude**：`CLAUDE.md`、`.claude/agents/`、`.claude/skills/`、`.claude/settings.json`。
3. **Cursor**：`AGENTS.md`、`.cursor/rules/`、`.cursor/agents/`、`.cursor/skills/`、`.cursor/hooks.json`、`.cursor/cli.json`。
4. **OpenCode**：`AGENTS.md`、`opencode.jsonc`、`.opencode/agents/`、`.opencode/skills/`、`.opencode/plugins/`。

每個資料夾內有一個 README.md 說明用途與誰寫。

## 11. 試點驗收標準
1. PM 派 S0 的 Researcher，Researcher 再委派 `researcher-code-scout`，交付物通過驗收並 commit。
2. Analyzer 回報 `needs_human_idea`，PM 把請教單交給你並帶回 `human_input`。
3. 沒有 Gate B 簽核時，hook 與 `submit_job.sh` 都拒絕送件；簽核後修改輪次內容，`submit_job.sh` 拒絕。
4. agent 寫 `approvals/` 被拒絕。
5. 功能 agent 在執行中寫出 skill-lab 草稿並當次使用，`USAGE.jsonl` 有紀錄。

## 12. 風險與待驗證
1. Cursor 本機 `agent -p` 是否執行 `hooks.json`。
2. Claude Code 與 OpenCode 在無頭模式下遇到 ask 的行為。
3. OpenCode plugin 輸入是否帶子 agent 身分，以及權限 `resource` 的路徑語意。
4. Cursor 模型 ID（以 `agent --list-models` 確認）。
5. hook 指令假設執行環境有 `python3` 與 `git`（預計在 DGX）；三種工具在這台電腦都還沒安裝。

## 13. 下一階段
1. 跨專案的 Chief-of-Staff 與角色記憶累積。
2. 依試點結果決定是否需要確定性流程引擎。
