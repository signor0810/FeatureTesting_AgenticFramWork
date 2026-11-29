# PM Agentic Framework・Cursor CLI 範本（草稿）

把整個資料夾的內容複製到專案根目錄，設成 git repo 後使用。

## 啟動
1. 互動：`agent`
2. 無頭：`agent -p "讀 STATE.md 並執行下一步" --output-format json`
3. 簽核（只能由你在自己的終端機執行）：`scripts/approve.sh B R007 "同意，限 8 小時"`

## Cursor CLI 專屬
| 位置 | 用途 |
|---|---|
| `AGENTS.md` | 所有 agent 共同遵守的規則 |
| `.cursor/rules/` | pm-orchestrator.mdc：PM 的流程與派工規則（給主 agent，alwaysApply） |
| `.cursor/agents/` | 7 個功能 agent、10 個專用子 agent 的定義 |
| `.cursor/skills/` | 選定後的正式 skill（目前只有選擇流程說明） |
| `.cursor/hooks.json` | hook 設定：寫檔與 shell 指令前呼叫 scripts/guard.py |
| `.cursor/cli.json` | CLI 權限規則（allow／deny） |

## 共同資料夾
| 位置 | 用途 |
|---|---|
| `briefs/` | PM 寫的派工單，一份工作一個檔，子 agent 只依它工作 |
| `deliverables/` | 各 agent 交回的交付物（摘要、產物路徑、證據） |
| `approvals/` | 你的簽核檔（Gate A／B／C／D）；只有你能寫，用 scripts/approve.sh 產生 |
| `test_plans/` | 有版本號的 Test Plan；已簽版本不改 |
| `recipes/` | 參數配方，每個版本一個資料夾 |
| `sim/` | 模擬沙盒的執行結果；正式資料不放這裡 |
| `rounds/` | 每輪不可變的設定、diff、preflight 與 Job Meta |
| `events/` | Job 心跳與結束事件、給你的通知（只追加） |
| `reports/analysis/` | 診斷日誌與圖表（暫存，可清理） |
| `reports/daily/` | 日報 |
| `reports/drafts/` | 週報、R&D／客戶文件、里程碑報告的草稿 |
| `reports/final/` | Gate C 後的定版文件；永久保留 |
| `cleanup/` | 清理清單與資料摘要 digest |
| `skill-lab/` | 執行中新寫的 skill 草稿與使用紀錄；與正式 skill 隔離 |
| `scripts/` | 強制性腳本：guard.py（hook 共用）、submit_job.sh、cleanup.sh、approve.sh、notify_human.py |

## 根目錄檔案
| 檔案 | 用途 |
|---|---|
| `PROJECT_BRIEF.md` | 一頁專案說明：目標、KPI、資料位置、紅線、保留規則；PM 每次開工必讀 |
| `STATE.md` | 目前階段、等待中的事、下一步；新開的 PM 對話靠它接上 |
| `LAB_NOTEBOOK.md` | 每輪的決策、理由與你的原話 |
| `OPEN_QUESTIONS.md` | 要問 R&D 或客戶的問題與狀態 |
| `guardrails.json` | 各 agent 的寫入範圍、只有你能寫的位置、需要簽核的指令與路徑；三種工具的 hook 共用 |
| `README.md` | 這個範本怎麼用 |

## 狀態
草稿，尚未試點。hook 與腳本依文件撰寫，未實測；需要 `python3` 與 `git`。
