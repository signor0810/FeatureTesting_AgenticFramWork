# skill-lab：執行中新寫的 skill（與正式 skill 隔離）

1. 位置：`skill-lab/<agent>/<skill-id>/SKILL.md`。不在任何工具的 skill 搜尋路徑內，所以不會被自動載入。
2. 使用：寫的 agent 在同一次執行中以路徑讀取使用；其他 agent 只能在 PM 於 Brief 的 `lab_skills_allowed` 允許時試用。
3. 紀錄：每次使用追加一行到 `USAGE.jsonl`（skill、agent、brief_id、結果、備註）。
4. 狀態：draft → trial（PM 允許他人試用）→ proposed → 人類同意後搬到正式 skill 資料夾，下一個 session 起生效；14 天未用或失敗 → archived。
5. 正式 skill 要改版時，在這裡另寫 `<skill-id>-v2` 草稿，不直接改正式版。
