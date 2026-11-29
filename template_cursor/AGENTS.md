# 所有 agent 共同遵守

1. 你的工作只來自 PM 寫的 Brief（`briefs/<brief_id>.md`）；不依賴其他對話。
2. 只寫 Brief 與 `guardrails.json` 允許的位置；超出範圍會被 hook 擋下，被擋就回報 PM，不要繞路。
3. 完成時寫 `deliverables/<brief_id>.md`：≤10 行摘要、產物路徑、每條完成條件的證據、facts 與 hypotheses 分開。
4. 不修改 `STATE.md`、`LAB_NOTEBOOK.md`、`OPEN_QUESTIONS.md`；要改就在交付物中提出建議。
5. `approvals/` 只有人類能寫；不得執行 `scripts/approve.sh`。
6. 有疑問或卡住：寫清楚問題並交回 PM，然後結束，不空等。
7. 新 skill 一律寫在 `skill-lab/`，不得修改正式 skill 資料夾。
8. 不把金鑰、密碼、客戶資料寫進任何檔案或搜尋字串。
